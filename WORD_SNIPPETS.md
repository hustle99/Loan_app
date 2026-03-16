# Word Snippets For Deployment And Testing

## 1. Production Readiness Statement
The Intelligent Credit Risk Assessment and Loan Default Prediction System is packaged as a full-stack banking workflow application with authentication, role-based access, AI-assisted underwriting, document handling, notifications, audit logging, and automated smoke testing. It is ready for structured local deployment and staging rollout. For internet-facing production deployment, the recommended final hardening steps are HTTPS termination, managed PostgreSQL, secret rotation, backup policy, reverse proxy configuration, and application monitoring.

## 2. One-Command Startup Snippet
Use the included startup script to bring the whole application online on another Windows machine:

```powershell
cd F:\Loan-App-2
powershell -ExecutionPolicy Bypass -File .\run-app.ps1
```

This script:
- creates the virtual environment if missing
- installs backend dependencies
- prepares `backend/.env`
- uses SQLite by default for first-run demo portability
- trains ML artifacts if dataset is available and model files are missing
- starts the FastAPI backend
- starts the frontend static server
- prints the frontend URL, backend URL, Swagger docs URL, and seeded credentials

## 3. Automated Smoke Test Snippet
Use the included smoke test to verify all three seeded identities and the main loan workflow:

```powershell
cd F:\Loan-App-2
.\.venv\Scripts\python.exe .\smoke_test.py --base-url http://127.0.0.1:8002
```

The smoke test verifies:
- backend health endpoint
- admin login and protected admin access
- loan officer login and admin restriction
- user login and profile access
- user loan application submission
- automatic AI analysis and admin review routing
- admin application visibility
- admin decision workflow
- user document upload after approval

## 4. Automated Screenshot Evidence Snippet
Use the browser automation script to capture screenshots for the public pages, the full user application workflow, the admin review workflow, and the loan officer login flow:

```powershell
cd F:\Loan-App-2
powershell -ExecutionPolicy Bypass -File .\capture-workflow.ps1 -StartApp
```

Generated output:
- `artifacts/screenshots/public/`
- `artifacts/screenshots/user/`
- `artifacts/screenshots/admin/`
- `artifacts/screenshots/loan-officer/`
- `artifacts/screenshots/manifest.md`

The `manifest.md` file lists each screenshot and the reason it was captured so it can be pasted into Word in the correct sequence.

## 5. Seeded Test Credentials Snippet
The application seeds the following accounts automatically at startup:

- Admin: `admin@loanapp.com` / `Admin@123`
- Loan Officer: `officer@loanapp.com` / `Officer@123`
- User: `rahul.sharma@gmail.com` / `User@123`

## 6. Ready-To-Paste Operational Checklist
- Start the application with `run-app.ps1`
- Open the frontend URL in a browser
- Log in as user and submit a fresh loan application
- Log in as admin and verify the application appears in admin review
- Approve the application and upload required documents as the user
- Run `smoke_test.py` and attach the terminal results to the project evidence pack
- Run `capture-workflow.ps1` and paste the generated screenshots into Word using `artifacts/screenshots/manifest.md`
- Archive `.run` logs for troubleshooting and operational review

## 7. Deployment Note Snippet
For another machine, copy the entire `Loan-App-2` folder, install Python 3.10, and run `run-app.ps1`. This provides the fastest repeatable setup for demo, QA, and staging environments. If PostgreSQL is required, update `backend/.env` with the PostgreSQL `DATABASE_URL` and rerun the startup sequence.
