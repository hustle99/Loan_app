import json
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from auth import get_admin_user, get_reviewer_user
from database import get_db
from ml.features import calculate_emi, processing_fee
from ml.train import train_models
from models import AdminSetting, AuditLog, Document, DocumentChecklist, LoanApplication, LoanRepayment, Notification, User
from routers.applications import repayment_schedule
from schemas import AdminDecisionRequest, AdminSettingOut, AdminUserUpdate, DashboardStats, FinalApprovalRequest, GenericMessage, LoanApplicationOut, LoanApplicationSummary, UserOut


router = APIRouter(prefix="/admin", tags=["Admin"])


def audit(db: Session, user_id: int, action: str, details: str, request: Request) -> None:
    db.add(AuditLog(user_id=user_id, action=action, details=details, ip_address=request.client.host if request.client else "unknown"))


@router.get("/dashboard/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> DashboardStats:
    applications = db.query(LoanApplication).all()
    today = datetime.utcnow().date()
    current_month = datetime.utcnow().month
    current_year = datetime.utcnow().year
    new_today = sum(1 for item in applications if item.created_at.date() == today)
    approved_month = [item for item in applications if item.created_at.month == current_month and item.created_at.year == current_year and item.admin_decision == "approved"]
    rejected_month = [item for item in applications if item.created_at.month == current_month and item.created_at.year == current_year and item.admin_decision == "rejected"]
    defaulted = sum(1 for item in applications if item.application_status == "defaulted")
    return DashboardStats(
        new_applications_today=new_today,
        pending_ai_review=sum(1 for item in applications if item.application_status in {"received", "ai_review"}),
        pending_admin_decision=sum(1 for item in applications if item.application_status == "admin_review"),
        pending_documents=sum(1 for item in applications if item.application_status in {"docs_pending", "docs_review"}),
        approved_this_month=len(approved_month),
        rejected_this_month=len(rejected_month),
        total_disbursed=round(sum(item.approved_amount or 0 for item in applications if item.disbursement_date), 2),
        default_rate=round((defaulted / len(applications)) * 100, 2) if applications else 0,
    )


@router.get("/applications", response_model=list[LoanApplicationSummary])
def list_applications(db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> list[LoanApplicationSummary]:
    return db.query(LoanApplication).order_by(LoanApplication.created_at.desc()).all()


@router.get("/applications/{application_id}", response_model=LoanApplicationOut)
def get_application(application_id: int, db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> LoanApplicationOut:
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    return application


@router.put("/applications/{application_id}/decide", response_model=GenericMessage)
def admin_decide(application_id: int, payload: AdminDecisionRequest, request: Request, db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> GenericMessage:
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    application.admin_decision = payload.decision
    application.admin_decision_by = reviewer_user.id
    application.admin_decision_date = datetime.utcnow()
    application.admin_remarks = payload.remarks
    application.approved_amount = payload.approved_amount
    application.approved_rate = payload.approved_rate
    application.approved_tenure = payload.approved_tenure
    application.processing_fee = payload.processing_fee
    if payload.decision == "approved":
        application.application_status = "docs_pending"
        db.add(Notification(user_id=application.user_id, title="Approved - upload documents", message=f"Congratulations! Your application {application.application_number} is approved. Please upload required documents.", type="success"))
    elif payload.decision == "more_info":
        application.application_status = "admin_review"
        db.add(Notification(user_id=application.user_id, title="More information needed", message=f"Our loan officer needs more information for {application.application_number}.", type="warning"))
    else:
        application.application_status = "rejected"
        db.add(Notification(user_id=application.user_id, title="Application rejected", message=f"Your application {application.application_number} was rejected. Remarks: {payload.remarks}", type="danger"))
    audit(db, reviewer_user.id, "admin_decision", f"Decision {payload.decision} on {application.application_number}", request)
    db.commit()
    return GenericMessage(message="Admin decision recorded")


@router.put("/applications/{application_id}/final-approve", response_model=GenericMessage)
def final_approve(application_id: int, payload: FinalApprovalRequest, request: Request, db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> GenericMessage:
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    checklist = db.query(DocumentChecklist).filter(DocumentChecklist.application_id == application.id).first()
    if checklist and not checklist.is_complete:
        raise HTTPException(status_code=400, detail="All required documents must be verified first")
    application.approved_amount = payload.approved_amount
    application.approved_rate = payload.approved_rate
    application.approved_tenure = payload.approved_tenure
    application.processing_fee = payload.processing_fee
    application.first_emi_date = payload.first_emi_date
    application.approved_emi = calculate_emi(payload.approved_amount, payload.approved_rate, payload.approved_tenure)
    application.application_status = "final_approved"
    db.query(LoanRepayment).filter(LoanRepayment.application_id == application.id).delete()
    for repayment in repayment_schedule(application):
        db.add(repayment)
    db.add(Notification(user_id=application.user_id, title="Final approval", message=f"Your loan of Rs. {payload.approved_amount:,.0f} has been finally approved.", type="success"))
    audit(db, reviewer_user.id, "final_approval", f"Final approved {application.application_number}", request)
    db.commit()
    return GenericMessage(message="Final approval completed")


@router.put("/documents/{document_id}/verify", response_model=GenericMessage)
def verify_document(document_id: int, status: str, request: Request, rejection_reason: str | None = None, db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> GenericMessage:
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    document.status = status
    document.verified_by = reviewer_user.id
    document.verified_date = datetime.utcnow()
    document.rejection_reason = rejection_reason
    checklist = db.query(DocumentChecklist).filter(DocumentChecklist.application_id == document.application_id).first()
    if checklist:
        checklist.verified_count = db.query(Document).filter(Document.application_id == document.application_id, Document.status == "verified").count()
        checklist.is_complete = checklist.verified_count >= len(checklist.required_documents)
    application = db.query(LoanApplication).filter(LoanApplication.id == document.application_id).first()
    if checklist and checklist.is_complete:
        application.application_status = "final_approved"
        db.add(Notification(user_id=application.user_id, title="All documents verified", message="All your documents have been verified successfully.", type="success"))
    elif status == "rejected":
        db.add(Notification(user_id=document.user_id, title="Document rejected", message=f"{document.document_name} was rejected. Reason: {rejection_reason}", type="danger"))
    audit(db, reviewer_user.id, "document_verify", f"{status} document {document.document_name}", request)
    db.commit()
    return GenericMessage(message="Document verification updated")


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)) -> list[UserOut]:
    return db.query(User).order_by(User.created_at.desc()).all()


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: AdminUserUpdate, request: Request, db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)) -> UserOut:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.role:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    audit(db, admin_user.id, "update_user", f"Updated {user.email}", request)
    db.commit()
    db.refresh(user)
    return user


@router.get("/reports/summary")
def report_summary(db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)):
    applications = db.query(LoanApplication).all()
    by_status: dict[str, int] = {}
    by_type: dict[str, int] = {}
    by_state: dict[str, int] = {}
    for item in applications:
        by_status[item.application_status] = by_status.get(item.application_status, 0) + 1
        by_type[item.loan_type] = by_type.get(item.loan_type, 0) + 1
        by_state[item.residence_state] = by_state.get(item.residence_state, 0) + 1
    return {"by_status": by_status, "by_type": by_type, "by_state": by_state}


@router.get("/reports/monthly")
def report_monthly(db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)):
    applications = db.query(LoanApplication).all()
    buckets: dict[str, int] = {}
    for item in applications:
        label = item.created_at.strftime("%Y-%m")
        buckets[label] = buckets.get(label, 0) + 1
    return [{"label": key, "value": value} for key, value in sorted(buckets.items())]


@router.get("/settings", response_model=list[AdminSettingOut])
def get_settings(db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)) -> list[AdminSettingOut]:
    return db.query(AdminSetting).order_by(AdminSetting.key.asc()).all()


@router.put("/settings", response_model=GenericMessage)
def save_settings(payload: dict[str, str], request: Request, db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)) -> GenericMessage:
    for key, value in payload.items():
        setting = db.query(AdminSetting).filter(AdminSetting.key == key).first()
        if not setting:
            setting = AdminSetting(key=key, value=str(value), updated_by=admin_user.id)
            db.add(setting)
        else:
            setting.value = str(value)
            setting.updated_by = admin_user.id
    audit(db, admin_user.id, "settings_update", "Updated admin settings", request)
    db.commit()
    return GenericMessage(message="Settings updated successfully")


@router.get("/audit-logs")
def audit_logs(db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).all()


@router.post("/model/retrain", response_model=GenericMessage)
def retrain_model(request: Request, db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)) -> GenericMessage:
    summary = train_models()
    audit(db, admin_user.id, "retrain_model", "Retrained ML model", request)
    db.commit()
    return GenericMessage(message="Model retrained successfully", data=summary)
