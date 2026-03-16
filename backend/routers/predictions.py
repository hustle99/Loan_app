from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import Application, Notification, User
from schemas import ApplicationOut, GenericMessage, PredictionInput, PredictionOutput, WhatIfRequest
from ml.predict import engine
from ml.shap_explainer import explain_prediction


router = APIRouter(tags=["Predictions"])


@router.post("/predict", response_model=PredictionOutput)
def predict(payload: PredictionInput, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> PredictionOutput:
    result = engine.predict(payload.model_dump())
    shap_values = explain_prediction(payload.model_dump(), result)
    result["shap_values"] = shap_values

    application = Application(
        user_id=current_user.id,
        amt_income_total=payload.amt_income_total,
        amt_credit=payload.amt_credit,
        amt_annuity=payload.amt_annuity,
        age_years=payload.age_years,
        days_employed=payload.days_employed,
        code_gender=payload.code_gender,
        name_education_type=payload.name_education_type,
        name_contract_type=payload.name_contract_type,
        loan_to_income=result["loan_to_income"],
        employment_ratio=result["employment_ratio"],
        credit_to_annuity=result["credit_to_annuity"],
        default_probability=result["default_probability"],
        credit_score=result["credit_score"],
        decision=result["decision"],
        interest_rate=result["interest_rate"],
        risk_tier=result["risk_tier"],
        shap_values=shap_values,
        improvement_tips=result["improvement_tips"],
        loan_purpose=payload.loan_purpose,
    )
    db.add(application)
    db.add(
        Notification(
            user_id=current_user.id,
            title="Application processed",
            message=f"Your application received a {result['decision']} decision with score {result['credit_score']}.",
        )
    )
    db.commit()
    return PredictionOutput(**result)


@router.get("/predict/history", response_model=list[ApplicationOut])
def history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[ApplicationOut]:
    return db.query(Application).filter(Application.user_id == current_user.id).order_by(Application.created_at.desc()).all()


@router.get("/predict/history/{application_id}", response_model=ApplicationOut)
def history_item(application_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> ApplicationOut:
    application = db.query(Application).filter(Application.id == application_id, Application.user_id == current_user.id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    return application


@router.post("/predict/what-if", response_model=PredictionOutput)
def what_if(payload: WhatIfRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> PredictionOutput:
    application = db.query(Application).filter(Application.id == payload.application_id, Application.user_id == current_user.id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    scenario = {
        "full_name": current_user.full_name,
        "age_years": application.age_years,
        "code_gender": application.code_gender,
        "name_education_type": application.name_education_type,
        "amt_income_total": payload.amt_income_total or application.amt_income_total,
        "days_employed": application.days_employed,
        "name_contract_type": application.name_contract_type,
        "amt_credit": payload.amt_credit or application.amt_credit,
        "amt_annuity": payload.amt_annuity or application.amt_annuity,
        "loan_purpose": application.loan_purpose,
    }
    result = engine.predict(scenario)
    result["shap_values"] = explain_prediction(scenario, result)
    return PredictionOutput(**result)


@router.get("/predict/improvement-tips/{application_id}", response_model=GenericMessage)
def tips(application_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> GenericMessage:
    application = db.query(Application).filter(Application.id == application_id, Application.user_id == current_user.id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    return GenericMessage(message="Improvement tips loaded", data={"tips": application.improvement_tips})
