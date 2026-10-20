from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import flow as F
from ..crud import system_log as system_log
from ..dependencies import get_db
from ..models import database_models as D
from ..models import pydantic_models as P

flow = APIRouter(prefix="/flow")


@flow.get("", response_model=list[P.FlowTemplate], summary="All flow templates")
async def read_all_templates(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.FlowTemplate]:

    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, detailed_message="read flow templates"
    )

    return await F.get_all_templates(db)


@flow.post("", summary="Create a flow template")
async def create_template(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    new_template: P.NewFlowTemplate,
) -> P.FlowTemplate:

    B.required_minimum_role(
        db, user, C.UserRoles.Admin, detailed_message="create a flow template"
    )

    template = await F.create_template(db, new_template)

    await system_log.add_user_log(
        db, user, f"created flow template '{template.name}'", data=template.as_dict()
    )

    return P.FlowTemplate.model_validate(template)


@flow.get("/{id}", summary="Get a flow template")
async def read_template(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.FlowTemplate:

    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, detailed_message=f"read flow template {id}"
    )

    return P.FlowTemplate.model_validate(await F.get_template_db(db, id))


@flow.put("/{id}", summary="Replace a flow template")
async def update_template(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    update: P.NewFlowTemplate,
) -> P.FlowTemplate:
    """
    Running flows are not changed, they work on their own copy of the steps.
    """

    B.required_minimum_role(
        db, user, C.UserRoles.Admin, detailed_message=f"update flow template {id}"
    )

    template = await F.update_template(db, await F.get_template_db(db, id), update)

    await system_log.add_user_log(
        db, user, f"updated flow template '{template.name}'", data=template.as_dict()
    )

    return P.FlowTemplate.model_validate(template)


@flow.delete("/{id}", summary="Delete a flow template")
async def delete_template(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.DetailReturn:

    B.required_minimum_role(
        db, user, C.UserRoles.Admin, detailed_message=f"delete flow template {id}"
    )

    template = await F.get_template_db(db, id)
    data = template.as_dict()
    await F.delete_template(db, template)

    await system_log.add_user_log(
        db, user, f"deleted flow template '{data['name']}'", data=data
    )

    return P.return_message(message=f"Flow template '{data['name']}' deleted")
