from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    Field,
)

from .. import constants as C


class BaseModelConfig(BaseModel):
    """
    Base Class to have a global plase to configure the pydantic classes
    """

    model_config = {"from_attributes": True, "populate_by_name": True}


class WorkDeviceInfoParameter(BaseModelConfig):
    """
    Parameters needed for device-info work
    """

    work: Literal[C.PnpWork.DEVICEINFO] = C.PnpWork.DEVICEINFO


class WorkDeviceAuthParameter(BaseModelConfig):
    """
    Parameters needed for device-auth work (challenge is set when the request is rendered)
    """

    work: Literal[C.PnpWork.DEVICE_AUTH] = C.PnpWork.DEVICE_AUTH
    challenge: str | None = None


class WorkImageParameter(BaseModelConfig):
    """
    Parameters needed for image-install work
    """

    work: Literal[C.PnpWork.IMAGE] = C.PnpWork.IMAGE


class WorkNetboxConfigParameter(BaseModelConfig):
    """
    Parameters needed for config-upgrade work
    """

    work: Literal[C.PnpWork.NETBOX_CONFIG] = C.PnpWork.NETBOX_CONFIG
    apply_to: Literal["running", "startup"]
    reload: bool
    abort_on_syntax_fault: bool
    save_config: bool = False
    default_interfaces: bool = False


class WorkDefaultConfigParameter(BaseModelConfig):
    """
    Parameters needed for config-upgrade work
    """

    work: Literal[C.PnpWork.DEFAULT_CONFIG] = C.PnpWork.DEFAULT_CONFIG
    config_id: int
    apply_to: Literal["running", "startup"]
    reload: bool
    abort_on_syntax_fault: bool
    save_config: bool = False
    default_interfaces: bool = False


class WorkBackoffParameter(BaseModelConfig):
    """
    Parameters needed for backoff work
    """

    work: Literal[C.PnpWork.BACKOFF] = C.PnpWork.BACKOFF
    seconds: int = 2


class WorkByeParameter(BaseModelConfig):
    """
    Parameters needed for bye work
    """

    work: Literal[C.PnpWork.BYE] = C.PnpWork.BYE


class WorkExecParameter(BaseModelConfig):
    """
    Parameters needed for cli-exec work
    """

    work: Literal[C.PnpWork.EXEC] = C.PnpWork.EXEC


class WorkReloadParameter(BaseModelConfig):
    """
    Parameter when reloading a device
    """

    work: Literal[C.PnpWork.RELOAD] = C.PnpWork.RELOAD
    save_config: bool = False


class WorkTerminateParameter(BaseModelConfig):
    """
    Parameters needed for terminate work
    """

    work: Literal[C.PnpWork.TERMINATE] = C.PnpWork.TERMINATE


class WorkFileTransferParameter(BaseModelConfig):
    """
    Parameters needed for filetransfer work
    """

    work: Literal[C.PnpWork.FILETRANSFER] = C.PnpWork.FILETRANSFER


class WorkTopologyParameter(BaseModelConfig):
    """
    Parameters needed for topology work
    """

    work: Literal[C.PnpWork.TOPOLOGY] = C.PnpWork.TOPOLOGY


class WorkWriteMemParameter(BaseModelConfig):
    """
    Parameters needed for write memory work
    """

    work: Literal[C.PnpWork.WRITE_MEM] = C.PnpWork.WRITE_MEM


class WorkWriteEraseParameter(BaseModelConfig):
    """
    Parameters needed for write erase work
    """

    work: Literal[C.PnpWork.WRITE_ERASE] = C.PnpWork.WRITE_ERASE


class WorkGetRunningParameter(BaseModelConfig):
    """
    Parameters needed for get running config work
    """

    work: Literal[C.PnpWork.GET_RUNNING] = C.PnpWork.GET_RUNNING


class WorkShStackParameter(BaseModelConfig):
    """
    Parameters needed for show pnp stack-info work
    """

    work: Literal[C.PnpWork.SH_STACK] = C.PnpWork.SH_STACK


class WorkShTrustpointsParameter(BaseModelConfig):
    """
    Parameters needed for show crypto pki trustpoints work
    """

    work: Literal[C.PnpWork.SH_TRUSTPOINTS] = C.PnpWork.SH_TRUSTPOINTS


class WorkShowStartupParameter(BaseModelConfig):
    """
    Parameters needed for show startup-config work
    """

    work: Literal[C.PnpWork.SHOW_STARTUP] = C.PnpWork.SHOW_STARTUP


class WorkSetStackPrioParameter(BaseModelConfig):
    """
    Parameters needed for the set stack priority work
    """

    work: Literal[C.PnpWork.SET_STACK_PRIO] = C.PnpWork.SET_STACK_PRIO
    switch: int
    priority: int


class WorkShowLogParameter(BaseModelConfig):
    """
    Parameters needed for show logging work
    """

    work: Literal[C.PnpWork.SHOW_LOG] = C.PnpWork.SHOW_LOG


class WorkInstallRemoveInactiveParameter(BaseModelConfig):
    """
    Parameters needed for 'install remove inactive' (fixed command and dialogue)
    """

    work: Literal[C.PnpWork.INSTALL_REMOVE_INACTIVE] = C.PnpWork.INSTALL_REMOVE_INACTIVE


class WorkCertInstallParameter(BaseModelConfig):
    """
    Parameters needed for certificate install work (label/uri come from config)
    """

    work: Literal[C.PnpWork.CERT_INSTALL] = C.PnpWork.CERT_INSTALL


class WorkCertRemoveParameter(BaseModelConfig):
    """
    Parameters needed for removing the trustpoint (label comes from config)
    """

    work: Literal[C.PnpWork.CERT_REMOVE] = C.PnpWork.CERT_REMOVE


# https://dev.to/james_oconnor_dev/pydantic-v2-discriminator-pattern-for-mcp-return-types-3pnl

WorkParameters = Annotated[
    WorkDeviceInfoParameter
    | WorkDeviceAuthParameter
    | WorkImageParameter
    | WorkNetboxConfigParameter
    | WorkDefaultConfigParameter
    | WorkBackoffParameter
    | WorkByeParameter
    | WorkExecParameter
    | WorkReloadParameter
    | WorkTerminateParameter
    | WorkFileTransferParameter
    | WorkTopologyParameter
    | WorkWriteMemParameter
    | WorkWriteEraseParameter
    | WorkGetRunningParameter
    | WorkShStackParameter
    | WorkShTrustpointsParameter
    | WorkShowStartupParameter
    | WorkShowLogParameter
    | WorkSetStackPrioParameter
    | WorkInstallRemoveInactiveParameter
    | WorkCertInstallParameter
    | WorkCertRemoveParameter,
    Field(discriminator="work"),
]
