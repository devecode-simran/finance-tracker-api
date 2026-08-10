"""Seed demo data for local development and manual testing.

Usage (from backend/):
    python scripts/seed.py
    python scripts/seed.py --email you@example.com --password 'YourPass1!'
    python scripts/seed.py --force   # wipe existing user data first
"""

from __future__ import annotations

import argparse
from calendar import monthrange
from datetime import date
from decimal import Decimal

from app.core.security import hash_password
from app.db import registry as _model_registry  # noqa: F401
from app.db.session import SessionLocal
from app.features.budgets.enums import BudgetPeriod
from app.features.budgets.models import Budget
from app.features.categories.models import Category
from app.features.goals.enums import GoalStatus
from app.features.goals.models import Goal
from app.features.notifications.enums import NotificationType
from app.features.notifications.models import Notification
from app.features.transactions.models import Transaction
from app.features.users.models import User
from app.features.users.repository import UserRepository
from app.shared.enums import TransactionType

DEFAULT_EMAIL = "sinhasimran10@gmail.com"
DEFAULT_PASSWORD = "Jingle13@"
DEFAULT_FULL_NAME = "Simran Sinha"


def month_bounds(year: int, month: int) -> tuple[date, date]:
    last_day = monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def seed_user_data(db, user: User) -> None:
    """Insert categories, transactions, budgets, goals, and notifications."""
    categories = {
        "Salary": Category(
            user_id=user.id,
            name="Salary",
            type=TransactionType.INCOME,
            color="#22c55e",
            icon="banknote",
        ),
        "Freelance": Category(
            user_id=user.id,
            name="Freelance",
            type=TransactionType.INCOME,
            color="#14b8a6",
            icon="briefcase",
        ),
        "Groceries": Category(
            user_id=user.id,
            name="Groceries",
            type=TransactionType.EXPENSE,
            color="#f97316",
            icon="shopping-cart",
        ),
        "Rent": Category(
            user_id=user.id,
            name="Rent",
            type=TransactionType.EXPENSE,
            color="#ef4444",
            icon="home",
        ),
        "Transport": Category(
            user_id=user.id,
            name="Transport",
            type=TransactionType.EXPENSE,
            color="#3b82f6",
            icon="car",
        ),
        "Dining Out": Category(
            user_id=user.id,
            name="Dining Out",
            type=TransactionType.EXPENSE,
            color="#a855f7",
            icon="utensils",
        ),
        "Entertainment": Category(
            user_id=user.id,
            name="Entertainment",
            type=TransactionType.EXPENSE,
            color="#ec4899",
            icon="film",
        ),
        "Utilities": Category(
            user_id=user.id,
            name="Utilities",
            type=TransactionType.EXPENSE,
            color="#eab308",
            icon="zap",
        ),
    }
    db.add_all(categories.values())
    db.flush()

    transactions = [
        # August 2026 — current month
        Transaction(
            user_id=user.id,
            category_id=categories["Salary"].id,
            type=TransactionType.INCOME,
            amount=Decimal("5200.00"),
            description="Monthly salary",
            transaction_date=date(2026, 8, 1),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Freelance"].id,
            type=TransactionType.INCOME,
            amount=Decimal("850.00"),
            description="Website project milestone",
            transaction_date=date(2026, 8, 10),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Rent"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("1450.00"),
            description="August rent",
            transaction_date=date(2026, 8, 2),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Groceries"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("128.45"),
            description="Weekly groceries",
            transaction_date=date(2026, 8, 3),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Groceries"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("96.20"),
            description="Costco run",
            transaction_date=date(2026, 8, 12),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Transport"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("45.00"),
            description="Monthly metro pass",
            transaction_date=date(2026, 8, 5),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Dining Out"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("62.80"),
            description="Dinner with friends",
            transaction_date=date(2026, 8, 8),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Entertainment"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("15.99"),
            description="Streaming subscription",
            transaction_date=date(2026, 8, 1),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Utilities"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("118.30"),
            description="Electric bill",
            transaction_date=date(2026, 8, 6),
        ),
        # July 2026
        Transaction(
            user_id=user.id,
            category_id=categories["Salary"].id,
            type=TransactionType.INCOME,
            amount=Decimal("5200.00"),
            description="Monthly salary",
            transaction_date=date(2026, 7, 1),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Rent"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("1450.00"),
            description="July rent",
            transaction_date=date(2026, 7, 2),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Groceries"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("312.55"),
            description="July groceries total",
            transaction_date=date(2026, 7, 20),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Dining Out"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("185.40"),
            description="Restaurants",
            transaction_date=date(2026, 7, 15),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Transport"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("210.00"),
            description="Fuel and rides",
            transaction_date=date(2026, 7, 18),
        ),
        # June 2026
        Transaction(
            user_id=user.id,
            category_id=categories["Salary"].id,
            type=TransactionType.INCOME,
            amount=Decimal("5200.00"),
            description="Monthly salary",
            transaction_date=date(2026, 6, 1),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Freelance"].id,
            type=TransactionType.INCOME,
            amount=Decimal("1200.00"),
            description="Consulting invoice",
            transaction_date=date(2026, 6, 22),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Rent"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("1450.00"),
            description="June rent",
            transaction_date=date(2026, 6, 2),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Entertainment"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("89.00"),
            description="Concert tickets",
            transaction_date=date(2026, 6, 14),
        ),
        Transaction(
            user_id=user.id,
            category_id=categories["Utilities"].id,
            type=TransactionType.EXPENSE,
            amount=Decimal("102.15"),
            description="Internet + electric",
            transaction_date=date(2026, 6, 8),
        ),
    ]
    db.add_all(transactions)

    aug_start, aug_end = month_bounds(2026, 8)
    budgets = [
        Budget(
            user_id=user.id,
            category_id=categories["Groceries"].id,
            amount=Decimal("400.00"),
            period=BudgetPeriod.MONTHLY,
            start_date=aug_start,
            end_date=aug_end,
        ),
        Budget(
            user_id=user.id,
            category_id=categories["Dining Out"].id,
            amount=Decimal("200.00"),
            period=BudgetPeriod.MONTHLY,
            start_date=aug_start,
            end_date=aug_end,
        ),
        Budget(
            user_id=user.id,
            category_id=categories["Transport"].id,
            amount=Decimal("250.00"),
            period=BudgetPeriod.MONTHLY,
            start_date=aug_start,
            end_date=aug_end,
        ),
        Budget(
            user_id=user.id,
            category_id=categories["Entertainment"].id,
            amount=Decimal("150.00"),
            period=BudgetPeriod.MONTHLY,
            start_date=aug_start,
            end_date=aug_end,
        ),
    ]
    db.add_all(budgets)

    goals = [
        Goal(
            user_id=user.id,
            name="Emergency Fund",
            target_amount=Decimal("10000.00"),
            current_amount=Decimal("4200.00"),
            target_date=date(2026, 12, 31),
            status=GoalStatus.IN_PROGRESS,
        ),
        Goal(
            user_id=user.id,
            name="Vacation to Goa",
            target_amount=Decimal("2500.00"),
            current_amount=Decimal("1750.00"),
            target_date=date(2026, 10, 15),
            status=GoalStatus.IN_PROGRESS,
        ),
        Goal(
            user_id=user.id,
            name="New Laptop",
            target_amount=Decimal("1500.00"),
            current_amount=Decimal("1500.00"),
            target_date=date(2026, 7, 1),
            status=GoalStatus.COMPLETED,
        ),
    ]
    db.add_all(goals)

    notifications = [
        Notification(
            user_id=user.id,
            type=NotificationType.BUDGET_ALERT,
            title="Groceries budget update",
            message="You've used about 56% of your Groceries budget this month.",
            is_read=False,
        ),
        Notification(
            user_id=user.id,
            type=NotificationType.GOAL_MILESTONE,
            title="Vacation goal milestone",
            message="You're 70% of the way to your Vacation to Goa goal. Keep it up!",
            is_read=False,
        ),
        Notification(
            user_id=user.id,
            type=NotificationType.INFO,
            title="Welcome to Finance Tracker",
            message="Your sample data is ready. Explore the dashboard, budgets, and analytics.",
            is_read=True,
        ),
        Notification(
            user_id=user.id,
            type=NotificationType.SYSTEM,
            title="Monthly summary available",
            message="Your July spending report is ready to view in Analytics.",
            is_read=False,
        ),
    ]
    db.add_all(notifications)


def run(*, email: str, password: str, full_name: str, force: bool) -> None:
    db = SessionLocal()
    try:
        repo = UserRepository(db)
        user = repo.get_by_email(email)

        if user is None:
            user = repo.create(
                email=email,
                hashed_password=hash_password(password),
                full_name=full_name,
            )
            print(f"Created user: {email}")
        else:
            print(f"Found existing user: {email}")
            if force:
                repo.delete_all_user_data(user.id)
                print("Cleared existing user data (--force).")
            elif user.categories:
                print("User already has data. Pass --force to replace it.")
                return

        seed_user_data(db, user)
        db.commit()
        print("Seed complete.")
        print(f"  Email:    {email}")
        print(f"  Password: {password}")
        print("  Includes: 8 categories, 19 transactions, 4 budgets, 3 goals, 4 notifications")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed finance tracker demo data.")
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--full-name", default=DEFAULT_FULL_NAME)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Delete existing user data before seeding.",
    )
    args = parser.parse_args()
    run(email=args.email, password=args.password, full_name=args.full_name, force=args.force)


if __name__ == "__main__":
    main()
