from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import system_log as system_log
from ..crud import trusted_ca as TC
from ..dependencies import get_db
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P

trusted_ca = APIRouter(prefix="/trusted-cas")


@trusted_ca.get("", response_model=list[P.TrustedCa])
async def read_all_trusted_cas(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.TrustedCa]:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="read all trusted CAs",
    )

    return await TC.get_all_trusted_cas(db)


@trusted_ca.post("")
async def create_trusted_cas(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    new_ca: P.NewTrustedCa,
) -> list[P.TrustedCa]:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="add trusted CAs",
        verbose=False,
    )

    created = await TC.add_trusted_cas(db, new_ca)

    for db_ca in created:
        await system_log.add_user_log(
            db,
            user,
            MSG.TRUSTED_CA.LOG_CREATED.format(name=db_ca.name),
            data=db_ca.as_dict(),
        )

    return [P.TrustedCa.model_validate(db_ca) for db_ca in created]


@trusted_ca.delete("/{id}")
async def remove_trusted_ca(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.DetailReturn:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message=f"delete trusted CA {id}",
        verbose=False,
    )

    db_ca = await TC.get_trusted_ca_db(db, id)
    name = db_ca.name

    result = await TC.delete_trusted_ca(db, db_ca)

    await system_log.add_user_log(
        db,
        user,
        MSG.TRUSTED_CA.LOG_DELETED.format(name=name),
        data=result.detail.result,
    )

    return result
