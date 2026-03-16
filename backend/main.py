from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth import hash_password
from config import settings
from database import SessionLocal, init_db
from models import AdminSetting, User
from routers import admin, applications, auth, documents, notifications, reports


DEFAULT_SETTINGS = {
    "personal_loan_rate": "10.5-24",
    "home_loan_rate": "8.5-12",
    "processing_fee_percent": "1.0",
    "approval_threshold": "35",
    "max_loan_amount": "10000000",
}


def seed_defaults() -> None:
    db = SessionLocal()
    try:
        defaults = [
            ("admin@loanapp.com", "System Admin", "9876500001", "ADMINA1234A", "Admin@123", "admin"),
            ("officer@loanapp.com", "Loan Officer", "9876500002", "OFFIC1234R", "Officer@123", "loan_officer"),
            ("rahul.sharma@gmail.com", "Rahul Sharma", "9876543210", "ABCPS1234R", "User@123", "user"),
        ]
        for email, full_name, mobile, pan, password, role in defaults:
            existing = db.query(User).filter(User.email == email).first()
            if not existing:
                db.add(
                    User(
                        full_name=full_name,
                        email=email,
                        mobile_number=mobile,
                        pan_number=pan,
                        hashed_password=hash_password(password),
                        role=role,
                    )
                )
        for key, value in DEFAULT_SETTINGS.items():
            if not db.query(AdminSetting).filter(AdminSetting.key == key).first():
                db.add(AdminSetting(key=key, value=value))
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    Path(__file__).resolve().parent.joinpath("uploads").mkdir(parents=True, exist_ok=True)
    seed_defaults()
    yield


app = FastAPI(
    title="Intelligent Credit Risk Assessment and Loan Default Prediction System",
    version="2.0.0",
    description="Indian banking standard loan management, AI recommendation, admin review, documents, and repayment workflow.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(applications.router)
app.include_router(applications.ml_router)
app.include_router(documents.router)
app.include_router(admin.router)
app.include_router(notifications.router)
app.include_router(reports.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy", "service": "indian-loan-management-api"}
