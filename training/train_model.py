"""
train_model.py — توليد الداتا + تدريب الموديل + التقييم + حفظ الملفات

التشغيل (من فولدر المشروع):
    pip install scikit-learn==1.6.1 pandas numpy matplotlib joblib
    python training/train_model.py

بيطلّع:
    model/crown_model.joblib      الموديل
    model/model_meta.json         وصف الموديل (بيقراه الموقع)
    reports/results.json          كل أرقام التقييم (بيتولد منها التقرير والدليل)
    reports/*.png                 confusion matrix + feature importance + توزيع الحالات
    reports/synthetic_dataset.csv الداتا المولَّدة

⚠️ الداتا هنا مولَّدة (Simulated) من المعايير في standards.py، لأن مفيش داتا حقيقية
متاحة لتقييم تحضيرات التيجان. ده متوضح بصراحة في الموقع والتقرير والدليل.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import standards as S  # noqa: E402

import joblib  # noqa: E402
import sklearn  # noqa: E402
from sklearn.compose import ColumnTransformer  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix  # noqa: E402
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder  # noqa: E402

assert sklearn.__version__ == "1.6.1", f"لازم scikit-learn==1.6.1 (الموجود {sklearn.__version__})"

SEED = 42
N_RAW = 6000
MODEL_DIR, REPORT_DIR = ROOT / "model", ROOT / "reports"
MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)
rng = np.random.default_rng(SEED)

# ------------------------------------------------------------------ 1) توليد الداتا
# سيناريوهات جودة التحضير: احتمال إن كل بند يطلع (ممتاز، تنبيه، خطأ)
SCENARIOS = {"good": (0.90, 0.10, 0.00), "moderate": (0.72, 0.21, 0.07), "poor": (0.40, 0.28, 0.32)}
SCEN_P = [0.38, 0.37, 0.25]
UNDERCUT_P = {"good": 0.0, "moderate": 0.03, "poor": 0.15}


def _clip_iv(iv, h0, h1):
    out = []
    for a, b in iv:
        a, b = max(a, h0), min(b, h1)
        if b - a > 1e-9:
            out.append((a, b))
    return out


def sample_numeric(param, zone, lo, hi, tl, th, hard):
    """بياخد قيمة عشوائية من منطقة (ممتاز/تنبيه/خطأ) وبيقرّبها لخطوة الخانة."""
    h0, h1 = hard
    ideal_hi = min(hi, lo + 3.0) if param == "height" else hi      # الارتفاع: مش منطقي نبالغ لفوق
    zones = {
        "ideal": _clip_iv([(lo, ideal_hi)], h0, h1),
        "warn": _clip_iv([(lo - tl, lo), (hi, hi + th)], h0, h1),
        "fail": _clip_iv([(h0, lo - tl), (hi + th, h1)], h0, h1),
    }
    order = {"ideal": ["ideal"], "warn": ["warn", "ideal"], "fail": ["fail", "warn", "ideal"]}[zone]
    ivs = next((zones[z] for z in order if zones[z]), zones["ideal"])
    w = np.array([b - a for a, b in ivs])
    a, b = ivs[rng.choice(len(ivs), p=w / w.sum())]
    step = S.PARAM_INFO[param]["step"] if param in S.PARAM_INFO else 0.1
    v = round(rng.uniform(a, b) / step) * step
    return float(np.clip(round(v, 2), h0, h1))


def pick_zone(probs):
    return ["ideal", "warn", "fail"][rng.choice(3, p=probs)]


def sample_case():
    scen = rng.choice(list(SCENARIOS), p=SCEN_P)
    pz = SCENARIOS[scen]
    tooth, mat = rng.choice(S.TEETH), rng.choice(S.MATERIALS)

    # الأنواع (categorical) حسب المنطقة
    def pick_cat(table, zone):
        lv = {"ideal": 0, "warn": 1, "fail": 2}
        for z in {"ideal": ["ideal"], "warn": ["warn", "ideal"], "fail": ["fail", "warn", "ideal"]}[zone]:
            opts = [k for k, v in table.items() if v == lv[z]]
            if opts:
                return str(rng.choice(opts))

    fl = pick_cat(S.FINISH_SUITABILITY[mat], pick_zone(pz))
    mp = pick_cat(S.MARGIN_POS_PENALTY[tooth], pick_zone(pz))
    case = {"tooth": str(tooth), "material": str(mat), "finish_line": fl, "margin_pos": mp,
            "undercut": "yes" if rng.random() < UNDERCUT_P[scen] else "no"}
    for p in ["occlusal", "axial", "toc", "height", "margin_width"]:
        lo, hi, tl, th = S.band(p, case["tooth"], case["material"], case["finish_line"])
        hard = S.FL_WIDTH_BOUNDS[fl] if p == "margin_width" else S.PARAM_INFO[p]["hard"]
        v = sample_numeric(p, pick_zone(pz), lo, hi, tl, th, hard)
        case[p] = int(round(v)) if p == "toc" else v
    # النعومة (1 إلى 5)
    z = pick_zone(pz)
    case["smoothness"] = int(rng.choice({"ideal": [4, 5], "warn": [3], "fail": [1, 2]}[z]))
    return case


# لجنة تحكيم افتراضية: 3 فاحصين بدرجات تشدد مختلفة + ضوضاء بشرية → الأغلبية تحكم
EXAMINER_BIAS = [-0.12, 0.0, 0.12]
EVAL_NOISE_SD = 0.28
FLIP_P = 0.02


def panel_label(ev):
    votes = []
    for b in EXAMINER_BIAS:
        if ev["critical"] or ev["fails"] >= 2:
            c = 2
        else:
            s = max(0.0, ev["severity"] * (1 + b) + rng.normal(0, EVAL_NOISE_SD))
            c = 2 if s >= S.T2 else (1 if s >= S.T1 else 0)
        if rng.random() < FLIP_P:
            c = int(np.clip(c + rng.choice([-1, 1]), 0, 2))
        votes.append(c)
    return S.GRADES[int(np.median(votes))]


rows = []
for _ in range(N_RAW):
    case = sample_case()
    ev = S.evaluate(case)
    case["label"] = panel_label(ev)
    case["rule_label"] = ev["grade"]
    rows.append(case)
raw = pd.DataFrame(rows)

n_raw = len(raw)
data = raw.drop_duplicates(subset=S.FEATURES + ["label"]).reset_index(drop=True)   # قبل التقسيم (منع التسريب)
n_dedup = len(data)

# فحص الحدود والوحدات
for p, info in S.PARAM_INFO.items():
    lo, hi = info["hard"]
    assert data[p].between(lo, hi).all(), f"{p} خارج الحدود"
    med = data[p].median()
    assert lo <= med <= hi, f"وسيط {p} غريب"
print(f"الداتا: {n_raw} -> بعد حذف المكرر {n_dedup}")
print(data["label"].value_counts())

# ------------------------------------------------------------------ 2) التدريب
X, y = data[S.FEATURES], data["label"]
rule_y = data["rule_label"]
X_tr, X_te, y_tr, y_te, r_tr, r_te = train_test_split(
    X, y, rule_y, test_size=0.2, stratify=y, random_state=SEED)

pre = ColumnTransformer(
    [("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), S.CATEGORICAL)],
    remainder="passthrough", verbose_feature_names_out=False)
model = Pipeline([
    ("prep", pre),
    ("rf", RandomForestClassifier(n_estimators=200, min_samples_leaf=2, class_weight="balanced_subsample",
                                  random_state=SEED, n_jobs=-1)),
])

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
cv_scores = cross_val_score(model, X_tr, y_tr, cv=cv)
print(f"Cross-validation (5-fold): {cv_scores.mean() * 100:.2f}% ± {cv_scores.std() * 100:.2f}")
model.fit(X_tr, y_tr)

# ------------------------------------------------------------------ 3) التقييم
pred = model.predict(X_te)
test_acc = accuracy_score(y_te, pred)
report = classification_report(y_te, pred, output_dict=True, labels=S.GRADES, zero_division=0)
cm = confusion_matrix(y_te, pred, labels=S.GRADES)
rules_agreement = float((pred == r_te.values).mean())        # الموديل مقابل حكم القواعد الصريح (بدون ضوضاء)
panel_vs_rules = float((y_te.values == r_te.values).mean())  # اللجنة نفسها مقابل القواعد
print(f"Test accuracy: {test_acc * 100:.2f}% على {len(y_te)} عينة")
print(classification_report(y_te, pred, labels=S.GRADES, zero_division=0))

# أهمية القياسات (بتتجمع على مستوى القياس الأصلي)
names = model.named_steps["prep"].get_feature_names_out()
imps = model.named_steps["rf"].feature_importances_
agg = {f: 0.0 for f in S.FEATURES}
for n, v in zip(names, imps):
    key = n if n in S.NUMERIC else next(f for f in S.CATEGORICAL if n.startswith(f + "_"))
    agg[key] += float(v)
agg = dict(sorted(agg.items(), key=lambda kv: -kv[1]))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

fig, ax = plt.subplots(figsize=(5.2, 4.6))
ax.imshow(cm, cmap="Blues")
ax.set_xticks(range(3), ["Acceptable", "Needs\ncorrection", "Reject"])
ax.set_yticks(range(3), ["Acceptable", "Needs\ncorrection", "Reject"])
ax.set_xlabel("Predicted"); ax.set_ylabel("True (examiner panel)")
for i in range(3):
    for j in range(3):
        ax.text(j, i, int(cm[i, j]), ha="center", va="center",
                color="white" if cm[i, j] > cm.max() / 2 else "#14264F", fontsize=13)
plt.tight_layout(); plt.savefig(REPORT_DIR / "confusion_matrix.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(6, 4))
ks = list(agg)[::-1]
ax.barh(ks, [agg[k] for k in ks], color="#2447C8")
ax.set_title("Feature importance"); plt.tight_layout()
plt.savefig(REPORT_DIR / "feature_importance.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(5, 3.2))
cnt = data["label"].value_counts().reindex(S.GRADES)
ax.bar(["Acceptable", "Needs correction", "Reject"], cnt.values, color=["#137C5A", "#B86E00", "#C0264B"])
ax.set_title("Samples per grade"); plt.tight_layout()
plt.savefig(REPORT_DIR / "class_balance.png", dpi=150); plt.close()

# ------------------------------------------------------------------ 4) أمثلة جاهزة للموقع (متسقة 100%)
proba_all = model.predict_proba(data[S.FEATURES])
cls_idx = {c: i for i, c in enumerate(model.classes_)}
examples = {}
for g in S.GRADES:
    m = (data["rule_label"] == g) & (data["label"] == g) & (data["tooth"] == "molar") & (data["material"] == "emax")
    if g == "acceptable":
        m &= data["smoothness"] >= 4
    if g in ("needs_correction", "reject"):
        m &= (data["undercut"] == "no")      # مثال "مرفوض" بسبب تراكم الأخطاء، مش بسبب undercut بس
    cand = data[m].copy()
    cand["p"] = proba_all[cand.index, cls_idx[g]]
    row = cand.sort_values("p", ascending=False).iloc[0]
    examples[g] = {k: (row[k].item() if hasattr(row[k], "item") else row[k]) for k in S.FEATURES}
    got = model.predict(pd.DataFrame([examples[g]], columns=S.FEATURES))[0]
    print(f"مثال {g:18s} -> الموديل قال: {got}", "" if got == g else "  ⚠️")

# ------------------------------------------------------------------ 5) الحفظ
meta = {
    "features": S.FEATURES, "numeric": S.NUMERIC, "categorical": S.CATEGORICAL,
    "classes": [str(c) for c in model.classes_],
    "ranges": {p: [float(data[p].min()), float(data[p].max())] for p in S.NUMERIC},
    "examples": examples,
    "sklearn_version": sklearn.__version__,
    "test_accuracy": float(test_acc), "cv_mean": float(cv_scores.mean()), "cv_std": float(cv_scores.std()),
    "n_samples": int(len(data)), "data_source": "simulated",
}
joblib.dump(model, MODEL_DIR / "crown_model.joblib", compress=3)
(MODEL_DIR / "model_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

results = {
    "test_accuracy": float(test_acc), "cv_mean": float(cv_scores.mean()), "cv_std": float(cv_scores.std()),
    "n_raw": int(n_raw), "n_samples": int(n_dedup), "n_test": int(len(y_te)), "n_train": int(len(y_tr)),
    "duplicates_removed": int(n_raw - n_dedup),
    "class_counts": {g: int((data["label"] == g).sum()) for g in S.GRADES},
    "confusion_matrix": cm.tolist(),
    "classification_report": {g: {k: float(v) for k, v in report[g].items()} for g in S.GRADES},
    "feature_importance": agg,
    "rules_agreement": rules_agreement, "panel_vs_rules": panel_vs_rules,
    "sklearn_version": sklearn.__version__,
    "model_size_kb": round((MODEL_DIR / "crown_model.joblib").stat().st_size / 1024, 1),
    "settings": {"n_estimators": 200, "min_samples_leaf": 2, "T1": S.T1, "T2": S.T2,
                 "examiner_bias": EXAMINER_BIAS, "eval_noise_sd": EVAL_NOISE_SD, "flip_p": FLIP_P},
}
(REPORT_DIR / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
data.drop(columns=["rule_label"]).to_csv(REPORT_DIR / "synthetic_dataset.csv", index=False)
print(f"✅ خلص | دقة الاختبار {test_acc * 100:.2f}% | اتفاق الموديل مع القواعد {rules_agreement * 100:.2f}% "
      f"| حجم الموديل {results['model_size_kb']} KB")
