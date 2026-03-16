from io import BytesIO

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from auth import get_admin_user
from database import get_db
from models import LoanApplication


router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/summary")
def summary(db: Session = Depends(get_db), admin_user=Depends(get_admin_user)):
    items = db.query(LoanApplication).all()
    total = len(items)
    approved = sum(1 for item in items if item.admin_decision == "approved")
    rejected = sum(1 for item in items if item.admin_decision == "rejected")
    disbursed = sum((item.approved_amount or 0) for item in items if item.disbursement_date)
    return {
        "total_applications": total,
        "approved": approved,
        "rejected": rejected,
        "disbursed_amount": round(disbursed, 2),
        "approval_rate": round((approved / total) * 100, 2) if total else 0,
    }


@router.get("/monthly")
def monthly(db: Session = Depends(get_db), admin_user=Depends(get_admin_user)):
    items = db.query(LoanApplication).all()
    buckets: dict[str, int] = {}
    for item in items:
        label = item.created_at.strftime("%Y-%m")
        buckets[label] = buckets.get(label, 0) + 1
    return [{"label": key, "value": value} for key, value in sorted(buckets.items())]


@router.get("/risk-distribution")
def risk_distribution(db: Session = Depends(get_db), admin_user=Depends(get_admin_user)):
    items = db.query(LoanApplication).all()
    buckets: dict[str, int] = {}
    for item in items:
        label = item.ai_risk_category or "Not Analysed"
        buckets[label] = buckets.get(label, 0) + 1
    return [{"label": key, "value": value} for key, value in buckets.items()]


@router.get("/export/pdf")
def export_pdf(db: Session = Depends(get_db), admin_user=Depends(get_admin_user)):
    items = db.query(LoanApplication).order_by(LoanApplication.created_at.desc()).all()
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle("Indian Loan Management Report")
    pdf.drawString(40, 810, "Intelligent Credit Risk Assessment System - Admin Report")
    y = 780
    for item in items[:30]:
        pdf.drawString(40, y, f"{item.application_number} | {item.loan_type} | Rs. {item.loan_amount_required:,.0f} | {item.application_status}")
        y -= 18
        if y < 60:
            pdf.showPage()
            y = 800
    pdf.save()
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=admin-report.pdf"})


@router.get("/export/excel")
def export_excel(db: Session = Depends(get_db), admin_user=Depends(get_admin_user)):
    items = db.query(LoanApplication).order_by(LoanApplication.created_at.desc()).all()
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Loan Report"
    sheet.append(["Application Number", "Loan Type", "Amount", "Status", "AI Risk", "Approved Amount"])
    for item in items:
        sheet.append([item.application_number, item.loan_type, item.loan_amount_required, item.application_status, item.ai_risk_category or "-", item.approved_amount or 0])
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return StreamingResponse(stream, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=admin-report.xlsx"})
