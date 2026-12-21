"""Custom application exceptions."""


class AppException(Exception):
    """Base application exception."""

    def __init__(self, message: str, status_code: int = 400, code: str = "bad_request") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(message, status_code=401, code="unauthorized")


class ForbiddenError(AppException):
    def __init__(self, message: str = "Insufficient permissions.") -> None:
        super().__init__(message, status_code=403, code="forbidden")


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(message, status_code=404, code="not_found")


class ConflictError(AppException):
    def __init__(self, message: str = "Resource conflict.") -> None:
        super().__init__(message, status_code=409, code="conflict")


class RateLimitError(AppException):
    def __init__(self, message: str = "Rate limit exceeded.") -> None:
        super().__init__(message, status_code=429, code="rate_limit_exceeded")
