from typing import Any, Literal

import jmespath

from ..models.pydantic_models import (
    PnpDeviceInfoResponse,
    PnpErrorInfo,
    PnpExecResponse,
    PnpResponse,
    PnpStackInfo,
    PnpStackMember,
    PnpTopologyElement,
)


def _first_or_self(value: dict[str, Any] | list[dict[str, Any]]) -> dict[str, Any]:
    """
    Checks if value is a list an returns the first elment.
    Otherwise it returns value again
    """
    if isinstance(value, list):
        if len(value) > 0:
            return value[0]
    if isinstance(value, dict):
        return value
    return {}


def _ensure_list(
    value: dict[str, Any] | list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """
    Ensures that value is a list!
    If value == None an empty list is returend
    """
    if isinstance(value, list):
        return value
    if value is None:
        return []

    return [value]


def build_exec(raw_xml: dict[str, Any]) -> PnpExecResponse:
    exec_send = jmespath.search("pnp.response.execLog.dialogueLog.sent", raw_xml)
    received_text = jmespath.search(
        "pnp.response.execLog.dialogueLog.received.text", raw_xml
    )
    return PnpExecResponse(exec_send=exec_send, received_text=received_text)


def build_error_info(raw_xml: dict[str, Any]) -> PnpErrorInfo | None:

    print(raw_xml)

    if jmespath.search("pnp.response.errorInfo", raw_xml):
        data = jmespath.search("pnp.response.errorInfo", raw_xml)

        return PnpErrorInfo.model_validate(data)

    return None


# fix this if any building logics is our of pnp_models
def build_topology(raw_xml: dict[str, Any]) -> list[PnpTopologyElement]:
    """
    builds for C.URN_TOPOLOGY a list of PnpTopologyElements
    If not topology is found an empty list is returned
    """
    elements: list[dict[str, Any]] | dict[str, Any] | None = jmespath.search(
        "pnp.response.topology.element", raw_xml
    )

    if not elements:
        return []

    if not isinstance(elements, list):
        # no list found, single element, convert to list
        elements = [elements]

    # res: list[PnpTopologyElement] = []
    # for e in elements:
    #     print(e)
    #     res.append(PnpTopologyElement.model_validate(e))
    # # return res
    # json_string = RootModel[list[PnpTopologyElement]](res).model_dump_json()
    # print(json_string)

    return [PnpTopologyElement.model_validate(e) for e in elements]


def build_device_info(raw_xml: dict[str, Any]) -> PnpDeviceInfoResponse:

    # if response_urn == C.URN_DEVICEINFO:
    software_version = jmespath.search("pnp.response.imageInfo.versionString", raw_xml)
    image_file = jmespath.search("pnp.response.imageInfo.imageFile", raw_xml)
    if image_file:
        image = image_file.split("/")
        image_file = image[-1]

    pnp_profile_name = jmespath.search("pnp.response.thisProfileName", raw_xml)

    primary_chassis_udi = jmespath.search('pnp.response.udi."primary-chassis"', raw_xml)

    # thisProfileName not found. IOS-XE seems to have it, IOS not.
    #
    if not pnp_profile_name:
        profile: dict[str, Any] = jmespath.search(
            "pnp.response.profileInfo.profile", raw_xml
        )
        profile = _first_or_self(profile)
        # profile can be a list or an object
        pnp_profile_name = profile.get("@profile-name", "")

    # primary_chassis_udi = jmespath.search('pnp.response.udi."primary-chassis"', raw_xml)

    hostname = jmespath.search("pnp.response.hardwareInfo.hostname", raw_xml)

    # get list of stack members or an empty list
    stack_list = jmespath.search("pnp.response.stackInfo.stack", raw_xml)
    stack_list = _ensure_list(stack_list)
    stack = [PnpStackMember.model_validate(member) for member in stack_list]

    stack_info = jmespath.search("pnp.response.stackInfo", raw_xml)

    if stack_info is None:
        stack_info = PnpStackInfo(stackable=False, stackedCount=0, stack=[])
    else:
        # overwrite dict stack list with object list PnpStackMember
        stack_info["stack"] = stack
        stack_info = PnpStackInfo.model_validate(stack_info)

    return PnpDeviceInfoResponse(
        software_version=software_version,
        image_file=image_file,
        pnp_profile_name=pnp_profile_name,
        hostname=hostname,
        primary_chassis_udi=primary_chassis_udi,
        stack_info=stack_info,
    )


def build_pnp_response(raw_xml: dict[str, Any]) -> PnpResponse:
    res = PnpResponse.model_validate(raw_xml)
    return res
