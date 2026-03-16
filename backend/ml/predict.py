from __future__ import annotations

import json

import joblib
import pandas as pd

from ml import ARTIFACT_DIR
from ml.features import (
    build_ml_feature_map,
    cibil_style_score,
    heuristic_probability,
    improvement_suggestions,
    infer_interest_rate,
    map_recommended_decision,
    max_eligible_amount,
    positive_and_negative_factors,
    risk_category,
    shap_style_factors,
    suggested_tenure,
)


MODEL_PATH = ARTIFACT_DIR / "best_model.pkl"
SCALER_PATH = ARTIFACT_DIR / "scaler.pkl"
FEATURE_COLUMNS_PATH = ARTIFACT_DIR / "feature_columns.pkl"
ENCODERS_PATH = ARTIFACT_DIR / "label_encoders.json"


class PredictionEngine:
    def __init__(self) -> None:
        self.model = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None
        self.scaler = joblib.load(SCALER_PATH) if SCALER_PATH.exists() else None
        self.feature_columns = joblib.load(FEATURE_COLUMNS_PATH) if FEATURE_COLUMNS_PATH.exists() else None
        self.label_encoders = json.loads(ENCODERS_PATH.read_text(encoding="utf-8")) if ENCODERS_PATH.exists() else {}

    def _to_frame(self, feature_map: dict) -> pd.DataFrame:
        frame = pd.DataFrame([feature_map])
        for column, classes in self.label_encoders.items():
            if column in frame.columns:
                value = frame.at[0, column]
                frame.at[0, column] = classes.index(value) if value in classes else 0
        if self.feature_columns:
            frame = frame.reindex(columns=self.feature_columns, fill_value=0)
        return frame

    def analyze(self, application_payload: dict) -> dict:
        feature_map = build_ml_feature_map(application_payload)
        probability_percent = heuristic_probability(feature_map)

        if self.model is not None and self.scaler is not None and self.feature_columns is not None:
            try:
                frame = self._to_frame(feature_map)
                scaled = self.scaler.transform(frame)
                probability_percent = round(float(self.model.predict_proba(scaled)[0][1]) * 100, 2)
            except Exception:
                probability_percent = heuristic_probability(feature_map)

        score = cibil_style_score(probability_percent, application_payload["financial_info"].get("cibil_score"))
        suggested_rate = infer_interest_rate(application_payload["loan_details"]["loan_type"], probability_percent, score)
        eligible_amount = max_eligible_amount(feature_map, probability_percent)
        rec_tenure = suggested_tenure(feature_map, probability_percent)
        shap_values = shap_style_factors(feature_map)
        positive, negative = positive_and_negative_factors(shap_values)

        return {
            "default_probability": probability_percent,
            "risk_category": risk_category(probability_percent),
            "cibil_style_score": score,
            "suggested_interest_rate": f"{suggested_rate:.2f}%",
            "max_eligible_amount": eligible_amount,
            "recommended_tenure": rec_tenure,
            "recommended_decision": map_recommended_decision(probability_percent),
            "shap_values": shap_values,
            "risk_factors": negative,
            "positive_factors": positive,
            "improvement_suggestions": improvement_suggestions(feature_map, probability_percent),
            "feature_map": feature_map,
        }


engine = PredictionEngine()
