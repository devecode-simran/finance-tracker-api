"""Data export and import."""

import csv
import io
import uuid
from calendar import monthrange
from datetime import date
from decimal import Decimal

from app.features.categories.repository import CategoryRepository
from app.features.transactions.models import Transaction
from app.features.transactions.schemas import TransactionCreate
from app.features.transactions.service import TransactionService
from app.shared.enums import TransactionType
from fpdf import FPDF
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload


class ExportService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def export_transactions_csv(
        self,
        user_id: uuid.UUID,
        *,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> str:
        rows = self._fetch_transactions(user_id, date_from, date_to)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["date", "type", "amount", "description", "category", "notes"])
        for row in rows:
            writer.writerow([
                row.transaction_date.isoformat(),
                row.type.value,
                str(row.amount),
                row.description or "",
                row.category.name if row.category else "",
                row.notes or "",
            ])
        return buffer.getvalue()

    def export_transactions_pdf(
        self,
        user_id: uuid.UUID,
        *,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> bytes:
        rows = self._fetch_transactions(user_id, date_from, date_to)
        return self._build_transactions_pdf("Transaction Export", rows)

    def export_monthly_report_pdf(
        self, user_id: uuid.UUID, *, year: int, month: int
    ) -> bytes:
        start = date(year, month, 1)
        end = date(year, month, monthrange(year, month)[1])
        rows = self._fetch_transactions(user_id, start, end)

        income = sum(row.amount for row in rows if row.type == TransactionType.INCOME)
        expense = sum(row.amount for row in rows if row.type == TransactionType.EXPENSE)

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, f"Monthly Report — {start.strftime('%B %Y')}", ln=True)
        pdf.set_font("Helvetica", size=11)
        pdf.cell(0, 8, f"Total Income: ${income:,.2f}", ln=True)
        pdf.cell(0, 8, f"Total Expenses: ${expense:,.2f}", ln=True)
        pdf.cell(0, 8, f"Net Savings: ${(income - expense):,.2f}", ln=True)
        pdf.ln(4)
        return self._append_transaction_table(pdf, rows).output()

    def import_transactions_csv(self, user_id: uuid.UUID, content: str) -> int:
        reader = csv.DictReader(io.StringIO(content))
        categories = CategoryRepository(self._db)
        category_by_name = {
            category.name.lower(): category
            for category in categories.list_for_user(user_id)
        }
        tx_service = TransactionService(self._db)
        imported = 0

        for row in reader:
            tx_type = TransactionType(row["type"].strip().lower())
            amount = Decimal(row["amount"].strip())
            tx_date = date.fromisoformat(row["date"].strip())
            description = row.get("description", "").strip() or None
            notes = row.get("notes", "").strip() or None
            category_name = row.get("category", "").strip().lower()
            category_id = None
            if category_name:
                match = category_by_name.get(category_name)
                if match is not None and match.type == tx_type:
                    category_id = match.id

            tx_service.create_transaction(
                TransactionCreate(
                    type=tx_type,
                    amount=amount,
                    description=description,
                    notes=notes,
                    transaction_date=tx_date,
                    category_id=category_id,
                ),
                user_id,
            )
            imported += 1

        return imported

    def _fetch_transactions(
        self,
        user_id: uuid.UUID,
        date_from: date | None,
        date_to: date | None,
    ) -> list[Transaction]:
        query = (
            select(Transaction)
            .options(joinedload(Transaction.category))
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.transaction_date.desc(), Transaction.created_at.desc())
        )
        if date_from is not None:
            query = query.where(Transaction.transaction_date >= date_from)
        if date_to is not None:
            query = query.where(Transaction.transaction_date <= date_to)
        return list(self._db.execute(query).scalars().unique().all())

    def _build_transactions_pdf(self, title: str, rows: list[Transaction]) -> bytes:
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, title, ln=True)
        pdf.ln(4)
        return self._append_transaction_table(pdf, rows).output()

    def _append_transaction_table(self, pdf: FPDF, rows: list[Transaction]) -> FPDF:
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(28, 8, "Date", border=1)
        pdf.cell(18, 8, "Type", border=1)
        pdf.cell(24, 8, "Amount", border=1)
        pdf.cell(40, 8, "Category", border=1)
        pdf.cell(0, 8, "Description", border=1, ln=True)
        pdf.set_font("Helvetica", size=9)
        for row in rows[:100]:
            pdf.cell(28, 7, row.transaction_date.isoformat(), border=1)
            pdf.cell(18, 7, row.type.value, border=1)
            pdf.cell(24, 7, f"${row.amount:,.2f}", border=1)
            pdf.cell(40, 7, (row.category.name if row.category else "")[:18], border=1)
            pdf.cell(0, 7, (row.description or "")[:40], border=1, ln=True)
        return pdf
