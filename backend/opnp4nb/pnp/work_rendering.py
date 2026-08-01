from abc import ABC, abstractmethod
from typing import Any

from fastapi import Response
from fastapi.templating import Jinja2Templates
from netboxcustom.netboxcustom_async import DeviceType

from .. import constants as C
from ..config import config
from ..helper.files import dump_xml_to_file
from ..models.pydantic_models import PnpResponseT, PnpWorkRequest
from .work_context import WorkContext

# from ..pnp.response_factory import ResponseFactory

jinja_templates: Jinja2Templates = Jinja2Templates(
    directory=str(config.BASE_DIR / "templates")
)


def render_work_template(work: C.PnpWork, jinja_data: dict[str, Any]) -> Response:
    """
    Renderes the work template using jinja data as data-parameter
    Returns a FastAPI Response Object
    """
    mapping = {
        C.PnpWork.BYE: "bye.xml",
        C.PnpWork.DEVICEINFO: "device_info.xml",
        C.PnpWork.IMAGE: "image.xml",
        C.PnpWork.NETBOX_CONFIG: "load_config.xml",
        C.PnpWork.DEFAULT_CONFIG: "load_config.xml",
        C.PnpWork.RELOAD: "reload.xml",
        C.PnpWork.BACKOFF: "backoff.xml",
        C.PnpWork.EXEC: "exec.xml",
        C.PnpWork.TERMINATE: "terminate_pnp.xml",
        C.PnpWork.FILETRANSFER: "filetransfer.xml",
        C.PnpWork.TOPOLOGY: "topology.xml",
    }
    rendered_xml_str: str = jinja_templates.get_template(mapping[work]).render(
        jinja_data
    )

    dump_xml_to_file(rendered_xml_str, "answer")

    return Response(content=rendered_xml_str, media_type="application/xml")


class WorkBaseStrategy(ABC):
    jinja_data: dict[str, Any]
    ctx: WorkContext[PnpWorkRequest] | WorkContext[PnpResponseT]

    def __init__(
        self, ctx: WorkContext[PnpWorkRequest] | WorkContext[PnpResponseT]
    ):
        self.jinja_data: dict[str, Any] = ctx.data.get_pnp_info
        self.ctx = ctx

    @abstractmethod
    async def render_response_object(self) -> Response:
        """
        Die Workfactory ruft immer 'render' auf.
        """
        pass


class WorkDeviceInfoStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        return render_work_template(C.PnpWork.DEVICEINFO, self.jinja_data)


class WorkTopologyStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:
        return render_work_template(C.PnpWork.TOPOLOGY, self.jinja_data)


class WorkRequestBackOffStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        self.jinja_data["seconds"] = 2

        return render_work_template(C.PnpWork.BACKOFF, self.jinja_data)


class WorkByeStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        return render_work_template(C.PnpWork.BYE, self.jinja_data)


class WorkImageStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        # infos = nbc.lookup_firmware_by_model_type(
        #     self.ctx.nb, self.ctx.device.model_type, config.NETBOX.CF_FIRMWARE_FILENAME
        # )

        infos: DeviceType = await self.ctx.nb.find_firmware_for_model(
            self.ctx.device.model_type, config.NETBOX.CF_FIRMWARE_FILENAME
        )
        print(infos)
        sourceFilename: str = config.IMAGE_SERVER + infos.firmware_filename

        destFilename: str = f"{infos.flash}{infos.firmware_filename}"

        self.jinja_data.update(
            {
                "reason": "Software installed via opnp4nb",
                "source": sourceFilename,
                "destination": destFilename,
            }
        )
        print("JINJA for Netbox: ", self.jinja_data)
        return render_work_template(C.PnpWork.IMAGE, self.jinja_data)


class WorkDefaultStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        self.jinja_data.update(
            {
                "config_http_server": config.API_URL,
                "default_config_file": f"download/default/{self.ctx.device.uuid}",
            }
        )

        return render_work_template(C.PnpWork.DEFAULT_CONFIG, self.jinja_data)


class WorkNetboxStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        self.jinja_data.update(
            {
                "config_http_server": config.API_URL,
                "default_config_file": f"download/config/uuid/{self.ctx.device.uuid}",
            }
        )

        return render_work_template(C.PnpWork.NETBOX_CONFIG, self.jinja_data)


class WorkReloadStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        return render_work_template(C.PnpWork.RELOAD, self.jinja_data)


class WorkTerminateStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        return render_work_template(C.PnpWork.TERMINATE, self.jinja_data)


class WorkExecStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        self.jinja_data["command"] = "show cdp neighbors"

        return render_work_template(C.PnpWork.EXEC, self.jinja_data)


class WorkFiletransferStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        self.jinja_data["source"] = ""
        self.jinja_data["destination"] = ""

        return render_work_template(C.PnpWork.FILETRANSFER, self.jinja_data)


# async def render_work(
#     ctx: WorkContext[PnpWorkRequest] | WorkContext[PnpResponseT],
# ) -> Response:

#     # we are using the type here to not create all objects for nothing
#     mapping: dict[C.PnpWork, type[WorkBaseStrategy]] = {
#         C.PnpWork.BYE: WorkByeStrategy,
#         C.PnpWork.DEVICEINFO: WorkDeviceInfoStrategy,
#         C.PnpWork.IMAGE: WorkImageStrategy,
#         C.PnpWork.NETBOX_CONFIG: WorkNetboxStrategy,
#         C.PnpWork.DEFAULT_CONFIG: WorkDefaultStrategy,
#         C.PnpWork.RELOAD: WorkReloadStrategy,
#         C.PnpWork.BACKOFF: WorkRequestBackOffStrategy,
#         C.PnpWork.TERMINATE: WorkTerminateStrategy,
#         C.PnpWork.EXEC: WorkExecStrategy,
#         C.PnpWork.FILETRANSFER: WorkFiletransferStrategy,
#         C.PnpWork.TOPOLOGY: WorkTopologyStrategy,
#     }
#     return await mapping[ctx.device.work](ctx).render_response_object()


class WorkImageStrategy(WorkBaseStrategy):
    async def render_response_object(self) -> Response:

        # infos = nbc.lookup_firmware_by_model_type(
        #     self.ctx.nb, self.ctx.device.model_type, config.NETBOX.CF_FIRMWARE_FILENAME
        # )

        infos: DeviceType = await self.ctx.nb.find_firmware_for_model(
            self.ctx.device.model_type, config.NETBOX.CF_FIRMWARE_FILENAME
        )
        print(infos)
        sourceFilename: str = config.IMAGE_SERVER + infos.firmware_filename

        destFilename: str = f"{infos.flash}{infos.firmware_filename}"

        self.jinja_data.update(
            {
                "reason": "Software installed via opnp4nb",
                "source": sourceFilename,
                "destination": destFilename,
            }
        )
        print("JINJA for Netbox: ", self.jinja_data)
        return render_work_template(C.PnpWork.IMAGE, self.jinja_data)


async def render_work(ctx : WorkContext[PnpWorkRequest]):
 C.PnpWork.BYE: WorkByeStrategy,



#         C.PnpWork.DEVICEINFO: WorkDeviceInfoStrategy,
#         C.PnpWork.IMAGE: WorkImageStrategy,
#         C.PnpWork.NETBOX_CONFIG: WorkNetboxStrategy,
#         C.PnpWork.DEFAULT_CONFIG: WorkDefaultStrategy,
#         C.PnpWork.RELOAD: WorkReloadStrategy,
#         C.PnpWork.BACKOFF: WorkRequestBackOffStrategy,
#         C.PnpWork.TERMINATE: WorkTerminateStrategy,
#         C.PnpWork.EXEC: WorkExecStrategy,
#         C.PnpWork.FILETRANSFER: WorkFiletransferStrategy,
#         C.PnpWork.TOPOLOGY: WorkTopologyStrategy,







def render_bye(data: PnpWorkRequest | PnpResponseT) -> Response:
    return render_work_template(C.PnpWork.BYE, data.get_pnp_info)


def render_device_info(data: PnpWorkRequest) -> Response:
    return render_work_template(C.PnpWork.DEVICEINFO, data.get_pnp_info)


def render_default_config(data: PnpWorkRequest | PnpResponseT) -> Response:
    return render_work_template(C.PnpWork.DEFAULT_CONFIG, data.get_pnp_info)
