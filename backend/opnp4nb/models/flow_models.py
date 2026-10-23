from pydantic import (
    BaseModel,
    Field,
    computed_field,
)

from .. import constants as C
from .work_parameter_models import WorkParameters


class FlowEntry(BaseModel):
    """
    Ein aus Flow kopierter Eintrag
    """

    work: C.PnpWork
    status: C.FlowStatus = Field(default=C.FlowStatus.PENDING)
    parameters: None | WorkParameters


class FlowRun(BaseModel):
    name: str  # z. B. "DAY0"
    entries: list[FlowEntry]

    @classmethod
    def from_template(cls, flow: C.Flow) -> "FlowRun":
        return cls(
            name=flow.name,
            entries=[FlowEntry(work=w, parameters=None) for w in flow.value],
        )

    @computed_field
    @property
    def status(self) -> C.FlowStatus:
        states = {e.status for e in self.entries}
        if C.FlowStatus.FAILED in states:
            return C.FlowStatus.FAILED
        if C.FlowStatus.CANCELLED in states:
            return C.FlowStatus.CANCELLED
        if states == {C.FlowStatus.FINISHED}:
            return C.FlowStatus.FINISHED
        if states == {C.FlowStatus.PENDING}:
            return C.FlowStatus.PENDING
        return C.FlowStatus.RUNNING

    @property
    def current(self) -> FlowEntry | None:
        """
        Nächster oder aktueller Schritt, der noch ausgeführt werden muss.
        Wenn noch alles auf pending steht, dann kommt der erste Eintrag zurück.
        Wenn running, dann kommt der Eintrag mit running zurück.
        Wenn alles finished ist, dann kommt None

        Zustand                      -> current
        pending, pending, pending	 -> DEVICEINFO
        finished, running, pending	 -> CERT_INSTALL
        finished, finished, pending	 -> DEVICE_AUTH
        finished, finished, finished ->	None (Flow fertig)
        finished, failed, cancelled	 -> None (nichts mehr auszuführen)

        """
        return next(
            (
                e
                for e in self.entries
                if e.status in (C.FlowStatus.PENDING, C.FlowStatus.RUNNING)
            ),
            None,
        )

    def start_next(self) -> FlowEntry | None:
        """Gibt den Schritt zurück, der jetzt ausgeführt werden soll.

        Ein bereits laufender Schritt wird erneut geliefert (Retry).
        """
        entry = self.current
        if entry is not None:
            entry.status = C.FlowStatus.RUNNING
        return entry

    def finish_current(self) -> None:
        entry = self._require_running()
        entry.status = C.FlowStatus.FINISHED

    def fail_current(self) -> None:
        entry = self._require_running()
        entry.status = C.FlowStatus.FAILED
        for e in self.entries:  # Rest abbrechen
            if e.status == C.FlowStatus.PENDING:
                e.status = C.FlowStatus.CANCELLED

    def _require_running(self) -> FlowEntry:
        for e in self.entries:
            if e.status == C.FlowStatus.RUNNING:
                return e
        raise RuntimeError("Kein Schritt läuft")
