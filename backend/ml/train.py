import json
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from xgboost import XGBClassifier

from ml import ARTIFACT_DIR


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "application_train.csv"
TARGET_COLUMN = "TARGET"
NUMERIC_COLUMNS = ["AMT_INCOME_TOTAL", "AMT_CREDIT", "AMT_ANNUITY", "DAYS_EMPLOYED", "DAYS_BIRTH"]
CATEGORICAL_COLUMNS = ["CODE_GENDER", "NAME_EDUCATION_TYPE", "NAME_CONTRACT_TYPE"]


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    working = df.copy()
    working["AGE_YEARS"] = (-working["DAYS_BIRTH"]) / 365
    working["LOAN_TO_INCOME"] = working["AMT_CREDIT"] / working["AMT_INCOME_TOTAL"].replace(0, 1)
    working["EMPLOYMENT_RATIO"] = working["DAYS_EMPLOYED"].clip(lower=0) / working["DAYS_BIRTH"].abs().replace(0, 1)
    working["CREDIT_TO_ANNUITY"] = working["AMT_CREDIT"] / working["AMT_ANNUITY"].replace(0, 1)
    return working


def build_dataset() -> tuple[pd.DataFrame, pd.Series, dict]:
    df = pd.read_csv(DATA_PATH)
    df = engineer_features(df)
    required_columns = NUMERIC_COLUMNS + CATEGORICAL_COLUMNS + ["AGE_YEARS", "LOAN_TO_INCOME", "EMPLOYMENT_RATIO", "CREDIT_TO_ANNUITY", TARGET_COLUMN]
    df = df[required_columns].copy()

    label_encoders: dict[str, LabelEncoder] = {}
    for column in CATEGORICAL_COLUMNS:
        df[column] = df[column].fillna(df[column].mode().iloc[0]).astype(str)
        encoder = LabelEncoder()
        df[column] = encoder.fit_transform(df[column])
        label_encoders[column] = encoder

    for column in [col for col in df.columns if col != TARGET_COLUMN]:
        if df[column].dtype.kind in "biufc":
            df[column] = df[column].fillna(df[column].median())

    X = df.drop(columns=[TARGET_COLUMN])
    y = df[TARGET_COLUMN]
    encoder_payload = {name: encoder.classes_.tolist() for name, encoder in label_encoders.items()}
    return X, y, encoder_payload


def train_models() -> dict:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

    X, y, encoder_payload = build_dataset()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    sampler = SMOTE(random_state=42)
    X_resampled, y_resampled = sampler.fit_resample(X_train_scaled, y_train)

    models = {
        "logistic_regression": LogisticRegression(max_iter=2000),
        "random_forest": RandomForestClassifier(n_estimators=250, max_depth=10, random_state=42, n_jobs=-1),
        "xgboost": XGBClassifier(
            n_estimators=350,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="logloss",
            random_state=42,
        ),
    }

    results = {}
    best_name = ""
    best_auc = -1.0
    best_model = None

    for name, model in models.items():
        model.fit(X_resampled, y_resampled)
        probabilities = model.predict_proba(X_test_scaled)[:, 1]
        predictions = (probabilities >= 0.5).astype(int)
        auc = roc_auc_score(y_test, probabilities)
        results[name] = {
            "auc": round(float(auc), 4),
            "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
            "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
        }
        if auc > best_auc:
            best_auc = auc
            best_name = name
            best_model = model

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, ARTIFACT_DIR / "best_model.pkl")
    joblib.dump(scaler, ARTIFACT_DIR / "scaler.pkl")
    joblib.dump(list(X.columns), ARTIFACT_DIR / "feature_columns.pkl")
    with open(ARTIFACT_DIR / "label_encoders.json", "w", encoding="utf-8") as handle:
        json.dump(encoder_payload, handle, indent=2)
    with open(ARTIFACT_DIR / "metrics.json", "w", encoding="utf-8") as handle:
        json.dump(
            {
                "best_model": best_name,
                "last_trained_at": datetime.utcnow().isoformat(),
                "results": results,
            },
            handle,
            indent=2,
        )
    return {"best_model": best_name, "results": results}


if __name__ == "__main__":
    summary = train_models()
    print(json.dumps(summary, indent=2))
