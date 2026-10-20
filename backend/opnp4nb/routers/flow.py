from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import flow as F
from ..dependencies import get_db
from ..models import database_models as D
from ..models import pydantic_models as P

# read only - the templates are defined in the code (database.py seed_defaults)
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
