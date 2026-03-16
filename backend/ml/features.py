from math import pow


INDIAN_RATE_RANGES = {
    "Personal Loan": (10.5, 24.0),
    "Home Loan": (8.5, 12.0),
    "Car Loan": (7.5, 15.0),
    "Education Loan": (8.0, 15.0),
    "Business Loan": (12.0, 24.0),
    "Gold Loan": (7.0, 17.0),
    "Agricultural Loan": (4.0, 9.0),
    "Loan Against Property": (9.0, 16.0),
    "Two Wheeler Loan": (9.5, 21.0),
    "Consumer Durable Loan": (11.0, 24.0),
}


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
    monthly_rate = annual_rate / (12 * 100)
    if monthly_rate == 0:
        return round(principal / max(tenure_months, 1), 2)
    factor = pow(1 + monthly_rate, tenure_months)
    return round(principal * monthly_rate * factor / (factor - 1), 2)


def processing_fee(amount: float) -> float:
    return round(min(max(amount * 0.01, 1000), 25000), 2)


def indian_credit_band(score: int) -> str:
    if score >= 800:
        return "Excellent"
    if score >= 750:
        return "Very Good"
    if score >= 700:
        return "Good"
    if score >= 650:
        return "Average"
    if score >= 550:
        return "Fair"
    return "Poor"


def risk_category(probability_percent: float) -> str:
    if probability_percent <= 20:
        return "Low Risk"
    if probability_percent <= 40:
        return "Medium Risk"
    if probability_percent <= 60:
        return "High Risk"
    if probability_percent <= 80:
        return "Very High Risk"
    return "Extreme Risk"


def map_recommended_decision(probability_percent: float) -> str:
    if probability_percent <= 35:
        return "Recommend Approval"
    if probability_percent <= 55:
        return "Recommend Manual Review"
    return "Recommend Rejection"


def infer_interest_rate(loan_type: str, probability_percent: float, cibil_score: int | None) -> float:
    low, high = INDIAN_RATE_RANGES.get(loan_type, (10.5, 24.0))
    score_factor = 0 if cibil_score is None else max(0, min(1, (900 - cibil_score) / 600))
    risk_factor = max(0, min(1, probability_percent / 100))
    return round(low + ((score_factor * 0.4) + (risk_factor * 0.6)) * (high - low), 2)


def build_ml_feature_map(application: dict) -> dict:
    monthly_income = float(application["employment_info"]["monthly_income"]) + float(application["employment_info"].get("other_monthly_income", 0))
    existing_emi = float(application["employment_info"].get("existing_emi_obligations", 0)) + float(application["financial_info"].get("monthly_emi_existing_loans", 0))
    amount = float(application["loan_details"]["loan_amount_required"])
    tenure = int(application["loan_details"]["loan_tenure_months"])
    cibil = application["financial_info"].get("cibil_score") or 680
    collateral_value = float(application["loan_details"].get("collateral_value", 0))
    estimated_rate = infer_interest_rate(application["loan_details"]["loan_type"], 35, cibil)
    proposed_emi = calculate_emi(amount, estimated_rate, tenure)
    annual_income = float(application["employment_info"]["annual_income"])
    debt_to_income_ratio = existing_emi / monthly_income if monthly_income else 1
    emi_to_income_ratio = proposed_emi / monthly_income if monthly_income else 1
    loan_to_income_ratio = amount / annual_income if annual_income else 1
    credit_utilization = 0
    limit_amount = float(application["financial_info"].get("credit_card_limit", 0))
    outstanding = float(application["financial_info"].get("credit_card_outstanding", 0))
    if limit_amount:
        credit_utilization = outstanding / limit_amount

    return {
        "age": int(application["personal_info"]["age"]),
        "gender": application["personal_info"]["gender"],
        "marital_status": application["personal_info"]["marital_status"],
        "dependents": int(application["personal_info"]["number_of_dependents"]),
        "employment_type": application["employment_info"]["employment_type"],
        "monthly_income": monthly_income,
        "annual_income": annual_income,
        "existing_emi": existing_emi,
        "loan_amount": amount,
        "loan_tenure": tenure,
        "loan_to_income_ratio": round(loan_to_income_ratio, 4),
        "emi_to_income_ratio": round(emi_to_income_ratio, 4),
        "debt_to_income_ratio": round(debt_to_income_ratio, 4),
        "cibil_score": int(cibil),
        "years_of_employment": float(application["employment_info"]["total_work_experience_years"]),
        "residence_type": application["contact_info"]["residence_type"],
        "existing_loans_count": len(application["financial_info"].get("existing_loans", [])),
        "credit_card_utilization": round(credit_utilization, 4),
        "past_default_history": int(bool(application["financial_info"].get("past_loan_defaults"))),
        "cheque_bounce_history": int(bool(application["financial_info"].get("cheque_bounce_history"))),
        "collateral_available": int(application["loan_details"]["collateral_security"] != "None"),
        "collateral_value": collateral_value,
        "proposed_emi": proposed_emi,
    }


def heuristic_probability(feature_map: dict) -> float:
    probability = 18.0
    probability += max(feature_map["emi_to_income_ratio"] - 0.3, 0) * 80
    probability += max(feature_map["debt_to_income_ratio"] - 0.35, 0) * 60
    probability += max(feature_map["loan_to_income_ratio"] - 2.0, 0) * 8
    probability += 10 if feature_map["past_default_history"] else 0
    probability += 7 if feature_map["cheque_bounce_history"] else 0
    probability -= max(feature_map["cibil_score"] - 650, 0) / 20
    probability -= min(feature_map["collateral_value"] / max(feature_map["loan_amount"], 1), 1) * 8
    probability += 6 if feature_map["employment_type"] in {"Student", "Unemployed"} else 0
    probability += 4 if feature_map["employment_type"] == "Farmer" else 0
    return round(max(2.0, min(95.0, probability)), 2)


def cibil_style_score(probability_percent: float, cibil_hint: int | None) -> int:
    derived = round(900 - (probability_percent * 6))
    if cibil_hint:
        derived = round((derived * 0.65) + (cibil_hint * 0.35))
    return max(300, min(900, derived))


def max_eligible_amount(feature_map: dict, probability_percent: float) -> float:
    base = feature_map["annual_income"] * 4
    risk_discount = max(0.25, 1 - probability_percent / 120)
    return round(min(base * risk_discount, 10000000), 2)


def suggested_tenure(feature_map: dict, probability_percent: float) -> int:
    if probability_percent <= 20:
        return min(max(feature_map["loan_tenure"], 24), 240)
    if probability_percent <= 45:
        return min(max(feature_map["loan_tenure"], 12), 120)
    return min(max(feature_map["loan_tenure"], 6), 60)


def shap_style_factors(feature_map: dict) -> dict[str, float]:
    return {
        "EMI to Income Ratio": round((feature_map["emi_to_income_ratio"] - 0.3) * 1.8, 4),
        "Debt to Income Ratio": round((feature_map["debt_to_income_ratio"] - 0.35) * 1.7, 4),
        "CIBIL Score": round((700 - feature_map["cibil_score"]) / 220, 4),
        "Loan Amount": round((feature_map["loan_amount"] - 500000) / 2500000, 4),
        "Existing Defaults": round(feature_map["past_default_history"] * 0.9, 4),
        "Collateral Support": round(-min(feature_map["collateral_value"] / max(feature_map["loan_amount"], 1), 1) * 0.8, 4),
    }


def positive_and_negative_factors(shap_values: dict[str, float]) -> tuple[list[str], list[str]]:
    positive = [key for key, value in shap_values.items() if value < 0]
    negative = [key for key, value in shap_values.items() if value > 0]
    return positive, negative


def improvement_suggestions(feature_map: dict, probability_percent: float) -> list[str]:
    tips: list[str] = []
    if feature_map["cibil_score"] < 700:
        tips.append("Improve your repayment track record to strengthen your CIBIL profile.")
    if feature_map["existing_emi"] > feature_map["monthly_income"] * 0.35:
        tips.append("Reduce current EMI obligations to improve debt servicing capacity.")
    if feature_map["loan_to_income_ratio"] > 3:
        tips.append("Consider a lower loan amount or higher down payment to improve eligibility.")
    if feature_map["collateral_available"] == 0 and probability_percent > 45:
        tips.append("Providing eligible collateral can improve approval odds and pricing.")
    if feature_map["credit_card_utilization"] > 0.4:
        tips.append("Lower credit card outstanding balances before reapplying.")
    if not tips:
        tips.append("Maintain stable income, timely repayments, and healthy credit utilisation.")
    return tips
