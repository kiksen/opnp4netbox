from typing import Any

import jmespath

from ..models.pydantic_models import PnpDeviceInfo, PnpErrorInfo, PnpTopologyElement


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


def build_device_info(raw_xml: dict[str, Any]) -> PnpDeviceInfo:
    pass
