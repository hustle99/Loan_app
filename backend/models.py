from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    mobile_number: Mapped[str] = mapped_column(String(15), unique=True, index=True, nullable=False)
    pan_number: Mapped[str | None] = mapped_column(String(10), nullable=True)
    role: Mapped[str] = mapped_column(String(30), default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    loan_applications: Mapped[list["LoanApplication"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="LoanApplication.user_id",
    )
    documents: Mapped[list["Document"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="Document.user_id",
    )
    notifications: Mapped[list["Notification"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class LoanApplication(Base):
    __tablename__ = "loan_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    application_number: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    application_status: Mapped[str] = mapped_column(String(40), default="received")
    loan_type: Mapped[str] = mapped_column(String(60), nullable=False)
    loan_amount_required: Mapped[float] = mapped_column(Float, nullable=False)
    loan_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    preferred_emi_date: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_income: Mapped[float] = mapped_column(Float, nullable=False)
    annual_income: Mapped[float] = mapped_column(Float, nullable=False)
    existing_emi_obligations: Mapped[float] = mapped_column(Float, default=0)
    cibil_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    residence_state: Mapped[str] = mapped_column(String(60), nullable=False)
    residence_city: Mapped[str] = mapped_column(String(80), nullable=False)
    employment_type: Mapped[str] = mapped_column(String(40), nullable=False)
    collateral_type: Mapped[str] = mapped_column(String(60), default="None")
    collateral_value: Mapped[float] = mapped_column(Float, default=0)
    is_coapplicant: Mapped[bool] = mapped_column(Boolean, default=False)
    personal_info: Mapped[dict] = mapped_column(JSON, default=dict)
    contact_info: Mapped[dict] = mapped_column(JSON, default=dict)
    employment_info: Mapped[dict] = mapped_column(JSON, default=dict)
    financial_info: Mapped[dict] = mapped_column(JSON, default=dict)
    loan_details: Mapped[dict] = mapped_column(JSON, default=dict)
    declaration_info: Mapped[dict] = mapped_column(JSON, default=dict)
    ai_default_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_risk_category: Mapped[str | None] = mapped_column(String(40), nullable=True)
    ai_recommended_decision: Mapped[str | None] = mapped_column(String(60), nullable=True)
    ai_suggested_rate: Mapped[str | None] = mapped_column(String(20), nullable=True)
    ai_max_eligible_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_recommended_tenure: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ai_shap_values: Mapped[dict] = mapped_column(JSON, default=dict)
    ai_risk_factors: Mapped[list] = mapped_column(JSON, default=list)
    ai_positive_factors: Mapped[list] = mapped_column(JSON, default=list)
    ai_improvement_suggestions: Mapped[list] = mapped_column(JSON, default=list)
    admin_decision: Mapped[str | None] = mapped_column(String(60), nullable=True)
    admin_decision_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    admin_decision_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    admin_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    approved_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    approved_tenure: Mapped[int | None] = mapped_column(Integer, nullable=True)
    approved_emi: Mapped[float | None] = mapped_column(Float, nullable=True)
    processing_fee: Mapped[float | None] = mapped_column(Float, nullable=True)
    first_emi_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    disbursement_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="loan_applications", foreign_keys=[user_id])
    admin_user: Mapped["User"] = relationship(foreign_keys=[admin_decision_by])
    documents: Mapped[list["Document"]] = relationship(back_populates="application", cascade="all, delete-orphan")
    checklist: Mapped["DocumentChecklist"] = relationship(back_populates="application", cascade="all, delete-orphan", uselist=False)
    repayments: Mapped[list["LoanRepayment"]] = relationship(back_populates="application", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    document_type: Mapped[str] = mapped_column(String(80), nullable=False)
    document_name: Mapped[str] = mapped_column(String(180), nullable=False)
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    upload_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(30), default="uploaded")
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    verified_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    application: Mapped["LoanApplication"] = relationship(back_populates="documents")
    user: Mapped["User"] = relationship(back_populates="documents", foreign_keys=[user_id])


class DocumentChecklist(Base):
    __tablename__ = "document_checklist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"), unique=True, nullable=False)
    required_documents: Mapped[list] = mapped_column(JSON, default=list)
    uploaded_count: Mapped[int] = mapped_column(Integer, default=0)
    verified_count: Mapped[int] = mapped_column(Integer, default=0)
    is_complete: Mapped[bool] = mapped_column(Boolean, default=False)

    application: Mapped["LoanApplication"] = relationship(back_populates="checklist")


class LoanRepayment(Base):
    __tablename__ = "loan_repayments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"), nullable=False)
    emi_number: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount_due: Mapped[float] = mapped_column(Float, nullable=False)
    amount_paid: Mapped[float] = mapped_column(Float, default=0)
    payment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    payment_mode: Mapped[str | None] = mapped_column(String(40), nullable=True)
    transaction_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending")

    application: Mapped["LoanApplication"] = relationship(back_populates="repayments")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String(20), default="info")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), default="unknown")
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="audit_logs")


class AdminSetting(Base):
    __tablename__ = "admin_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
