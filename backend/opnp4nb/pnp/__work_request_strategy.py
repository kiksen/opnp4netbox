# from typing import Any

# import netboxcustom as nbc
# import pynetbox
# from fastapi import Request, Response
# from fastapi.templating import Jinja2Templates
# from sqlalchemy.orm import Session

# from .. import constants as C
# from ..config import config
# from ..crud.device import update_device_work_status
# from ..models import database_models as D
# from ..models.pnp_models import WorkRequestData

# # from ..pnp.response_factory import ResponseFactory

# jinja_templates = Jinja2Templates(directory=f"{config.BASE_DIR}/templates")


# class ResponseFactory:
#     """
#     Builods a response with xml data created by jinja templates.
#     """

#     def __init__(self, templates: Jinja2Templates):
#         self.templates: Jinja2Templates = templates

#     def build(self, work: C.PnpWork, jinja_data: dict[str, Any]) -> Response:

#         mapping = {
#             C.PnpWork.BYE: ("bye.xml", jinja_data),
#             C.PnpWork.DEVICEINFO: ("device_info.xml", jinja_data),
#             C.PnpWork.IMAGE: ("image.xml", jinja_data),
#             C.PnpWork.NETBOX_CONFIG: ("load_config.xml", jinja_data),
#             C.PnpWork.DEFAULT_CONFIG: ("load_config.xml", jinja_data),
#             C.PnpWork.RELOAD: ("reload.xml", jinja_data),
#             C.PnpWork.BACKOFF: ("backoff.xml", jinja_data),
#             C.PnpWork.EXEC: ("exec.xml", jinja_data),
#             C.PnpWork.TERMINATE: ("terminate_pnp.xml", jinja_data),
#             C.PnpWork.FILETRANSFER: ("filetransfer.xml", jinja_data),
#             C.PnpWork.TOPOLOGY: ("topology.xml", jinja_data),
#         }

#         name = mapping[work][0]
#         context = mapping[work][1]

#         print(f"RENDERING {work}.....")

#         rendered_str = self.templates.get_template(name).render(context)

#         if config.XML_DUMP:
#             if work in (
#                 C.PnpWork.DEFAULT_CONFIG,
#                 C.PnpWork.NETBOX_CONFIG,
#                 C.PnpWork.EXEC,
#                 C.PnpWork.IMAGE,
#                 C.PnpWork.TOPOLOGY,
#             ):
#                 dump_xml_to_file(rendered_str)

#         print(rendered_str)
#         # print(f"Rendering {name} ---<<<<")
#         return Response(content=rendered_str, media_type="application/xml")


# work_response_factory = ResponseFactory(jinja_templates)


# class WorkRequestContext:
#     def __init__(self, nb: pynetbox.api, db: Session, data: WorkRequestData):
#         self.nb = nb
#         self.db = db
#         # self.work = C.PnpWork.PAUSE
#         self.device: D.Device | None = None
#         self.data: WorkRequestData = data

#     def __str__(self):
#         return f">> Device: {self.device} \n>> Data: {self.data}"

#     def __repr__(self):
#         return f">> Device: {self.device} \n>> Data: {self.data}"


# class WorkRequestBaseStrategy:

#     # default value for work
#     work = C.PnpWork.BACKOFF

#     def __init__(self):
#         self.jinja_data: dict[str, Any] = {}

#     # die Workfactory ruft immer 'handle' auf. Handle ruft dann _handle welche in den Child Klassen überschrieben werden.
#     def handle(self, ctx: WorkRequestContext) -> Response:

#         # Der Status ist immer working weil wir hier die Antwort auf den Work-Request geben, der Client also mit dem Zugriff anfängt zu arbeiten
#         if self.work == C.PnpWork.BYE:
#             update_device_work_status(
#                 ctx.db, ctx.device, self.work, C.PnpWorkStatus.WAITING, ctx.data
#             )
#         else:
#             update_device_work_status(
#                 ctx.db, ctx.device, self.work, C.PnpWorkStatus.WORKING, ctx.data
#             )

#         self.jinja_data = ctx.data.get_pnp_info
#         response = self._handle(ctx)
#         return response

#     def _handle(self, ctx: WorkRequestContext) -> Response:
#         raise NotImplementedError("Needs to be overwritten bye child classes!")


# class WorkResponseDeviceInfoStrategy(WorkRequestBaseStrategy):

#     work = C.PnpWork.DEVICEINFO

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         return work_response_factory.build(self.work, self.jinja_data)


# class WorkResponseTopologyStrategy(WorkRequestBaseStrategy):

#     work = C.PnpWork.TOPOLOGY

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         return work_response_factory.build(self.work, self.jinja_data)


# class WorkRequestBackOffStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.BACKOFF

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         self.jinja_data["seconds"] = 2

#         return work_response_factory.build(C.PnpWork.BACKOFF, self.jinja_data)


# class WorkResponseByeStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.BYE

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         return work_response_factory.build(C.PnpWork.BYE, self.jinja_data)


# class WorkResponseImageStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.IMAGE

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         infos = nbc.lookup_firmware_by_model_type(
#             ctx.nb, ctx.device.model_type, config.NETBOX.CF_FIRMWARE_FILENAME
#         )

#         sourceFilename = config.IMAGE_SERVER + infos[config.NETBOX.CF_FIRMWARE_FILENAME]

#         destFilename = f"{infos['flash']}{infos[config.NETBOX.CF_FIRMWARE_FILENAME]}"

#         self.jinja_data.update(
#             {
#                 "reason": "Software installed via opnp4nb",
#                 "source": sourceFilename,
#                 "destination": destFilename,
#             }
#         )
#         print("JINJA for Netbox: ", self.jinja_data)
#         return work_response_factory.build(C.PnpWork.IMAGE, self.jinja_data)


# class WorkResponseDefaultStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.DEFAULT_CONFIG

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         self.jinja_data.update(
#             {
#                 "config_http_server": config.OPNP_URL,
#                 "default_config_file": f"download/default/{ctx.device.uuid}",
#             }
#         )

#         return work_response_factory.build(C.PnpWork.DEFAULT_CONFIG, self.jinja_data)


# class WorkResponseNetboxStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.NETBOX_CONFIG

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         self.jinja_data.update(
#             {
#                 "config_http_server": config.OPNP_URL,
#                 "default_config_file": f"download/config/uuid/{ctx.device.uuid}",
#             }
#         )

#         return work_response_factory.build(C.PnpWork.NETBOX_CONFIG, self.jinja_data)


# class WorkResponseReloadStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.RELOAD

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         return work_response_factory.build(self.work, self.jinja_data)


# class WorkResponseTerminateStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.TERMINATE

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         return work_response_factory.build(C.PnpWork.TERMINATE, self.jinja_data)


# class WorkResponseExecStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.EXEC

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         self.jinja_data["command"] = "show cdp neighbors"

#         return work_response_factory.build(self.work, self.jinja_data)


# class WorkResponseFiletransferStrategy(WorkRequestBaseStrategy):
#     work = C.PnpWork.FILETRANSFER

#     def _handle(self, ctx: WorkRequestContext) -> Response:

#         self.jinja_data["source"] = ""
#         self.jinja_data["destination"] = ""

#         return work_response_factory.build(C.PnpWork.FILETRANSFER, self.jinja_data)


# def render_work_request(work: C.PnpWork, ctx: WorkRequestContext) -> Response:

#     mapping: dict[C.PnpWork, Any] = {
#         C.PnpWork.BYE: WorkResponseByeStrategy(),
#         C.PnpWork.DEVICEINFO: WorkResponseDeviceInfoStrategy(),
#         C.PnpWork.IMAGE: WorkResponseImageStrategy(),
#         C.PnpWork.NETBOX_CONFIG: WorkResponseNetboxStrategy(),
#         C.PnpWork.DEFAULT_CONFIG: WorkResponseDefaultStrategy(),
#         C.PnpWork.RELOAD: WorkResponseReloadStrategy(),
#         C.PnpWork.BACKOFF: WorkRequestBackOffStrategy(),
#         C.PnpWork.TERMINATE: WorkResponseTerminateStrategy(),
#         C.PnpWork.EXEC: WorkResponseExecStrategy(),
#         C.PnpWork.FILETRANSFER: WorkResponseExecStrategy(),
#         C.PnpWork.TOPOLOGY: WorkResponseTopologyStrategy(),
#     }
#     return mapping[work].handle(ctx)
