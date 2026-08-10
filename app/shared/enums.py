"""Enums shared across multiple features.

`TransactionType` lives here (not inside `features/transactions/`) because
`Category` also references it -- putting it in either feature's module
would create a cross-feature import in the "wrong" direction.
"""

import enum


class TransactionType(str, enum.Enum):
    """Inheriting from `str` makes instances JSON-serializable and
    comparable to plain strings directly (`t.type == "income"`), which
    Pydantic and SQLAlchemy's `Enum` type both rely on.
    """

    INCOME = "income"
    EXPENSE = "expense"
