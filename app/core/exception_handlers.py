"""Maps domain exceptions (`app/shared/exceptions.py`) to HTTP responses.

Registered once in `app/main.py` via `app.add_exception_handler(AppError, ...)`.
FastAPI dispatches to the handler registered for the most specific matching
exception type, so registering only the `AppError` base class here is
enough to catch every subclass -- the status code per subclass is looked
up from `_STATUS_BY_EXCEPTION` inside the single handler.
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse

from app.shared.exceptions import (
    AppError,
    BudgetCategoryMustBeExpenseError,
    BudgetNotFoundError,
    CategoryNotFoundError,
    CategoryTypeMismatchError,
    DuplicateBudgetError,
    DuplicateCategoryNameError,
    EmailAlreadyRegisteredError,
    GoalNotFoundError,
    InactiveUserError,
    InvalidCredentialsError,
    InvalidTokenError,
    NotificationNotFoundError,
    TransactionNotFoundError,
)

_STATUS_BY_EXCEPTION: dict[type[AppError], int] = {
    EmailAlreadyRegisteredError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    InvalidTokenError: status.HTTP_401_UNAUTHORIZED,
    InactiveUserError: status.HTTP_403_FORBIDDEN,
    CategoryNotFoundError: status.HTTP_404_NOT_FOUND,
    DuplicateCategoryNameError: status.HTTP_409_CONFLICT,
    TransactionNotFoundError: status.HTTP_404_NOT_FOUND,
    CategoryTypeMismatchError: status.HTTP_400_BAD_REQUEST,
    BudgetNotFoundError: status.HTTP_404_NOT_FOUND,
    DuplicateBudgetError: status.HTTP_409_CONFLICT,
    BudgetCategoryMustBeExpenseError: status.HTTP_400_BAD_REQUEST,
    GoalNotFoundError: status.HTTP_404_NOT_FOUND,
    NotificationNotFoundError: status.HTTP_404_NOT_FOUND,
}


async def app_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):
        # Unreachable in practice (FastAPI only routes AppError subclasses
        # here), but keeps this function's signature compatible with
        # Starlette's generic exception-handler type and satisfies mypy.
        raise exc

    status_code = _STATUS_BY_EXCEPTION.get(type(exc), status.HTTP_400_BAD_REQUEST)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})
