"""Analytics response schemas."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class AnalyticsPeriod(BaseModel):
    date_from: date
    date_to: date


class AnalyticsSummary(BaseModel):
    total_income: Decimal
    total_expense: Decimal
    net_cash_flow: Decimal
    savings_rate: float


class TrendPoint(BaseModel):
    label: str
    amount: Decimal


class CashFlowPoint(BaseModel):
    label: str
    income: Decimal
    expense: Decimal
    net: Decimal


class CategoryAnalyticsItem(BaseModel):
    category: str
    amount: Decimal
    color: str
    percent: float
    transaction_count: int


class AnalyticsResponse(BaseModel):
    period: AnalyticsPeriod
    summary: AnalyticsSummary
    monthly_spending: list[TrendPoint]
    yearly_spending: list[TrendPoint]
    income_trend: list[TrendPoint]
    expense_trend: list[TrendPoint]
    cash_flow: list[CashFlowPoint]
    category_breakdown: list[CategoryAnalyticsItem]
    top_categories: list[CategoryAnalyticsItem]
