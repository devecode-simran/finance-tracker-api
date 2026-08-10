"""Export and import endpoints."""

from datetime import date
from typing import Annotated

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.auth.schemas import MessageResponse
from app.features.export.service import ExportService
from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/transactions/csv")
def export_transactions_csv(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> Response:
    content = ExportService(db).export_transactions_csv(
        current_user.id, date_from=date_from, date_to=date_to
    )
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions.csv"},
    )


@router.get("/transactions/pdf")
def export_transactions_pdf(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> Response:
    content = ExportService(db).export_transactions_pdf(
        current_user.id, date_from=date_from, date_to=date_to
    )
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=transactions.pdf"},
    )


@router.get("/monthly-report/pdf")
def export_monthly_report_pdf(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    year: Annotated[int, Query(ge=2000, le=2100)] | None = None,
    month: Annotated[int, Query(ge=1, le=12)] | None = None,
) -> Response:
    today = date.today()
    resolved_year = year or today.year
    resolved_month = month or today.month
    content = ExportService(db).export_monthly_report_pdf(
        current_user.id, year=resolved_year, month=resolved_month
    )
    filename = f"monthly-report-{resolved_year}-{resolved_month:02d}.pdf"
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.post("/import", response_model=MessageResponse)
async def import_transactions_csv(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    file: Annotated[UploadFile, File()],
) -> MessageResponse:
    raw = await file.read()
    content = raw.decode("utf-8-sig")
    count = ExportService(db).import_transactions_csv(current_user.id, content)
    return MessageResponse(message=f"Imported {count} transaction(s).")
