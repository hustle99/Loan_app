from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


PAN_PATTERN = r"^[A-Z]{5}[0-9]{4}[A-Z]$"
AADHAAR_PATTERN = r"^[2-9][0-9]{11}$"
IFSC_PATTERN = r"^[A-Z]{4}0[0-9]{6}$"
MOBILE_PATTERN = r"^[6-9][0-9]{9}$"
PIN_PATTERN = r"^[1-9][0-9]{5}$"


class UserBase(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    mobile_number: str = Field(pattern=MOBILE_PATTERN)


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)
    pan_number: str = Field(pattern=PAN_PATTERN)


class UserLogin(BaseModel):
    identity: str
    password: str


class UserUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    mobile_number: str = Field(pattern=MOBILE_PATTERN)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def check_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class UserOut(UserBase):
    id: int
    pan_number: str | None = None
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PersonalInfo(BaseModel):
    full_name: str
    date_of_birth: date
    age: int = Field(ge=21, le=65)
    gender: str
    marital_status: str
    number_of_dependents: int = Field(ge=0, le=15)
    father_or_spouse_name: str
    mother_name: str
    nationality: str
    religion: str | None = None
    caste_category: str
    pan_card_number: str = Field(pattern=PAN_PATTERN)
    aadhaar_number: str = Field(pattern=AADHAAR_PATTERN)
    voter_id: str | None = None
    passport_number: str | None = None
    driving_license: str | None = None


class ContactInfo(BaseModel):
    current_address_line_1: str
    current_address_line_2: str | None = None
    city: str
    state: str
    pin_code: str = Field(pattern=PIN_PATTERN)
    residence_type: str
    years_at_current_address: float = Field(ge=0)
    same_as_current_address: bool = False
    permanent_address: dict[str, str] | None = None
    mobile_number: str = Field(pattern=MOBILE_PATTERN)
    alternate_mobile_number: str | None = Field(default=None, pattern=MOBILE_PATTERN)
    email_address: EmailStr
    emergency_contact_name: str
    emergency_contact_number: str = Field(pattern=MOBILE_PATTERN)


class EmploymentInfo(BaseModel):
    employment_type: str
    company_name: str
    company_type: str
    designation: str
    department: str | None = None
    employee_id: str | None = None
    work_experience_years: int = Field(ge=0, le=50)
    work_experience_months: int = Field(ge=0, le=11)
    total_work_experience_years: float = Field(ge=0, le=50)
    office_address: str
    office_pin_code: str = Field(pattern=PIN_PATTERN)
    office_phone_number: str | None = None
    monthly_income: float = Field(ge=15000)
    other_monthly_income: float = Field(ge=0)
    annual_income: float = Field(ge=180000)
    existing_emi_obligations: float = Field(ge=0)
    itr_filed: bool
    itr_amount_last_year: float = Field(ge=0)


class FinancialInfo(BaseModel):
    bank_name: str
    bank_account_number: str
    ifsc_code: str = Field(pattern=IFSC_PATTERN)
    account_type: str
    account_holder_name: str
    years_with_bank: float = Field(ge=0)
    cibil_score: int | None = Field(default=None, ge=300, le=900)
    existing_loans: list[str] = Field(default_factory=list)
    total_outstanding_loans: float = Field(ge=0)
    monthly_emi_existing_loans: float = Field(ge=0)
    credit_cards_count: int = Field(ge=0)
    credit_card_limit: float = Field(ge=0)
    credit_card_outstanding: float = Field(ge=0)
    past_loan_defaults: bool = False
    bankruptcy_history: bool = False
    cheque_bounce_history: bool = False


class ReferenceParty(BaseModel):
    name: str
    mobile: str = Field(pattern=MOBILE_PATTERN)
    relation: str


class LoanDetails(BaseModel):
    loan_type: str
    loan_amount_required: float = Field(ge=10000, le=10000000)
    loan_purpose: str
    loan_tenure_months: int = Field(ge=6, le=240)
    preferred_emi_date: int = Field(ge=1, le=28)
    co_applicant: bool = False
    co_applicant_name: str | None = None
    co_applicant_pan: str | None = None
    co_applicant_income: float = Field(default=0, ge=0)
    collateral_security: str = "None"
    collateral_value: float = Field(default=0, ge=0)
    reference_1: ReferenceParty
    reference_2: ReferenceParty

    @field_validator("co_applicant_pan")
    @classmethod
    def validate_pan_optional(cls, value: str | None):
        if value is None or value == "":
            return value
        import re
        if not re.match(PAN_PATTERN, value):
            raise ValueError("Invalid co-applicant PAN")
        return value


class DeclarationInfo(BaseModel):
    declaration_accepted: bool
    e_signature: str


class LoanApplicationCreate(BaseModel):
    personal_info: PersonalInfo
    contact_info: ContactInfo
    employment_info: EmploymentInfo
    financial_info: FinancialInfo
    loan_details: LoanDetails
    declaration_info: DeclarationInfo
    save_as_draft: bool = False

    @model_validator(mode="after")
    def validate_ratios(self):
        monthly_income = self.employment_info.monthly_income + self.employment_info.other_monthly_income
        tentative_emi = max(self.loan_details.loan_amount_required / self.loan_details.loan_tenure_months, 1)
        if tentative_emi > monthly_income * 0.5:
            raise ValueError("Estimated EMI exceeds 50% of monthly income")
        if not self.declaration_info.declaration_accepted and not self.save_as_draft:
            raise ValueError("Declaration must be accepted before submission")
        return self


class LoanApplicationSummary(BaseModel):
    id: int
    application_number: str
    application_status: str
    loan_type: str
    loan_amount_required: float
    loan_tenure_months: int
    monthly_income: float
    cibil_score: int | None = None
    residence_state: str
    ai_risk_category: str | None = None
    admin_decision: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LoanApplicationOut(LoanApplicationSummary):
    personal_info: dict[str, Any]
    contact_info: dict[str, Any]
    employment_info: dict[str, Any]
    financial_info: dict[str, Any]
    loan_details: dict[str, Any]
    declaration_info: dict[str, Any]
    ai_default_probability: float | None = None
    ai_recommended_decision: str | None = None
    ai_suggested_rate: str | None = None
    ai_max_eligible_amount: float | None = None
    ai_recommended_tenure: int | None = None
    ai_shap_values: dict[str, float] | None = None
    ai_risk_factors: list[str] | None = None
    ai_positive_factors: list[str] | None = None
    ai_improvement_suggestions: list[str] | None = None
    approved_amount: float | None = None
    approved_rate: float | None = None
    approved_tenure: int | None = None
    approved_emi: float | None = None
    processing_fee: float | None = None
    first_emi_date: date | None = None
    disbursement_date: datetime | None = None


class StatusOut(BaseModel):
    application_number: str
    application_status: str
    timeline: list[dict[str, Any]]
    next_steps: list[str]


class AIReportOut(BaseModel):
    default_probability: float
    risk_category: str
    cibil_style_score: int
    suggested_interest_rate: str
    max_eligible_amount: float
    recommended_tenure: int
    shap_values: dict[str, float]
    risk_factors: list[str]
    positive_factors: list[str]
    improvement_suggestions: list[str]


class WhatIfRequest(BaseModel):
    monthly_income: float | None = None
    loan_amount_required: float | None = None
    loan_tenure_months: int | None = None
    existing_emi_obligations: float | None = None
    cibil_score: int | None = Field(default=None, ge=300, le=900)


class DocumentOut(BaseModel):
    id: int
    application_id: int
    document_type: str
    document_name: str
    file_path: str
    file_size: int
    upload_date: datetime
    status: str
    rejection_reason: str | None = None

    model_config = ConfigDict(from_attributes=True)


class DocumentChecklistOut(BaseModel):
    required_documents: list[str]
    uploaded_count: int
    verified_count: int
    is_complete: bool

    model_config = ConfigDict(from_attributes=True)


class AdminDecisionRequest(BaseModel):
    decision: str
    remarks: str
    approved_amount: float | None = None
    approved_rate: float | None = None
    approved_tenure: int | None = None
    processing_fee: float | None = None


class FinalApprovalRequest(BaseModel):
    approved_amount: float = Field(gt=0)
    approved_rate: float = Field(gt=0)
    approved_tenure: int = Field(ge=6, le=240)
    processing_fee: float = Field(ge=1000, le=25000)
    first_emi_date: date


class AdminUserUpdate(BaseModel):
    role: str | None = None
    is_active: bool | None = None


class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    type: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdminSettingOut(BaseModel):
    key: str
    value: str
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DashboardStats(BaseModel):
    new_applications_today: int
    pending_ai_review: int
    pending_admin_decision: int
    pending_documents: int
    approved_this_month: int
    rejected_this_month: int
    total_disbursed: float
    default_rate: float


class UserLoanSummary(BaseModel):
    active_applications: int
    pending_documents: int
    approved_loans: int
    outstanding_balance: float


class GenericMessage(BaseModel):
    message: str
    data: dict[str, Any] | None = None


class DeleteAccountRequest(BaseModel):
    password: str
