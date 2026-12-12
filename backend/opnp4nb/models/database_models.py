from datetime import datetime, timezone
from typing import Any, List
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    Uuid,
)
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .. import constants as C
from ..helper.print import print as print
from ..helper.version import compare_versions
from . import flow_models as FM
from . import pydantic_models as P


class Base(DeclarativeBase):
    pass


class Device(Base):
    __tablename__ = "device"
    id: Mapped[int] = mapped_column(primary_key=True)
    # informational: the UDI of the first request. It is not updated later, the VID of it
    # changes during the lifetime of a device. The identity is the serial_number.
    udi: Mapped[str] = mapped_column(String(250), nullable=False)

    # used to have unique file names for config transfers!
    uuid: Mapped[UUID] = mapped_column(
        Uuid(native_uuid=False), nullable=False, default=uuid4
    )

    # hostnames can be found in work-request or device info messages
    hostname: Mapped[str] = mapped_column(String(50), nullable=True)
    # site_slug: Mapped[str] = mapped_column(String(75), nullable=True, default=None)
    ip_address: Mapped[str] = mapped_column(
        String(16), nullable=False, default="0.0.0.0"
    )
    serial_number: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, index=True
    )
    model_type: Mapped[str] = mapped_column(String(50), nullable=True)

    site_id: Mapped[int | None] = mapped_column(
        ForeignKey("site.id", ondelete="CASCADE"), nullable=True
    )
    # site: Mapped["Site"] = relationship("site")
    # site is loaded together with devices in one sql join
    site: Mapped["Site"] = relationship(lazy="joined")

    # model_type is a plain string (no FK - the device is created before the
    # model_type is synced), joined by name to the model_type table
    model_type_info: Mapped["ModelType | None"] = relationship(
        "ModelType",
        primaryjoin="foreign(Device.model_type) == ModelType.name",
        viewonly=True,
        lazy="joined",
    )

    exists_in_netbox: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    # start of the backoff ramp: set on every activity (new device, work done),
    # None falls back to first_seen
    idle_since: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    # deviceId/authRequired from the work-request
    auth_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # last request/response of the device came in over https (x-forwarded-proto aware)
    is_https: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # should change between different request and responses
    correlator: Mapped[str] = mapped_column(String(250), nullable=True, unique=False)

    # session id assigned by the server (never taken from the device), sent with every
    # answer and rotated after a successful device-auth
    sid: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)

    # aktueller Flow des Geräts (None = kein Flow). Der Flow wird nur vom Device
    # referenziert, deshalb gibt es kein device_id in flow_run.
    flow_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("flow_run.id", ondelete="SET NULL"), nullable=True, default=None
    )
    # delete-orphan: wird dem Device ein neuer Flow zugewiesen, löscht SQLAlchemy
    # den alten samt Einträgen. single_parent ist dafür bei many-to-one Pflicht.
    flow_run: Mapped["FlowRun | None"] = relationship(
        cascade="all, delete-orphan", single_parent=True, lazy="joined"
    )

    # war mal:         JSON, nullable=False, default=lambda: []

    topology: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )

    # berechnet aus device-info response: this_profile, profile_info, stack_info
    deviceinfo: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True, default=None
    )

    # Beziehung zu den Logs
    logs: Mapped[list["DeviceLog"]] = relationship(
        back_populates="device",
        cascade="all, delete-orphan",  # SQLAlchemy löscht ORM-seitig mit
        passive_deletes=True,  # DB verwendet ON DELETE CASCADE
        lazy="noload",
    )

    # Beziehung zu den ExecResults
    exec_results: Mapped[list["ExecResult"]] = relationship(
        back_populates="device",
        cascade="all, delete-orphan",  # SQLAlchemy löscht ORM-seitig mit
        passive_deletes=True,  # DB verwendet ON DELETE CASCADE
        lazy="noload",
    )

    @property
    def current_step(self) -> "FlowEntry | None":
        """Der Schritt, den das Gerät gerade ausführt oder als Nächstes abholt."""
        if self.flow_run is None:
            return None
        return self.flow_run.running or self.flow_run.current

    @property
    def work(self) -> C.PnpWork:
        """Work des aktuellen Schritts (BYE = nichts zu tun)."""
        step = self.current_step
        return step.work if step else C.PnpWork.BYE

    @property
    def work_parameters(self) -> dict[str, Any] | None:
        """Parameter des aktuellen Schritts."""
        step = self.current_step
        return step.parameters if step else None

    @property
    def work_status(self) -> C.PnpWorkStatus:
        """WORKING, solange ein Schritt an das Gerät ausgegeben wurde (RUNNING)."""
        if self.flow_run is not None and self.flow_run.running is not None:
            return C.PnpWorkStatus.WORKING
        return C.PnpWorkStatus.WAITING

    @property
    def software_version(self) -> str | None:
        """Aus der device-info Antwort (deviceinfo) berechnet."""
        return (self.deviceinfo or {}).get("software_version") or None

    @property
    def is_stack(self) -> bool:
        """Aus der device-info Antwort (deviceinfo) berechnet: ist das Gerät ein echter Stack.
        Man könnte aus pnp_models.py PnpStackInfo verwenden was zu einem Zirkelimport führen würde, daher hier direkt aus dem Dict lesen.
        """
        stack_info = (self.deviceinfo or {}).get("stack_info") or {}
        return bool(stack_info.get("stackable")) and (
            stack_info.get("stacked_count", 0) > 1
            or len(stack_info.get("stack") or []) > 1
        )

    @property
    def target_version(self) -> str | None:
        """Soll-Version aus der Tabelle model_type (None wenn unbekannt)."""
        info = self.model_type_info
        return (info.firmware_version if info else None) or None

    @property
    def version_status(self) -> str:
        """ok / outdated / unknown - siehe helper/version.py"""
        return compare_versions(self.software_version, self.target_version)

    @property
    def pnp_profile_name(self) -> str | None:
        """Aus der device-info Antwort (deviceinfo) berechnet."""
        return (self.deviceinfo or {}).get("this_profile") or None

    def __repr__(self) -> str:
        return f"Device(Hostname={self.hostname}, site={self.site}, ip={self.ip_address} - {self.work}|{self.work_status})"

    def as_pydantic(self) -> P.Device:
        return P.Device.model_validate(self)

    def as_dict(self) -> dict[str, Any]:
        return P.Device.model_validate(self).model_dump(mode="json")


class FlowRun(Base):
    """
    Ein Ablauf (z. B. DAY0) für ein Gerät, bestehend aus geordneten FlowEntry-Schritten.
    """

    __tablename__ = "flow_run"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Name der Vorlage aus FM.FLOWS, z. B. "DAY0"
    name: Mapped[str] = mapped_column(String(50), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Schritte in Ausführungsreihenfolge; Einträge können jederzeit angehängt werden
    entries: Mapped[list["FlowEntry"]] = relationship(
        back_populates="flow_run",
        cascade="all, delete-orphan",  # SQLAlchemy löscht ORM-seitig mit
        passive_deletes=True,  # DB verwendet ON DELETE CASCADE
        order_by="FlowEntry.position",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"FlowRun({self.id}, {self.name}, entries={len(self.entries)})"

    @classmethod
    def from_template(cls, flow: FM.FlowName) -> "FlowRun":
        """Neuen Run aus einer Vorlage (z. B. FM.FlowName.DAY0) bauen."""
        return cls(
            name=flow.value,
            entries=[
                FlowEntry(position=i, work=w, status=C.FlowStatus.PENDING)
                for i, w in enumerate(FM.FLOWS[flow].steps)
            ],
        )

    def append(
        self, work: C.PnpWork, parameters: dict[str, Any] | None = None
    ) -> "FlowEntry":
        """Hängt einen Schritt ans Ende an (dynamisch erweiterbar)."""
        position = max((e.position for e in self.entries), default=-1) + 1
        entry = FlowEntry(
            position=position,
            work=work,
            status=C.FlowStatus.PENDING,
            parameters=parameters,
        )
        self.entries.append(entry)
        return entry

    @property
    def status(self) -> C.FlowStatus:
        """Gesamtstatus, abgeleitet aus den Einträgen (wird nicht gespeichert)."""
        states = {e.status for e in self.entries}
        if not states or states == {C.FlowStatus.PENDING}:
            return C.FlowStatus.PENDING
        if C.FlowStatus.FAILED in states:
            return C.FlowStatus.FAILED
        if C.FlowStatus.CANCELLED in states:
            return C.FlowStatus.CANCELLED
        if states <= {C.FlowStatus.FINISHED, C.FlowStatus.SKIPPED}:
            return C.FlowStatus.FINISHED
        return C.FlowStatus.RUNNING

    @property
    def current(self) -> "FlowEntry | None":
        """
        Nächster oder aktueller Schritt, der noch ausgeführt werden muss.

        Zustand                      -> current
        pending, pending, pending    -> erster Eintrag
        finished, running, pending   -> der laufende Eintrag
        finished, finished, pending  -> der nächste pending Eintrag
        finished, finished, finished -> None (Flow fertig)
        finished, failed, cancelled  -> None (nichts mehr auszuführen)
        """
        return next(
            (
                e
                for e in self.entries
                if e.status in (C.FlowStatus.PENDING, C.FlowStatus.RUNNING)
            ),
            None,
        )

    def start_next(self) -> "FlowEntry | None":
        """Gibt den Schritt zurück, der jetzt ausgeführt werden soll.

        Ein bereits laufender Schritt wird erneut geliefert (Retry).
        """
        entry = self.current
        if entry is not None:
            entry.status = C.FlowStatus.RUNNING
        return entry

    def skip_pending(self, work: C.PnpWork) -> bool:
        """Überspringt den ersten noch nicht gestarteten Schritt mit diesem work."""
        entry = next(
            (
                e
                for e in self.entries
                if e.work == work and e.status == C.FlowStatus.PENDING
            ),
            None,
        )
        if entry is None:
            return False
        entry.status = C.FlowStatus.SKIPPED
        return True

    def reset_running(self) -> None:
        """Gibt einen ausgegebenen, aber nicht beantworteten Schritt wieder frei (Retry)."""
        running = self.running
        if running is not None:
            running.status = C.FlowStatus.PENDING

    def finish_current(self) -> None:
        self._require_running().status = C.FlowStatus.FINISHED

    def fail_current(self) -> None:
        self._require_running().status = C.FlowStatus.FAILED
        for e in self.entries:  # Rest abbrechen
            if e.status == C.FlowStatus.PENDING:
                e.status = C.FlowStatus.CANCELLED

    @property
    def running(self) -> "FlowEntry | None":
        """Der Schritt, der gerade läuft (None, wenn keiner läuft)."""
        return next((e for e in self.entries if e.status == C.FlowStatus.RUNNING), None)

    def _require_running(self) -> "FlowEntry":
        entry = self.running
        if entry is None:
            raise RuntimeError("Kein Schritt läuft")
        return entry


class FlowEntry(Base):
    """
    Ein Schritt eines FlowRun: eine PnpWork mit Status und optionalen Parametern.
    """

    __tablename__ = "flow_entry"

    id: Mapped[int] = mapped_column(primary_key=True)

    flow_run_id: Mapped[int] = mapped_column(
        ForeignKey("flow_run.id", ondelete="CASCADE"), nullable=False, index=True
    )
    flow_run: Mapped["FlowRun"] = relationship(back_populates="entries")

    # Reihenfolge im Flow (aufsteigend)
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    work: Mapped[C.PnpWork] = mapped_column(
        Enum(C.PnpWork, native_enum=False), nullable=False
    )
    status: Mapped[C.FlowStatus] = mapped_column(
        Enum(C.FlowStatus, native_enum=False),
        nullable=False,
        default=C.FlowStatus.PENDING,
    )
    # WorkParameters (discriminated union) als JSON, wie Device.work_parameters
    parameters: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True, default=None
    )

    def __repr__(self) -> str:
        return f"FlowEntry({self.position}, {self.work}, {self.status})"


user_site = Table(
    "user_site",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("user.id"), primary_key=True),
    Column("site_id", Integer, ForeignKey("site.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True)

    oid: Mapped[UUID] = mapped_column(
        Uuid(native_uuid=False), nullable=False, unique=True, default=uuid4
    )

    name: Mapped[str] = mapped_column(String(75), nullable=False, unique=False)
    preferred_username: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )

    password_hash: Mapped[str] = mapped_column(String(128), nullable=True, default=None)
    user_type: Mapped[C.UserType] = mapped_column(
        Enum(C.UserType, native_enum=False), default=C.UserType.local, nullable=False
    )

    role_id: Mapped[int] = mapped_column(ForeignKey("role.id"), nullable=False)
    role: Mapped["Role"] = relationship("Role", back_populates="users", lazy="joined")

    # mit Komma getrennt crds,pas
    include_tags: Mapped[str] = mapped_column(String(128), nullable=True, default=None)
    exclude_tags: Mapped[str] = mapped_column(String(128), nullable=True, default=None)

    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Beziehung zu site über Zwischentabelle
    sites: Mapped[list["Site"]] = relationship(
        secondary=user_site,
        passive_deletes=True,
        lazy="selectin",
    )

    # @validates("role")
    # def validate_role(self, key, value):
    #     if not value:
    #         raise ValueError("Jeder User muss eine Rolle haben!")
    #     return value
    def as_pydantic(self) -> P.User:
        return P.User.model_validate(self)

    def as_dict(self) -> dict[str, Any]:
        return P.User.model_validate(self).model_dump(mode="json")

    def site_list(self) -> list[str]:
        """
        Return the list of sites as list of slug strings
        """
        return [s.slug for s in self.sites]

    # def as_dict_old(self) -> dict:
    #     d = {
    #         "id": self.id,
    #         "oid": self.oid,
    #         "preferred_username": self.preferred_username,
    #         "role": self.role.as_dict(),
    #         "first_seen": self.first_seen,
    #         "last_seen": self.last_seen,
    #         "sites": [site.as_dict() for site in self.sites],
    #     }

    #     return d

    def __repr__(self):
        return f"<User({self.id}) {self.preferred_username} [R:{self.role.role.name}] [S:{self.sites}]')>"


class Site(Base):
    __tablename__ = "site"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(75), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(75), nullable=True, unique=False)
    display: Mapped[str] = mapped_column(String(75), nullable=True, unique=False)
    description: Mapped[str] = mapped_column(String(100), nullable=True)

    # devices are never accessed from sites.devices...
    # devices: Mapped[List["Device"]] = relationship(back_populates="site", lazy="noload")

    # users are never accessed from site.users....
    # users: Mapped[list["User"]] = relationship(
    #     secondary=user_site, back_populates="sites", lazy="noload"
    # )

    def __repr__(self):
        return f"<site({self.id}) {self.slug}>"

    def as_pydantic(self) -> P.Site:
        return P.Site.model_validate(self)

    def as_dict(self) -> dict[str, Any]:
        return P.Site.model_validate(self).model_dump(mode="json")

    # def as_dict(self) -> dict:
    #     return {
    #         "id": self.id,
    #         "slug": self.slug,
    #         "name": self.name,
    #         "display": self.display,
    #         "description": self.description,
    #     }

    # def as_pydantic(self) -> P.Site:
    #     return P.Site().model_validate(self)


class Role(Base):
    __tablename__ = "role"

    id: Mapped[int] = mapped_column(primary_key=True)
    role: Mapped[C.UserRoles] = mapped_column(
        Enum(C.UserRoles, native_enum=False),
        default=C.UserRoles.NoPermission,
        nullable=False,
        unique=True,
    )
    description: Mapped[str] = mapped_column(String(75), nullable=False, unique=False)

    # Jede Rolle kann viele User haben
    users: Mapped[List["User"]] = relationship(
        "User", back_populates="role", lazy="selectin"
    )

    def __repr__(self):
        return f"<Role: {self.role.value}>"

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role.value,
            "description": self.description,
        }


class SystemLog(Base):
    """
    Logs user actions like clicking a button or executing a task
    """

    __tablename__ = "system_log"

    id: Mapped[int] = mapped_column(primary_key=True)

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    preferred_username: Mapped[str] = mapped_column(
        String(75), nullable=False, unique=False
    )
    message: Mapped[str] = mapped_column(String(255), nullable=True)
    data: Mapped[JSON] = mapped_column(JSON, nullable=True, default=None)

    def __repr__(self):
        return f"<site(id={self.id}, {self.preferred_username} {self.message}')>"

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "preferred_username": self.preferred_username,
            "message": self.message,
            "data": self.data,
        }


class DeviceLog(Base):
    """
    Logs user actions like clicking a button or executing a task
    """

    __tablename__ = "device_log"

    id: Mapped[int] = mapped_column(primary_key=True)

    # FK mit echter CASCADE-Option in der DB
    device_id: Mapped[int] = mapped_column(
        ForeignKey("device.id", ondelete="CASCADE"),
        nullable=False,
    )
    device: Mapped["Device"] = relationship(
        back_populates="logs", passive_deletes=True, lazy="joined"
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    preferred_username: Mapped[str] = mapped_column(
        String(75), nullable=True, unique=False, default=""
    )

    level: Mapped[str] = mapped_column(
        String(20), nullable=True, unique=False, default=""
    )
    message: Mapped[str] = mapped_column(
        String(255), nullable=True, unique=False, default=""
    )

    def __repr__(self):
        return (
            f"({self.id}) {self.level}| {self.preferred_username} | {self.message}')>"
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "level": self.level,
            "device_id": self.device_id,
            "timestamp": self.timestamp,
            "preferred_username": self.preferred_username,
            "message": self.message,
        }


class ExecResult(Base):
    """
    Stores the raw output of an executed CLI command per device (e.g. write memory, show running-config)
    """

    __tablename__ = "exec_result"

    id: Mapped[int] = mapped_column(primary_key=True)

    # FK mit echter CASCADE-Option in der DB
    device_id: Mapped[int] = mapped_column(
        ForeignKey("device.id", ondelete="CASCADE"),
        nullable=False,
    )
    device: Mapped["Device"] = relationship(
        back_populates="exec_results", passive_deletes=True, lazy="joined"
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # command send to the device
    exec_send: Mapped[str] = mapped_column(String(128), nullable=False)

    # text returned by the device
    received_text: Mapped[str] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"ExecResult(device_id={self.device_id}, exec_send={self.exec_send}, timestamp={self.timestamp})"

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "device_id": self.device_id,
            "timestamp": self.timestamp,
            "exec_send": self.exec_send,
            "received_text": self.received_text,
        }


class ConfigFile(Base):
    """
    Standalone cisco configuration file, created and edited in the web-ui.
    It is intentionally NOT linked to a device or a site - it is a free
    standing library of config snippets / templates.
    """

    __tablename__ = "config"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(75), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(255), nullable=True)

    # The config used by the zero-touch auto-provisioning path (at most one
    # row may be True, enforced in crud/config_file.py::update_config).
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # MySQL TEXT is only 64KB and truncates silently in non strict mode.
    # MEDIUMTEXT gives us 16MB, sqlite/postgres use their unbounded TEXT.
    content: Mapped[str] = mapped_column(
        Text().with_variant(mysql.MEDIUMTEXT(), "mysql"),
        nullable=False,
        default="",
    )

    created: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"ConfigFile(id={self.id}, name={self.name}, size={len(self.content or '')})"

    def as_dict(self, content: bool = False) -> dict[str, Any]:
        """
        The content is left out by default because this dict ends up in
        SystemLog.data (a JSON column) - a whole running-config would blow
        up the log table. Only the size is logged.
        """
        result: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "is_default": self.is_default,
            "size": len(self.content or ""),
            "created": self.created.isoformat() if self.created else None,
            "updated": self.updated.isoformat() if self.updated else None,
        }

        if content:
            result["content"] = self.content

        return result


class TrustedCa(Base):
    """
    CA certificate trusted to verify the SUDI of a device (device-auth).
    Everything in this table is used, removing a row withdraws the trust.
    subject / issuer / not_after are read from the certificate, for display only -
    the verification itself is cryptographic (helper/sudi.py).
    """

    __tablename__ = "trusted_ca"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    pem: Mapped[str] = mapped_column(Text, nullable=False)
    fingerprint_sha256: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True
    )
    subject: Mapped[str] = mapped_column(String(512), nullable=False)
    issuer: Mapped[str] = mapped_column(String(512), nullable=False)
    not_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    created: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"TrustedCa(id={self.id}, name={self.name}, subject={self.subject})"

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "fingerprint_sha256": self.fingerprint_sha256,
            "subject": self.subject,
            "issuer": self.issuer,
            "not_after": self.not_after.isoformat() if self.not_after else None,
        }


class ModelType(Base):
    """
    Firmware data of a device model (Device.model_type), synced from the netbox
    device-type custom fields. render_image and the version check read only
    this table, netbox is only asked by the sync.
    A failed lookup keeps the last known values, in_netbox / error tell why.
    """

    __tablename__ = "model_type"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    firmware_filename: Mapped[str] = mapped_column(
        String(255), nullable=False, default=""
    )
    # target software version
    firmware_version: Mapped[str] = mapped_column(
        String(50), nullable=False, default=""
    )
    # IOS / IOS-XE
    platform: Mapped[str] = mapped_column(String(25), nullable=False, default="")
    flash: Mapped[str] = mapped_column(String(25), nullable=False, default="")

    in_netbox: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    error: Mapped[str] = mapped_column(Text, nullable=False, default="")
    synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    def __repr__(self) -> str:
        return f"ModelType(id={self.id}, name={self.name})"
