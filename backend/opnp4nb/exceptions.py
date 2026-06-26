import inspect
import json
from typing import Any


class ServiceError(Exception):
    """
    Base class für alle Service-Exceptions.

    Args:
        message (str): error description
        status_code (int, optional): HTTP status-code. Standard: 500.
        **kwargs: additional data.
    """

    def __init__(self, message: str = "", status_code: int = 500, **kwargs: Any):
        """
        test 3
        """

        self.message = message
        self.status_code = status_code
        self.status = "1"
        self.extra = kwargs

        frame = inspect.stack()[1]
        self.extra["filename"] = frame.filename
        self.extra["lineno"] = frame.lineno

    def __str__(self):
        message = f"{self.message} ({self.status_code})"

        if self.extra:
            extra_str = " ["
            for k, v in self.extra.items():
                extra_str += f"{k}={v} "
            extra_str.strip()
            extra_str += "]"
            message += extra_str

        return message

    def as_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "message": self.message,
            "status_code": self.status_code,
            "status": self.status,
        }
        # result.update(self.extra)
        return result

    def json(self):
        return json.dumps(self.as_dict(), indent=3)


class NotFoundError(ServiceError):
    def __init__(self, message: str = "", status_code: int = 404, **kwargs: Any):
        """
        If we don't find something.
        """
        super().__init__(message, status_code, **kwargs)


class AlreadyExistsError(ServiceError):
    def __init__(self, message: str = "", status_code: int = 409, **kwargs: Any):
        """
        It is already there!
        """
        super().__init__(message, status_code, **kwargs)


class PermissionDeniedError(ServiceError):
    def __init__(self, message: str = "", status_code: int = 403, **kwargs: Any):
        super().__init__(message, status_code, **kwargs)


class ChangeError(ServiceError):
    def __init__(self, message: str = "", status_code: int = 400, **kwargs: Any):
        """
        It was not possible to change something or the target value was already set.
        """
        super().__init__(message, status_code, **kwargs)


class CreateError(ServiceError):
    def __init__(self, message: str = "", status_code: int = 400, **kwargs: Any):
        """
        It was not possible to create something.
        """
        super().__init__(message, status_code, **kwargs)


class UnreachbleError(ServiceError):
    def __init__(self, message: str = "", status_code: int = 400, **kwargs: Any):
        """
        Something was not reachable over the network
        """
        super().__init__(message, status_code, **kwargs)


class WrongValueError(ServiceError):
    def __init__(self, message: str = "", status_code: int = 400, **kwargs: Any):
        """
        Something was not reachable over the network
        """
        super().__init__(message, status_code, **kwargs)


class MissingValueError(ServiceError):
    def __init__(self, message: str = "", status_code: int = 400, **kwargs: Any):
        """
        Something was not reachable over the network
        """
        super().__init__(message, status_code, **kwargs)
