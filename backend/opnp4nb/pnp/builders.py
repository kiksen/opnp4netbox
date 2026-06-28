from typing import Any

import jmespath
from pydantic import RootModel

from ..models.pydantic_models import PnpTopologyElement


# fix this if any building logics is our of pnp_models
def build_topology(raw_xml: dict[str, Any]) -> Any:  # list[PnpTopologyElement]:
    """
    builds for C.URN_TOPOLOGY a list of PnpTopologyElements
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
