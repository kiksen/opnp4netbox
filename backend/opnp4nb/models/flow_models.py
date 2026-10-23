from pydantic import BaseModel

from .. import constants as C
from .work_parameter_models import WorkParameters


class BaseModelConfig(BaseModel):
    """
    Base Class to have a global plase to configure the pydantic classes
    """

    model_config = {"from_attributes": True, "populate_by_name": True}


class FlowEntry(BaseModelConfig):
    """
    API-Schema eines Flow-Schritts (ORM: database_models.FlowEntry)
    """

    id: int
    position: int
    work: C.PnpWork
    status: C.FlowStatus
    parameters: None | WorkParameters = None


class FlowRun(BaseModelConfig):
    """
    API-Schema eines Flows (ORM: database_models.FlowRun).

    Die Logik (current, start_next, ...) lebt im ORM-Modell. `status` wird dort
    aus den Einträgen berechnet und hier nur gelesen.
    """

    id: int
    name: str  # z. B. "DAY0"
    status: C.FlowStatus
    entries: list[FlowEntry]
