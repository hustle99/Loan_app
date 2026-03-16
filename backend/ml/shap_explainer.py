from ml.features import build_feature_payload


def explain_prediction(payload: dict, prediction: dict) -> dict[str, float]:
    features = build_feature_payload(payload)
    impact = {
        "Loan To Income": round((features["LOAN_TO_INCOME"] - 0.25) * 1.8, 4),
        "Employment Ratio": round((0.12 - features["EMPLOYMENT_RATIO"]) * 1.2, 4),
        "Credit To Annuity": round((features["CREDIT_TO_ANNUITY"] - 15) * 0.02, 4),
        "Age Years": round((30 - features["AGE_YEARS"]) * 0.012, 4),
        "Income": round((300000 - features["AMT_INCOME_TOTAL"]) / 500000, 4),
        "Loan Amount": round((features["AMT_CREDIT"] - 500000) / 1500000, 4),
    }
    return dict(sorted(impact.items(), key=lambda item: abs(item[1]), reverse=True)[:10])
