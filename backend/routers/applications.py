from datetime import date, datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth import get_current_user, get_reviewer_user
from database import get_db
from ml.features import calculate_emi, processing_fee
from ml.predict import engine
from models import DocumentChecklist, LoanApplication, LoanRepayment, Notification, User
from schemas import AIReportOut, GenericMessage, LoanApplicationCreate, LoanApplicationOut, LoanApplicationSummary, StatusOut, WhatIfRequest


router = APIRouter(prefix="/applications", tags=["Applications"])
ml_router = APIRouter(prefix="/ml", tags=["AI"])


STAGES = [
    ("received", "Application Submitted"),
    ("ai_review", "AI/ML Analysis"),
    ("admin_review", "Admin Review"),
    ("docs_pending", "Document Upload"),
    ("docs_review", "Document Verification"),
    ("final_approved", "Final Approval"),
    ("disbursed", "Disbursement"),
    ("active", "Active Loan"),
    ("closed", "Closed / Defaulted"),
]


def generate_application_number() -> str:
    return f"LA{datetime.utcnow().year}{uuid4().hex[:6].upper()}"


def add_notification(db: Session, user_id: int, title: str, message: str, type_: str = "info") -> None:
    db.add(Notification(user_id=user_id, title=title, message=message, type=type_))


def notify_review_team(db: Session, application: LoanApplication) -> None:
    reviewers = db.query(User).filter(User.role.in_(["admin", "loan_officer"]), User.is_active.is_(True)).all()
    for reviewer in reviewers:
        add_notification(
            db,
            reviewer.id,
            "New application ready for review",
            f"Application {application.application_number} is ready for admin review.",
            "warning",
        )


def required_documents_for_application(application: LoanApplication) -> list[str]:
    docs = ["Identity Proof", "Address Proof"]
    employment_type = application.employment_type
    loan_type = application.loan_type
    if employment_type == "Salaried":
        docs.extend(["Last 3 Salary Slips", "Last 6 Months Bank Statement", "Form 16", "Employment Letter"])
    elif employment_type in {"Self Employed", "Business Owner"}:
        docs.extend(["Last 2 Years ITR", "Audited Balance Sheet", "Last 6 Months Bank Statement", "Business Registration"])
    elif employment_type == "Farmer":
        docs.extend(["Land Records", "Kisan Credit Card", "Income Certificate"])

    if loan_type == "Home Loan":
        docs.extend(["Property Documents", "Sale Agreement", "Builder NOC", "Building Plan"])
    elif loan_type == "Car Loan":
        docs.extend(["Proforma Invoice"])
    elif loan_type == "Education Loan":
        docs.extend(["Admission Letter", "Fee Structure", "Course Details"])
    return docs


def repayment_schedule(application: LoanApplication) -> list[LoanRepayment]:
    if not application.approved_amount or not application.approved_rate or not application.approved_tenure or not application.first_emi_date:
        return []
    emi_amount = calculate_emi(application.approved_amount, application.approved_rate, application.approved_tenure)
    schedule = []
    current_due_date = application.first_emi_date
    for index in range(1, application.approved_tenure + 1):
        schedule.append(LoanRepayment(application_id=application.id, emi_number=index, due_date=current_due_date, amount_due=emi_amount))
        next_month = current_due_date.month + 1
        next_year = current_due_date.year + (1 if next_month > 12 else 0)
        next_month = 1 if next_month > 12 else next_month
        current_due_date = date(next_year, next_month, min(current_due_date.day, 28))
    return schedule


def fetch_application_for_user(db: Session, current_user: User, application_id: int) -> LoanApplication:
    query = db.query(LoanApplication).filter(LoanApplication.id == application_id)
    if current_user.role not in {"admin", "loan_officer"}:
        query = query.filter(LoanApplication.user_id == current_user.id)
    application = query.first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    return application


def apply_ai_analysis(application: LoanApplication) -> None:
    analysis = engine.analyze(
        {
            "personal_info": application.personal_info,
            "contact_info": application.contact_info,
            "employment_info": application.employment_info,
            "financial_info": application.financial_info,
            "loan_details": application.loan_details,
        }
    )
    application.ai_default_probability = analysis["default_probability"]
    application.ai_risk_category = analysis["risk_category"]
    application.ai_recommended_decision = analysis["recommended_decision"]
    application.ai_suggested_rate = analysis["suggested_interest_rate"]
    application.ai_max_eligible_amount = analysis["max_eligible_amount"]
    application.ai_recommended_tenure = analysis["recommended_tenure"]
    application.ai_shap_values = analysis["shap_values"]
    application.ai_risk_factors = analysis["risk_factors"]
    application.ai_positive_factors = analysis["positive_factors"]
    application.ai_improvement_suggestions = analysis["improvement_suggestions"]
    if application.cibil_score is None:
        application.cibil_score = analysis["cibil_style_score"]


@router.post("", response_model=LoanApplicationOut)
def create_application(payload: LoanApplicationCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> LoanApplicationOut:
    application_data = payload.model_dump(mode="json")
    employment = application_data["employment_info"]
    contact = application_data["contact_info"]
    loan = application_data["loan_details"]

    application = LoanApplication(
        user_id=current_user.id,
        application_number=generate_application_number(),
        application_status="received" if not payload.save_as_draft else "draft",
        loan_type=loan["loan_type"],
        loan_amount_required=loan["loan_amount_required"],
        loan_tenure_months=loan["loan_tenure_months"],
        preferred_emi_date=loan["preferred_emi_date"],
        monthly_income=employment["monthly_income"] + employment.get("other_monthly_income", 0),
        annual_income=employment["annual_income"],
        existing_emi_obligations=employment["existing_emi_obligations"],
        cibil_score=application_data["financial_info"].get("cibil_score"),
        residence_state=contact["state"],
        residence_city=contact["city"],
        employment_type=employment["employment_type"],
        collateral_type=loan["collateral_security"],
        collateral_value=loan.get("collateral_value", 0),
        is_coapplicant=loan["co_applicant"],
        personal_info=application_data["personal_info"],
        contact_info=contact,
        employment_info=employment,
        financial_info=application_data["financial_info"],
        loan_details=loan,
        declaration_info=application_data["declaration_info"],
    )
    db.add(application)
    db.flush()
    checklist = DocumentChecklist(application_id=application.id, required_documents=required_documents_for_application(application))
    db.add(checklist)
    if not payload.save_as_draft:
        apply_ai_analysis(application)
        application.application_status = "admin_review"
        add_notification(
            db,
            current_user.id,
            "Application under admin review",
            f"Your application {application.application_number} has been analyzed by AI and is now under loan officer review.",
            "info",
        )
        notify_review_team(db, application)
    else:
        add_notification(db, current_user.id, "Application saved as draft", f"Your draft application {application.application_number} has been saved successfully.", "success")
    db.commit()
    db.refresh(application)
    return application


@router.get("", response_model=list[LoanApplicationSummary])
def list_applications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[LoanApplicationSummary]:
    query = db.query(LoanApplication)
    if current_user.role not in {"admin", "loan_officer"}:
        query = query.filter(LoanApplication.user_id == current_user.id)
    return query.order_by(LoanApplication.created_at.desc()).all()


@router.get("/my", response_model=list[LoanApplicationSummary])
def my_applications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[LoanApplicationSummary]:
    return db.query(LoanApplication).filter(LoanApplication.user_id == current_user.id).order_by(LoanApplication.created_at.desc()).all()


@router.get("/{application_id}", response_model=LoanApplicationOut)
def get_application(application_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> LoanApplicationOut:
    return fetch_application_for_user(db, current_user, application_id)


@router.get("/{application_id}/status", response_model=StatusOut)
def get_application_status(application_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> StatusOut:
    application = fetch_application_for_user(db, current_user, application_id)
    current_index = next((index for index, item in enumerate(STAGES) if item[0] == application.application_status), 0)
    timeline = [
        {"code": code, "label": label, "state": "done" if index < current_index else "current" if index == current_index else "pending"}
        for index, (code, label) in enumerate(STAGES)
    ]
    next_steps = {
        "received": ["Our AI system will review your application shortly."],
        "ai_review": ["Loan officer will review your application and recommendation."],
        "admin_review": ["Wait for the loan officer decision."],
        "docs_pending": ["Upload all required documents from the Documents page."],
        "docs_review": ["Wait for verification or re-upload rejected files."],
        "final_approved": ["Your final terms are ready. Review approved loan details."],
        "disbursed": ["Track disbursement and repayment schedule."],
        "active": ["Pay EMIs on time and monitor outstanding balance."],
    }
    return StatusOut(application_number=application.application_number, application_status=application.application_status, timeline=timeline, next_steps=next_steps.get(application.application_status, ["Contact support for assistance."]))


@router.delete("/{application_id}", response_model=GenericMessage)
def delete_application(application_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> GenericMessage:
    application = fetch_application_for_user(db, current_user, application_id)
    if application.application_status not in {"received", "draft", "rejected"}:
        raise HTTPException(status_code=400, detail="Only draft, received, or rejected applications can be deleted")
    db.delete(application)
    db.commit()
    return GenericMessage(message="Application deleted successfully")


@ml_router.post("/analyze/{application_id}", response_model=AIReportOut)
def analyze_application(application_id: int, db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> AIReportOut:
    application = fetch_application_for_user(db, reviewer_user, application_id)
    apply_ai_analysis(application)
    application.application_status = "admin_review"
    db.commit()
    analysis = {
        "default_probability": application.ai_default_probability,
        "risk_category": application.ai_risk_category,
        "cibil_style_score": application.cibil_score,
        "suggested_interest_rate": application.ai_suggested_rate,
        "max_eligible_amount": application.ai_max_eligible_amount,
        "recommended_tenure": application.ai_recommended_tenure,
        "shap_values": application.ai_shap_values,
        "risk_factors": application.ai_risk_factors,
        "positive_factors": application.ai_positive_factors,
        "improvement_suggestions": application.ai_improvement_suggestions,
    }
    return AIReportOut(
        default_probability=analysis["default_probability"],
        risk_category=analysis["risk_category"],
        cibil_style_score=analysis["cibil_style_score"],
        suggested_interest_rate=analysis["suggested_interest_rate"],
        max_eligible_amount=analysis["max_eligible_amount"],
        recommended_tenure=analysis["recommended_tenure"],
        shap_values=analysis["shap_values"],
        risk_factors=analysis["risk_factors"],
        positive_factors=analysis["positive_factors"],
        improvement_suggestions=analysis["improvement_suggestions"],
    )


@ml_router.get("/report/{application_id}", response_model=AIReportOut)
def get_ai_report(application_id: int, db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> AIReportOut:
    application = fetch_application_for_user(db, reviewer_user, application_id)
    if application.ai_default_probability is None:
        raise HTTPException(status_code=400, detail="AI analysis has not been run yet")
    return AIReportOut(
        default_probability=application.ai_default_probability,
        risk_category=application.ai_risk_category or "Unknown",
        cibil_style_score=application.cibil_score or 650,
        suggested_interest_rate=application.ai_suggested_rate or "0%",
        max_eligible_amount=application.ai_max_eligible_amount or 0,
        recommended_tenure=application.ai_recommended_tenure or application.loan_tenure_months,
        shap_values=application.ai_shap_values,
        risk_factors=application.ai_risk_factors,
        positive_factors=application.ai_positive_factors,
        improvement_suggestions=application.ai_improvement_suggestions,
    )


@ml_router.post("/whatif/{application_id}", response_model=AIReportOut)
def what_if(application_id: int, payload: WhatIfRequest, db: Session = Depends(get_db), reviewer_user: User = Depends(get_reviewer_user)) -> AIReportOut:
    application = fetch_application_for_user(db, reviewer_user, application_id)
    employment_info = dict(application.employment_info)
    loan_details = dict(application.loan_details)
    financial_info = dict(application.financial_info)
    if payload.monthly_income is not None:
        employment_info["monthly_income"] = payload.monthly_income
        employment_info["annual_income"] = payload.monthly_income * 12
    if payload.loan_amount_required is not None:
        loan_details["loan_amount_required"] = payload.loan_amount_required
    if payload.loan_tenure_months is not None:
        loan_details["loan_tenure_months"] = payload.loan_tenure_months
    if payload.existing_emi_obligations is not None:
        employment_info["existing_emi_obligations"] = payload.existing_emi_obligations
    if payload.cibil_score is not None:
        financial_info["cibil_score"] = payload.cibil_score

    analysis = engine.analyze(
        {
            "personal_info": application.personal_info,
            "contact_info": application.contact_info,
            "employment_info": employment_info,
            "financial_info": financial_info,
            "loan_details": loan_details,
        }
    )
    return AIReportOut(
        default_probability=analysis["default_probability"],
        risk_category=analysis["risk_category"],
        cibil_style_score=analysis["cibil_style_score"],
        suggested_interest_rate=analysis["suggested_interest_rate"],
        max_eligible_amount=analysis["max_eligible_amount"],
        recommended_tenure=analysis["recommended_tenure"],
        shap_values=analysis["shap_values"],
        risk_factors=analysis["risk_factors"],
        positive_factors=analysis["positive_factors"],
        improvement_suggestions=analysis["improvement_suggestions"],
    )
