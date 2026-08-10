"""Global search response schemas."""

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class SearchTransactionItem(BaseModel):
    id: uuid.UUID
    description: str | None
    amount: Decimal
    type: str
    transaction_date: date
    category_name: str | None


class SearchCategoryItem(BaseModel):
    id: uuid.UUID
    name: str
    type: str
    color: str


class SearchGoalItem(BaseModel):
    id: uuid.UUID
    name: str
    status: str
    target_amount: Decimal
    current_amount: Decimal


class SearchBudgetItem(BaseModel):
    id: uuid.UUID
    category_name: str
    amount: Decimal
    period: str
    start_date: date
    end_date: date


class GlobalSearchResponse(BaseModel):
    query: str
    transactions: list[SearchTransactionItem]
    categories: list[SearchCategoryItem]
    goals: list[SearchGoalItem]
    budgets: list[SearchBudgetItem]
