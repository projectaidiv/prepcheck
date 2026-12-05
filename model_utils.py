"""تحميل الموديل والتنبؤ."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from standards import FEATURES

BASE_DIR = Path(__file__).parent
MODEL_PATH = BASE_DIR / "model" / "crown_model.joblib"
META_PATH = BASE_DIR / "model" / "model_meta.json"


def model_files_exist() -> bool:
    return MODEL_PATH.exists() and META_PATH.exists()


@st.cache_resource(show_spinner=False)
def load_model_and_meta():
    """يتحمل مرة واحدة بس ويفضل في الذاكرة."""
    import joblib

    model = joblib.load(MODEL_PATH)
    with open(META_PATH, encoding="utf-8") as f:
        meta = json.load(f)
    return model, meta


def sklearn_mismatch(meta):
    """لو إصدار scikit-learn وقت التدريب غير الحالي يرجّع (تدريب، حالي)."""
    import sklearn

    trained = meta.get("sklearn_version")
    if trained and trained != sklearn.__version__:
        return trained, sklearn.__version__
    return None


def predict(case: dict):
    """case: قاموس المدخلات -> (الفئة الأعلى، ثقتها، قاموس كل الاحتمالات)."""
    model, _ = load_model_and_meta()
    X = pd.DataFrame([[case[f] for f in FEATURES]], columns=FEATURES)
    proba = model.predict_proba(X)[0]
    probs = {str(c): float(p) for c, p in zip(model.classes_, proba)}
    top = max(probs, key=probs.get)
    return top, probs[top], probs


def quality_score(probs: dict, critical: bool) -> int:
    """درجة الجودة 0–100 = توقّع الجودة: مقبول 100، يحتاج تعديل 50، مرفوض 0. الأخطاء القاتلة تحدّها بـ 30."""
    s = 100 * (probs.get("acceptable", 0) + 0.5 * probs.get("needs_correction", 0))
    return int(round(min(s, 30) if critical else s))
