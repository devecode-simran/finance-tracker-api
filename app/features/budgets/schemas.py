"""Request/response schemas for the budgets feature."""

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.features.budgets.enums import BudgetPeriod


class BudgetCategorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    color: str
    icon: str | None


class BudgetCreate(BaseModel):
    category_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    period: BudgetPeriod = BudgetPeriod.MONTHLY
    reference_date: date | None = None


class BudgetUpdate(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    period: BudgetPeriod | None = None
    reference_date: date | None = None


class BudgetResponse(BaseModel):
    id: uuid.UUID
    category_id: uuid.UUID
    category: BudgetCategorySummary
    amount: Decimal
    period: BudgetPeriod
    start_date: date
    end_date: date
    spent: Decimal
    remaining: Decimal
    percent_used: float
    is_over_budget: bool
    created_at: datetime
    updated_at: datetime
