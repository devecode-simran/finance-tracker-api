"""Dashboard response schemas."""

import uuid
from datetime import date
from decimal import Decimal

from app.features.transactions.schemas import TransactionResponse
from pydantic import BaseModel


class CategoryBreakdownItem(BaseModel):
    category: str
    amount: Decimal
    color: str


class MonthlyFlowItem(BaseModel):
    month: str
    income: Decimal
    expense: Decimal


class BalanceTrendItem(BaseModel):
    month: str
    balance: Decimal


class BudgetProgressItem(BaseModel):
    id: uuid.UUID
    category: str
    spent: Decimal
    limit: Decimal
    remaining: Decimal
    percent_used: float
    is_over_budget: bool
    color: str


class GoalSummaryItem(BaseModel):
    id: uuid.UUID
    name: str
    target_amount: Decimal
    current_amount: Decimal
    remaining_amount: Decimal
    percent_complete: float
    target_date: date | None
    status: str


class DashboardSummaryResponse(BaseModel):
    total_balance: Decimal
    total_income: Decimal
    total_expense: Decimal
    savings: Decimal
    income_change: float
    expense_change: float
    balance_change: float
    savings_change: float
    recent_transactions: list[TransactionResponse]
    category_breakdown: list[CategoryBreakdownItem]
    monthly_flow: list[MonthlyFlowItem]
    balance_trend: list[BalanceTrendItem]
    budget_progress: list[BudgetProgressItem]
    savings_goals: list[GoalSummaryItem]
