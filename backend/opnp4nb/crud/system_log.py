from typing import Any

from rich import print as print
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import database_models as D
from ..models import pydantic_models as P


def add_log(
    db: Session, message: str, data: dict[Any, Any] | None = None
) -> D.SystemLog:
    """
    Docstring for add_user_log - will be called if a user is deleted or changed

    :param db: Description
    :param message: Description
    :type message: str
    :param data: Description
    :type data: dict
    """
    if data is None:
        data = {}

    log_entry = D.SystemLog(
        preferred_username="system",
        message=message,
        data=data,
    )

    db.add(log_entry)
    db.commit()

    return log_entry


def add_user_log(
    db: Session, user: D.User, message: str, data: dict[str, Any] | None = None
) -> D.SystemLog:
    """
    Docstring for add_user_log - will be called if a user is deleted or changed

    :param db: Description
    :param user: Description
    :type user: D.User
    :param message: Description
    :type message: str
    :param data: Description
    :type data: dict
    """
    if data is None:
        data = {}

    log_entry = D.SystemLog(
        preferred_username=user.preferred_username,
        message=message,
        data=data,
    )

    db.add(log_entry)
    db.commit()

    return log_entry


def get_system_logs(db: Session, limit: int = 20) -> list[P.SystemLog]:
    query = (
        select(D.SystemLog)
        .order_by(D.SystemLog.timestamp.desc(), D.SystemLog.id.desc())
        .limit(limit)
    )
    log_list = db.scalars(query).all()

    return [P.SystemLog.model_validate(log_entry) for log_entry in log_list]
