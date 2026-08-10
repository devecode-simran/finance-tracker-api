"""Domain-level exceptions.

Services raise these plain Python exceptions instead of FastAPI's
`HTTPException` directly -- that keeps the service layer free of any HTTP
concerns (status codes, response shapes) and independently unit-testable.
`app/core/exception_handlers.py` maps each one to an HTTP response at the
edge of the app.
"""


class AppError(Exception):
    """Base class for every domain error that should become an HTTP
    response. Catching `AppError` at the top level (rather than bare
    `Exception`) ensures unexpected bugs still surface as unhandled 500s
    instead of being accidentally swallowed by a too-broad handler.
    """


class EmailAlreadyRegisteredError(AppError):
    def __init__(self, email: str) -> None:
        self.email = email
        super().__init__(f"An account with email '{email}' already exists.")


class InvalidCredentialsError(AppError):
    def __init__(self) -> None:
        super().__init__("Incorrect email or password.")


class InactiveUserError(AppError):
    def __init__(self) -> None:
        super().__init__("This account has been deactivated.")


class InvalidTokenError(AppError):
    def __init__(self, message: str = "Could not validate credentials.") -> None:
        super().__init__(message)


class CategoryNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("Category not found.")


class DuplicateCategoryNameError(AppError):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"A category named '{name}' already exists.")


class TransactionNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("Transaction not found.")


class CategoryTypeMismatchError(AppError):
    def __init__(self) -> None:
        super().__init__("Category type must match the transaction type.")


class BudgetNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("Budget not found.")


class DuplicateBudgetError(AppError):
    def __init__(self) -> None:
        super().__init__("A budget already exists for this category in the selected period.")


class BudgetCategoryMustBeExpenseError(AppError):
    def __init__(self) -> None:
        super().__init__("Budgets can only be created for expense categories.")


class GoalNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("Goal not found.")


class NotificationNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__("Notification not found.")
