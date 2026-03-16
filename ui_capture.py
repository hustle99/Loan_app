from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from typing import Any

import requests
from playwright.sync_api import BrowserContext, Page, TimeoutError as PlaywrightTimeoutError, sync_playwright


FRONTEND_DEFAULT = "http://127.0.0.1:5500"
BACKEND_DEFAULT = "http://127.0.0.1:8002"


USERS = {
    "admin": {"identity": "admin@loanapp.com", "password": "Admin@123"},
    "loan_officer": {"identity": "officer@loanapp.com", "password": "Officer@123"},
    "user": {"identity": "rahul.sharma@gmail.com", "password": "User@123"},
}


def ensure_http_ok(url: str, label: str) -> None:
    response = requests.get(url, timeout=20)
    response.raise_for_status()
    print(f"[ok] {label}: {url}")


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


class ScreenshotRecorder:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.records: list[dict[str, str]] = []

    def capture(self, page: Page, role: str, name: str, note: str) -> Path:
        role_dir = self.output_dir / role
        role_dir.mkdir(parents=True, exist_ok=True)
        path = role_dir / f"{slugify(name)}.png"
        page.screenshot(path=str(path), full_page=True)
        self.records.append({"role": role, "screen": name, "note": note, "path": str(path.relative_to(self.output_dir.parent))})
        print(f"[shot] {role} -> {name}")
        return path

    def write_manifest(self) -> None:
        manifest_path = self.output_dir / "manifest.md"
        lines = [
            "# Screenshot Manifest",
            "",
            "Use the image paths below to paste screenshots into Word in workflow order.",
            "",
            "| Role | Screen | Purpose | File |",
            "| --- | --- | --- | --- |",
        ]
        for record in self.records:
            lines.append(f"| {record['role']} | {record['screen']} | {record['note']} | `{record['path']}` |")
        manifest_path.write_text("\n".join(lines), encoding="utf-8")

        json_path = self.output_dir / "manifest.json"
        json_path.write_text(json.dumps(self.records, indent=2), encoding="utf-8")


def wait_for_ui(page: Page) -> None:
    page.wait_for_load_state("domcontentloaded")
    page.wait_for_timeout(1200)


def click_step_button(page: Page, step: int, label: str) -> None:
    page.locator(f'section[data-step="{step}"] button', has_text=label).click()


def login(page: Page, frontend_url: str, identity: str, password: str) -> None:
    page.goto(f"{frontend_url}/login.html", wait_until="domcontentloaded")
    page.locator('input[name="identity"]').fill(identity)
    page.locator('input[name="password"]').fill(password)
    page.locator('button[type="submit"]').click()
    page.wait_for_timeout(2000)


def fill_apply_workflow(page: Page, frontend_url: str, recorder: ScreenshotRecorder) -> int:
    page.goto(f"{frontend_url}/apply.html", wait_until="domcontentloaded")
    wait_for_ui(page)

    page.locator("#full_name").fill("Rahul Sharma Workflow")
    page.locator("#date_of_birth").fill("1993-05-14")
    page.locator("#age").fill("32")
    page.locator("#father_spouse").fill("Ramesh Sharma")
    page.locator("#mother_name").fill("Sunita Sharma")
    page.locator("#pan_card_number").fill("ABCPS1234R")
    page.locator("#aadhaar_number").fill("234567891234")
    recorder.capture(page, "user", "apply-step-1-personal", "User personal information step")
    click_step_button(page, 1, "Next")

    page.locator("#current_address_line_1").fill("Flat 12, MG Road")
    page.locator("#current_address_line_2").fill("Near Metro Station")
    page.locator("#city").fill("Mumbai")
    page.locator("#state").fill("Maharashtra")
    page.locator("#pin_code").fill("400001")
    page.locator("#years_at_current_address").fill("3")
    page.locator("#mobile_number").fill("9876543210")
    page.locator("#alternate_mobile_number").fill("9876501234")
    page.locator("#email_address").fill("rahul.sharma@gmail.com")
    page.locator("#emergency_contact_name").fill("Priya Sharma")
    page.locator("#emergency_contact_number").fill("9876504321")
    recorder.capture(page, "user", "apply-step-2-contact", "User contact information step")
    click_step_button(page, 2, "Next")

    page.locator("#company_name").fill("TechNova India Pvt Ltd")
    page.locator("#designation").fill("Senior Analyst")
    page.locator("#work_experience_years").fill("6")
    page.locator("#work_experience_months").fill("4")
    page.locator("#total_work_experience_years").fill("8")
    page.locator("#office_address").fill("BKC Complex, Mumbai")
    page.locator("#office_pin_code").fill("400051")
    page.locator("#monthly_income").fill("95000")
    page.locator("#other_monthly_income").fill("5000")
    page.locator("#existing_emi_obligations").fill("12000")
    recorder.capture(page, "user", "apply-step-3-employment", "User employment step")
    click_step_button(page, 3, "Next")

    page.locator("#bank_name").fill("State Bank of India")
    page.locator("#bank_account_number").fill("123456789012")
    page.locator("#ifsc_code").fill("SBIN0123456")
    page.locator("#years_with_bank").fill("6")
    page.locator("#cibil_score").fill("742")
    page.locator("#total_outstanding_loans").fill("85000")
    page.locator("#credit_card_limit").fill("250000")
    page.locator("#credit_card_outstanding").fill("28000")
    page.locator("#monthly_emi_existing_loans").fill("12000")
    recorder.capture(page, "user", "apply-step-4-financial", "User financial step")
    click_step_button(page, 4, "Next")

    page.locator("#loan_amount_required").fill("450000")
    page.locator("#loan_purpose").fill("Medical Emergency")
    page.locator("#loan_tenure_months").fill("24")
    page.locator("#preferred_emi_date").fill("5")
    recorder.capture(page, "user", "apply-step-5-loan", "User loan details step")
    click_step_button(page, 5, "Next")

    page.locator("#declaration_accepted").check()
    page.locator("#e_signature").fill("Rahul Sharma")
    recorder.capture(page, "user", "apply-step-6-review", "User review and declaration step")
    click_step_button(page, 6, "Submit Application")

    page.wait_for_url(re.compile(r".*application-status\.html\?id=\d+"), timeout=20000)
    wait_for_ui(page)
    recorder.capture(page, "user", "application-status", "Application status timeline after submission")

    current_url = page.url
    match = re.search(r"id=(\d+)", current_url)
    if not match:
        raise RuntimeError("Could not determine application id from application status URL")
    return int(match.group(1))


def upload_demo_document(page: Page, frontend_url: str, app_id: int, recorder: ScreenshotRecorder, output_dir: Path) -> None:
    upload_file = output_dir / "demo-identity-proof.pdf"
    upload_file.write_bytes(b"%PDF-1.4 demo identity document for screenshot workflow")
    page.goto(f"{frontend_url}/documents.html?id={app_id}", wait_until="domcontentloaded")
    wait_for_ui(page)
    recorder.capture(page, "user", "documents-pending", "Documents page before upload")
    page.locator("#documentType").select_option(label="Identity Proof")
    page.locator("#documentFile").set_input_files(str(upload_file))
    page.locator("#uploadDocumentBtn").click()
    page.wait_for_timeout(2000)
    recorder.capture(page, "user", "documents-after-upload", "Documents page after upload")


def capture_user_workflow(browser_context: BrowserContext, frontend_url: str, recorder: ScreenshotRecorder, output_dir: Path) -> int:
    page = browser_context.new_page()
    login(page, frontend_url, USERS["user"]["identity"], USERS["user"]["password"])
    page.wait_for_url(re.compile(r".*(user-dashboard|admin-dashboard)\.html"), timeout=15000)
    wait_for_ui(page)
    recorder.capture(page, "user", "dashboard", "User dashboard after login")

    app_id = fill_apply_workflow(page, frontend_url, recorder)

    page.goto(f"{frontend_url}/history.html", wait_until="domcontentloaded")
    wait_for_ui(page)
    recorder.capture(page, "user", "history", "User application history page")

    page.goto(f"{frontend_url}/profile.html", wait_until="domcontentloaded")
    wait_for_ui(page)
    recorder.capture(page, "user", "profile", "User profile page")

    upload_demo_document(page, frontend_url, app_id, recorder, output_dir)
    return app_id


def capture_admin_workflow(browser_context: BrowserContext, frontend_url: str, recorder: ScreenshotRecorder, app_id: int) -> None:
    page = browser_context.new_page()
    login(page, frontend_url, USERS["admin"]["identity"], USERS["admin"]["password"])
    page.wait_for_timeout(2000)
    page.goto(f"{frontend_url}/admin-dashboard.html", wait_until="domcontentloaded")
    wait_for_ui(page)
    recorder.capture(page, "admin", "dashboard", "Admin dashboard overview")

    page.goto(f"{frontend_url}/admin-applications.html", wait_until="domcontentloaded")
    wait_for_ui(page)
    recorder.capture(page, "admin", "applications", "Admin applications queue")

    page.goto(f"{frontend_url}/admin-application-detail.html?id={app_id}", wait_until="domcontentloaded")
    wait_for_ui(page)
    recorder.capture(page, "admin", "application-detail-before-decision", "Admin detail page before decision")

    page.locator("#adminRemarks").fill("Approved by automated screenshot workflow")
    page.locator("#approvedAmountInput").fill("400000")
    page.locator("#approvedRateInput").fill("12.5")
    page.locator("#approvedTenureInput").fill("24")
    page.locator("#processingFeeInput").fill("4000")
    page.locator("#approveBtn").click()
    page.wait_for_timeout(2000)
    recorder.capture(page, "admin", "application-detail-after-decision", "Admin detail page after approval")

    for screen, route, note in [
        ("users", "admin-users.html", "Admin users management page"),
        ("reports", "admin-reports.html", "Admin reports page"),
        ("settings", "admin-settings.html", "Admin settings page"),
        ("documents", "admin-documents.html", "Admin documents review page"),
    ]:
        page.goto(f"{frontend_url}/{route}", wait_until="domcontentloaded")
        wait_for_ui(page)
        recorder.capture(page, "admin", screen, note)


def capture_loan_officer_workflow(browser_context: BrowserContext, frontend_url: str, recorder: ScreenshotRecorder) -> None:
    page = browser_context.new_page()
    login(page, frontend_url, USERS["loan_officer"]["identity"], USERS["loan_officer"]["password"])
    page.wait_for_timeout(2000)
    wait_for_ui(page)
    recorder.capture(page, "loan-officer", "login-landing", "Loan officer landing page after login")

    for screen, route, note in [
        ("dashboard", "user-dashboard.html", "Loan officer visible dashboard in current build"),
        ("history", "history.html", "Loan officer history page"),
        ("profile", "profile.html", "Loan officer profile page"),
    ]:
        page.goto(f"{frontend_url}/{route}", wait_until="domcontentloaded")
        wait_for_ui(page)
        recorder.capture(page, "loan-officer", screen, note)


def capture_public_pages(browser_context: BrowserContext, frontend_url: str, recorder: ScreenshotRecorder) -> None:
    page = browser_context.new_page()
    for name, route, note in [
        ("landing", "index.html", "Public landing page"),
        ("login", "login.html", "Public login page"),
        ("register", "register.html", "Public registration page"),
    ]:
        page.goto(f"{frontend_url}/{route}", wait_until="domcontentloaded")
        wait_for_ui(page)
        recorder.capture(page, "public", name, note)


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture UI screenshots for the loan workflow")
    parser.add_argument("--frontend-url", default=FRONTEND_DEFAULT)
    parser.add_argument("--backend-url", default=BACKEND_DEFAULT)
    parser.add_argument("--output-dir", default="artifacts/screenshots")
    parser.add_argument("--headed", action="store_true", help="Run browser with UI visible")
    args = parser.parse_args()

    frontend_url = args.frontend_url.rstrip("/")
    backend_url = args.backend_url.rstrip("/")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    ensure_http_ok(f"{backend_url}/health", "Backend health")
    ensure_http_ok(f"{frontend_url}/index.html", "Frontend landing")

    recorder = ScreenshotRecorder(output_dir)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        public_context = browser.new_context(viewport={"width": 1440, "height": 1080})
        capture_public_pages(public_context, frontend_url, recorder)
        public_context.close()

        user_context = browser.new_context(viewport={"width": 1440, "height": 1080})
        app_id = capture_user_workflow(user_context, frontend_url, recorder, output_dir)
        user_context.close()

        admin_context = browser.new_context(viewport={"width": 1440, "height": 1080})
        capture_admin_workflow(admin_context, frontend_url, recorder, app_id)
        admin_context.close()

        loan_officer_context = browser.new_context(viewport={"width": 1440, "height": 1080})
        capture_loan_officer_workflow(loan_officer_context, frontend_url, recorder)
        loan_officer_context.close()

        browser.close()

    recorder.write_manifest()
    print(f"Screenshots saved to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
