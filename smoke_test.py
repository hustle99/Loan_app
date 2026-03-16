from __future__ import annotations

import argparse
import io
import sys
import time
from dataclasses import dataclass

import requests


@dataclass
class Credential:
    label: str
    identity: str
    password: str
    expected_role: str


CREDENTIALS = [
    Credential("Admin", "admin@loanapp.com", "Admin@123", "admin"),
    Credential("Loan Officer", "officer@loanapp.com", "Officer@123", "loan_officer"),
    Credential("User", "rahul.sharma@gmail.com", "User@123", "user"),
]


class SmokeTestError(RuntimeError):
    pass


def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise SmokeTestError(message)


def call(session: requests.Session, method: str, url: str, expected: int = 200, **kwargs):
    response = session.request(method, url, timeout=30, **kwargs)
    if response.status_code != expected:
        raise SmokeTestError(f"{method} {url} returned {response.status_code}: {response.text}")
    if response.headers.get("content-type", "").startswith("application/json"):
        return response.json()
    return response.text


def login(base_url: str, identity: str, password: str) -> tuple[requests.Session, dict]:
    session = requests.Session()
    payload = {"identity": identity, "password": password}
    data = call(session, "POST", f"{base_url}/auth/login", json=payload)
    session.headers["Authorization"] = f"Bearer {data['access_token']}"
    return session, data


def build_application_payload() -> dict:
    suffix = str(int(time.time()))[-6:]
    return {
        "personal_info": {
            "full_name": f"Rahul Sharma {suffix}",
            "date_of_birth": "1993-05-14",
            "age": 32,
            "gender": "Male",
            "marital_status": "Married",
            "number_of_dependents": 2,
            "father_or_spouse_name": "Ramesh Sharma",
            "mother_name": "Sunita Sharma",
            "nationality": "Indian",
            "religion": "Hindu",
            "caste_category": "General",
            "pan_card_number": "ABCPS1234R",
            "aadhaar_number": "234567891234",
            "voter_id": None,
            "passport_number": None,
            "driving_license": None,
        },
        "contact_info": {
            "current_address_line_1": "Flat 12, MG Road",
            "current_address_line_2": "Near Metro Station",
            "city": "Mumbai",
            "state": "Maharashtra",
            "pin_code": "400001",
            "residence_type": "Rented",
            "years_at_current_address": 3,
            "same_as_current_address": False,
            "permanent_address": None,
            "mobile_number": "9876543210",
            "alternate_mobile_number": "9876501234",
            "email_address": "rahul.sharma@gmail.com",
            "emergency_contact_name": "Priya Sharma",
            "emergency_contact_number": "9876504321",
        },
        "employment_info": {
            "employment_type": "Salaried",
            "company_name": "TechNova India Pvt Ltd",
            "company_type": "Private",
            "designation": "Senior Analyst",
            "department": "Operations",
            "employee_id": f"EMP{suffix}",
            "work_experience_years": 6,
            "work_experience_months": 4,
            "total_work_experience_years": 8,
            "office_address": "BKC Complex, Mumbai",
            "office_pin_code": "400051",
            "office_phone_number": None,
            "monthly_income": 95000,
            "other_monthly_income": 5000,
            "annual_income": 1200000,
            "existing_emi_obligations": 12000,
            "itr_filed": True,
            "itr_amount_last_year": 1180000,
        },
        "financial_info": {
            "bank_name": "State Bank of India",
            "bank_account_number": "123456789012",
            "ifsc_code": "SBIN0123456",
            "account_type": "Salary",
            "account_holder_name": "Rahul Sharma",
            "years_with_bank": 6,
            "cibil_score": 742,
            "existing_loans": ["Credit Card"],
            "total_outstanding_loans": 85000,
            "monthly_emi_existing_loans": 12000,
            "credit_cards_count": 2,
            "credit_card_limit": 250000,
            "credit_card_outstanding": 28000,
            "past_loan_defaults": False,
            "bankruptcy_history": False,
            "cheque_bounce_history": False,
        },
        "loan_details": {
            "loan_type": "Personal Loan",
            "loan_amount_required": 450000,
            "loan_purpose": "Medical Emergency",
            "loan_tenure_months": 24,
            "preferred_emi_date": 5,
            "co_applicant": False,
            "co_applicant_name": None,
            "co_applicant_pan": None,
            "co_applicant_income": 0,
            "collateral_security": "None",
            "collateral_value": 0,
            "reference_1": {"name": "Aman Verma", "mobile": "9876501111", "relation": "Friend"},
            "reference_2": {"name": "Neha Verma", "mobile": "9876502222", "relation": "Relative"},
        },
        "declaration_info": {
            "declaration_accepted": True,
            "e_signature": "Rahul Sharma",
        },
        "save_as_draft": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test the Indian Loan Management System")
    parser.add_argument("--base-url", default="http://127.0.0.1:8002", help="Backend base URL")
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")

    try:
        health = requests.get(f"{base_url}/health", timeout=15)
        ensure(health.status_code == 200, f"Health check failed: {health.text}")
        print(f"[PASS] Health check: {health.json()}")

        sessions: dict[str, requests.Session] = {}

        for cred in CREDENTIALS:
            session, data = login(base_url, cred.identity, cred.password)
            sessions[cred.label] = session
            ensure(data["user"]["role"] == cred.expected_role, f"{cred.label} role mismatch")
            me = call(session, "GET", f"{base_url}/auth/me")
            ensure(me["email"] == cred.identity, f"{cred.label} /auth/me mismatch")
            notifications = call(session, "GET", f"{base_url}/notifications")
            ensure(isinstance(notifications, list), f"{cred.label} notifications did not return a list")
            print(f"[PASS] {cred.label} login, profile, and notifications")

        officer_admin_resp = sessions["Loan Officer"].get(f"{base_url}/admin/dashboard/stats", timeout=20)
        ensure(officer_admin_resp.status_code == 403, "Loan officer should not have admin dashboard access")
        print("[PASS] Loan officer admin restriction")

        user_session = sessions["User"]
        application = call(user_session, "POST", f"{base_url}/applications", json=build_application_payload())
        application_id = application["id"]
        application_number = application["application_number"]
        ensure(application["application_status"] == "admin_review", "New submission did not move to admin_review")
        ensure(application["ai_recommended_decision"] is not None, "AI recommendation missing after submission")
        print(f"[PASS] User submission auto-routed to admin review: {application_number}")

        status = call(user_session, "GET", f"{base_url}/applications/{application_id}/status")
        ensure(status["application_status"] == "admin_review", "User status endpoint mismatch")
        print("[PASS] User application status endpoint")

        admin_session = sessions["Admin"]
        admin_apps = call(admin_session, "GET", f"{base_url}/admin/applications")
        matched = next((item for item in admin_apps if item["id"] == application_id), None)
        ensure(matched is not None, "Application not visible in admin list")
        ensure(matched["application_status"] == "admin_review", "Admin list status mismatch")
        print("[PASS] Admin application listing")

        admin_detail = call(admin_session, "GET", f"{base_url}/admin/applications/{application_id}")
        ensure(admin_detail["ai_recommended_decision"] is not None, "Admin detail missing AI decision")
        ensure(admin_detail["ai_shap_values"] is not None, "Admin detail missing SHAP values")
        print("[PASS] Admin application detail with AI report")

        decision_payload = {
            "decision": "approved",
            "remarks": "Smoke test approval",
            "approved_amount": 400000,
            "approved_rate": 12.5,
            "approved_tenure": 24,
            "processing_fee": 4000,
        }
        call(admin_session, "PUT", f"{base_url}/admin/applications/{application_id}/decide", json=decision_payload)
        status_after_decision = call(user_session, "GET", f"{base_url}/applications/{application_id}/status")
        ensure(status_after_decision["application_status"] == "docs_pending", "Admin approval did not move app to docs_pending")
        print("[PASS] Admin decision workflow")

        fake_pdf = io.BytesIO(b"%PDF-1.4 smoke test document")
        upload_response = user_session.post(
            f"{base_url}/documents/upload/{application_id}",
            params={"document_type": "Identity Proof"},
            files={"file": ("aadhaar.pdf", fake_pdf, "application/pdf")},
            timeout=30,
        )
        ensure(upload_response.status_code == 200, f"Document upload failed: {upload_response.text}")
        print("[PASS] User document upload after approval")

        document_listing = call(user_session, "GET", f"{base_url}/documents/{application_id}")
        ensure(len(document_listing["documents"]) >= 1, "Uploaded document not returned in listing")
        print("[PASS] Document listing")

        print("")
        print("Smoke test completed successfully.")
        print(f"Verified application: {application_number}")
        return 0
    except SmokeTestError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    except requests.RequestException as exc:
        print(f"[FAIL] Network error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
