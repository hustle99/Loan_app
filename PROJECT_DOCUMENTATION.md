# Intelligent Credit Risk Assessment and Loan Default Prediction System

Version 1.0  
Date: 2026-03-15  
Description: A production-ready full-stack loan risk assessment application built with FastAPI, PostgreSQL, XGBoost, SHAP, and pure HTML/CSS/JavaScript.

## Section 1: Project Overview
The application helps lending teams evaluate applicant default risk, calculate credit scores, assign decisions, and provide actionable improvement guidance. It supports applicants, analysts, and administrators.

## Section 2: Architecture
```text
Browser -> Frontend -> FastAPI Backend -> ML Engine + PostgreSQL
```

## Section 3: Each File Explained
- Root docs explain setup, architecture, and operations.
- Backend files cover settings, DB, models, schemas, auth, routers, and ML.
- Frontend CSS files handle design, nav, forms, tables, and responsiveness.
- Frontend JS files handle auth, API calls, dashboards, forms, history, profile, admin, and reports.
- Frontend HTML files map to public, user, admin, and error pages.
- Notebook files support EDA, cleaning, and training workflows.

## Section 4: Database Schema
- `users`: identity, auth hash, role, status, timestamps.
- `applications`: raw inputs, engineered features, predictions, SHAP, status.
- `audit_logs`: actor, action, details, IP, time.
- `notifications`: user messages and read status.

## Section 5: ML Model
- Dataset: Home Credit Default Risk.
- Pipeline: clean, impute, engineer features, encode, scale, SMOTE, train, evaluate, save.
- Models: Logistic Regression, Random Forest, XGBoost.
- Output: probability, score, tier, interest, tips, SHAP.

## Section 6: API Docs
- Auth: register, login, me, update, change password, delete account.
- Predictions: predict, history, single detail, what-if, improvement tips.
- Applications: list, fetch, delete, export.
- Admin: stats, users, applications, overrides, retrain, logs, settings.
- Reports: summary, monthly, risk distribution, PDF, Excel.
- Notifications: list, mark read, delete.

## Section 7: Security
- JWT bearer authentication.
- bcrypt password hashing.
- Role-based access.
- Backend and frontend validation.
- CORS protection.

## Section 8: How to Run
1. Install Python, PostgreSQL, and dependencies.
2. Create the database.
3. Configure `.env`.
4. Place the dataset in `data/`.
5. Train the model.
6. Start backend.
7. Open frontend.

Operational automation:
- `run-app.ps1` starts backend and frontend for a fresh machine.
- `smoke_test.py` validates the seeded Admin, Loan Officer, and User accounts plus the core loan workflow.
- `WORD_SNIPPETS.md` contains Word-document-ready deployment and testing snippets.

## Section 9: Testing Guide
- Admin: `admin@loanapp.com` / `Admin@123`
- Loan Officer: `officer@loanapp.com` / `Officer@123`
- User: `rahul.sharma@gmail.com` / `User@123`
- Use Swagger at `/docs` plus browser flows for end-to-end testing.
- Run `python .\smoke_test.py --base-url http://127.0.0.1:8002` for automated verification.

## Section 10: Future Features
- Mobile app
- SMS notifications
- Credit bureau integration
- Alternative data
- Fraud checks
- Workflow orchestration
- OCR document intake
- Blockchain audit anchoring
