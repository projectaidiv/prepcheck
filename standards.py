"""
standards.py — المصدر الوحيد للمعايير (Single source of truth)

كل من: نوتبوك/سكربت التدريب + محرك القواعد + الموقع بيقروا من الملف ده،
فمفيش أرقام متكررة في أكتر من مكان (ده كان بيسبب مشاكل في المشاريع اللي فاتت).

لو الدكتور طلب أرقام مختلفة: عدّلها هنا فقط، وبعدين أعد التدريب:
    python training/train_model.py
"""
from __future__ import annotations

# ------------------------------------------------------------------ القيم المسموحة
TEETH = ["anterior", "premolar", "molar"]
MATERIALS = ["zirconia", "emax", "pfm"]
FINISH_LINES = ["chamfer", "rounded_shoulder", "shoulder", "feather"]
MARGIN_POS = ["supragingival", "equigingival", "subgingival"]
UNDERCUT = ["no", "yes"]
GRADES = ["acceptable", "needs_correction", "reject"]

NUMERIC = ["occlusal", "axial", "toc", "height", "margin_width", "smoothness"]
CATEGORICAL = ["tooth", "material", "finish_line", "margin_pos", "undercut"]
FEATURES = NUMERIC + CATEGORICAL          # ترتيب أعمدة الموديل

# ترتيب ظهور البنود في ورقة الفحص
PARAM_ORDER = ["occlusal", "axial", "toc", "height", "margin_width",
               "finish_line", "margin_pos", "undercut", "smoothness"]

# unit = الوحدة | dec = عدد العشري | step = خطوة السلايدر | hard = أوسع مدى (حدود الخانة وحدود التدريب)
PARAM_INFO = {
    "occlusal":     {"unit": "mm", "dec": 1, "step": 0.1, "hard": (0.0, 4.0),  "default": 1.5},
    "axial":        {"unit": "mm", "dec": 1, "step": 0.1, "hard": (0.0, 3.0),  "default": 1.2},
    "toc":          {"unit": "°",  "dec": 0, "step": 1,   "hard": (0, 35),     "default": 8},
    "height":       {"unit": "mm", "dec": 1, "step": 0.1, "hard": (1.0, 8.0),  "default": 4.0},
    "margin_width": {"unit": "mm", "dec": 1, "step": 0.1, "hard": (0.0, 2.5),  "default": 1.0},
    "smoothness":   {"unit": "/5", "dec": 0, "step": 1,   "hard": (1, 5),      "default": 4},
}

# ------------------------------------------------------------------ أوزان البنود وعتبات الحكم
WEIGHTS = {
    "occlusal": 1.5, "axial": 1.2, "toc": 1.5, "height": 1.5, "margin_width": 1.0,
    "finish_line": 1.2, "margin_pos": 0.8, "undercut": 3.0, "smoothness": 1.0,
}
T1 = 0.9   # أقل من كده = مقبول
T2 = 3.5   # أكتر من كده = مرفوض
STATUS = {0: "ok", 1: "warn", 2: "fail"}

# عرض الـ margin المعقول لكل نوع finish line (برا المدى ده = قيمة غير متسقة)
FL_WIDTH_BOUNDS = {
    "chamfer": (0.2, 1.6),
    "rounded_shoulder": (0.5, 2.2),
    "shoulder": (0.5, 2.2),
    "feather": (0.05, 0.5),
}

# مدى عرض الـ margin المثالي (مم): (نوع الـ finish line، المادة)
_MARGIN_IDEAL = {
    ("chamfer", "zirconia"): (0.5, 1.0), ("chamfer", "emax"): (0.8, 1.2), ("chamfer", "pfm"): (0.5, 1.0),
    ("rounded_shoulder", "zirconia"): (0.8, 1.2), ("rounded_shoulder", "emax"): (1.0, 1.5),
    ("rounded_shoulder", "pfm"): (1.0, 1.5),
    ("shoulder", "zirconia"): (0.8, 1.2), ("shoulder", "emax"): (1.0, 1.5), ("shoulder", "pfm"): (1.0, 1.5),
    ("feather", "zirconia"): (0.1, 0.3), ("feather", "emax"): (0.1, 0.3), ("feather", "pfm"): (0.1, 0.3),
}

# مدى مناسبة نوع الـ finish line للمادة: 0 مناسب | 1 مقبول بتحفظ | 2 غير مناسب
FINISH_SUITABILITY = {
    "zirconia": {"chamfer": 0, "rounded_shoulder": 0, "shoulder": 1, "feather": 2},
    "emax":     {"chamfer": 0, "rounded_shoulder": 0, "shoulder": 1, "feather": 2},
    "pfm":      {"chamfer": 0, "rounded_shoulder": 0, "shoulder": 0, "feather": 1},
}

# موضع الـ margin حسب نوع السن (جمال في الأمامي، صحة اللثة في الخلفي)
MARGIN_POS_PENALTY = {
    "anterior": {"supragingival": 1, "equigingival": 0, "subgingival": 0},
    "premolar": {"supragingival": 0, "equigingival": 0, "subgingival": 1},
    "molar":    {"supragingival": 0, "equigingival": 0, "subgingival": 1},
}


# ------------------------------------------------------------------ المدى المثالي لكل قياس رقمي
def band(param: str, tooth: str, material: str, finish_line: str):
    """-> (lo, hi, tol_lo, tol_hi)
    القيمة داخل [lo, hi] = ممتازة | داخل التسامح = تنبيه | أبعد من كده = خطأ."""
    if param == "occlusal":
        lo, hi = {"zirconia": (1.0, 2.0), "emax": (1.5, 2.0), "pfm": (1.5, 2.0)}[material]
        return lo, hi, 0.3, 0.5
    if param == "axial":
        lo, hi = {"zirconia": (1.0, 1.5), "emax": (1.0, 1.5), "pfm": (1.2, 1.5)}[material]
        return lo, hi, 0.3, 0.4
    if param == "toc":
        return 6, 10, 2, 6
    if param == "height":
        lo = {"anterior": 3.0, "premolar": 3.5, "molar": 4.0}[tooth]
        return lo, PARAM_INFO["height"]["hard"][1], 0.5, 0.0
    if param == "margin_width":
        lo, hi = _MARGIN_IDEAL[(finish_line, material)]
        return lo, hi, (0.1 if finish_line == "feather" else 0.2), (0.2 if finish_line == "feather" else 0.3)
    if param == "smoothness":
        return 4, 5, 1, 0
    raise KeyError(param)


def numeric_penalty(v: float, lo: float, hi: float, tol_lo: float, tol_hi: float) -> int:
    eps = 1e-9
    if lo - eps <= v <= hi + eps:
        return 0
    if v < lo:
        return 1 if v >= lo - tol_lo - eps else 2
    return 1 if v <= hi + tol_hi + eps else 2


def critical_flags(case: dict) -> list[str]:
    """أخطاء قاتلة: لو موجودة الحكم النهائي "مرفوض" مهما كان باقي القياسات."""
    flags = []
    if case["undercut"] == "yes":
        flags.append("undercut")
    if case["toc"] > 20:
        flags.append("toc")
    if case["finish_line"] == "feather" and case["material"] in ("zirconia", "emax"):
        flags.append("finish_line")
    lo = band("occlusal", case["tooth"], case["material"], case["finish_line"])[0]
    if case["occlusal"] < lo - 0.6:
        flags.append("occlusal")
    return flags


def rule_grade(severity: float, fails: int, critical: list[str]) -> str:
    if critical or fails >= 2 or severity >= T2:
        return "reject"
    if severity >= T1:
        return "needs_correction"
    return "acceptable"


def evaluate(case: dict) -> dict:
    """محرك القواعد: بيفحص كل بند ويرجّع النتيجة بدون أي موديل."""
    tooth, mat, fl = case["tooth"], case["material"], case["finish_line"]
    checks = []
    for p in PARAM_ORDER:
        side, ideal = None, None
        if p in NUMERIC:
            lo, hi, tl, th = band(p, tooth, mat, fl)
            pen = numeric_penalty(case[p], lo, hi, tl, th)
            if pen:
                side = "low" if case[p] < lo else "high"
            ideal = (lo, None if p in ("height", "smoothness") else hi)
        elif p == "finish_line":
            pen = FINISH_SUITABILITY[mat][fl]
            ideal = [k for k, v in FINISH_SUITABILITY[mat].items() if v == 0]
        elif p == "margin_pos":
            pen = MARGIN_POS_PENALTY[tooth][case["margin_pos"]]
            ideal = [k for k, v in MARGIN_POS_PENALTY[tooth].items() if v == 0]
        else:  # undercut
            pen = 2 if case["undercut"] == "yes" else 0
            ideal = ["no"]
        checks.append({"param": p, "value": case[p], "penalty": pen, "status": STATUS[pen],
                       "weight": WEIGHTS[p], "side": side, "ideal": ideal})
    severity = round(sum(c["weight"] * c["penalty"] for c in checks), 3)
    fails = sum(c["penalty"] == 2 for c in checks)
    warns = sum(c["penalty"] == 1 for c in checks)
    crit = critical_flags(case)
    return {"checks": checks, "severity": severity, "fails": fails, "warns": warns,
            "critical": crit, "grade": rule_grade(severity, fails, crit)}


def consistency_issues(case: dict) -> list[str]:
    """قيم مش منطقية مع بعض (زي فحص الاتساق في مشروع CBC)."""
    lo, hi = FL_WIDTH_BOUNDS[case["finish_line"]]
    return ["margin_width"] if not (lo - 1e-9 <= case["margin_width"] <= hi + 1e-9) else []
