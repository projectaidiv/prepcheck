"""نصائح التعديل لكل بند في ورقة الفحص (عربي / English). النصوص هنا فقط، والأرقام بتيجي من standards.py."""
from standards import PARAM_INFO

PARAM_NAMES = {
    "occlusal": {"ar": "التخفيض الإطباقي / القاطع", "en": "Occlusal / incisal reduction"},
    "axial": {"ar": "التخفيض المحوري", "en": "Axial reduction"},
    "toc": {"ar": "زاوية التقارب الكلية (TOC)", "en": "Total occlusal convergence (TOC)"},
    "height": {"ar": "ارتفاع التحضير", "en": "Preparation height"},
    "margin_width": {"ar": "عرض الـ margin", "en": "Margin width"},
    "finish_line": {"ar": "نوع الـ finish line", "en": "Finish line type"},
    "margin_pos": {"ar": "موضع الـ margin", "en": "Margin position"},
    "undercut": {"ar": "وجود undercut", "en": "Undercut"},
    "smoothness": {"ar": "نعومة السطح وتدوير الزوايا", "en": "Surface smoothness & rounded angles"},
}

# رسائل البنود الرقمية: {v} القيمة، {req} المدى المطلوب
NUM = {
    "occlusal": {
        "low": {"ar": "التخفيض الإطباقي ({v}) أقل من المطلوب للمادة ({req}). السمك لا يكفي ويزيد خطر كسر التاج، فزِد التخفيض.",
                "en": "Occlusal reduction ({v}) is below what this material needs ({req}). The ceramic or metal would be too thin and prone to fracture; reduce more."},
        "high": {"ar": "التخفيض الإطباقي ({v}) أكبر من اللازم ({req}). يقلل ارتفاع التحضير ويقرّب القطع من اللب.",
                 "en": "Occlusal reduction ({v}) is more than needed ({req}). It shortens the preparation and gets close to the pulp."},
    },
    "axial": {
        "low": {"ar": "التخفيض المحوري ({v}) غير كافٍ ({req}). لن يتوفر سمك للمادة، وسيخرج التاج بحجم زائد (overcontour).",
                "en": "Axial reduction ({v}) is insufficient ({req}). There is no room for the material and the crown will be overcontoured."},
        "high": {"ar": "التخفيض المحوري ({v}) زائد ({req}). يضعف السن ويقرّب من اللب.",
                 "en": "Axial reduction ({v}) is excessive ({req}). It weakens the tooth and approaches the pulp."},
    },
    "toc": {
        "low": {"ar": "زاوية التقارب ({v}) صغيرة جدًا، أي أن الجدران شبه متوازية. يصعب جلوس التاج ويتعذر خروج الأسمنت الزائد (المطلوب {req}).",
                "en": "Convergence ({v}) is too small (walls nearly parallel). The crown is hard to seat and cement cannot escape (required {req})."},
        "high": {"ar": "زاوية التقارب ({v}) كبيرة. تقل الاحتفاظية (retention) ويرتفع خطر انفكاك التاج، فقرّب الجدران لتصل إلى {req}.",
                 "en": "Convergence ({v}) is too large. Retention drops and the crown may debond; bring the walls closer to {req}."},
    },
    "height": {
        "low": {"ar": "ارتفاع التحضير ({v}) أقل من الحد الأدنى لهذا السن ({req}). تقل الاحتفاظية والمقاومة؛ فكّر في أخاديد أو صناديق إضافية أو إطالة التاج السريري.",
                "en": "Preparation height ({v}) is below the minimum for this tooth ({req}). Retention and resistance fall; consider grooves, boxes or crown lengthening."},
        "high": {"ar": "", "en": ""},
    },
    "margin_width": {
        "low": {"ar": "عرض الـ margin ({v}) أقل من المطلوب لهذا الـ finish line والمادة ({req}). لا يوفر سمكًا كافيًا عند الحافة.",
                "en": "Margin width ({v}) is less than required for this finish line and material ({req}). The edge will be too thin."},
        "high": {"ar": "عرض الـ margin ({v}) أكبر من المطلوب ({req}). يعني قطعًا زائدًا من البناء السني.",
                 "en": "Margin width ({v}) is more than required ({req}). It removes extra tooth structure."},
    },
    "smoothness": {
        "low": {"ar": "السطح غير ناعم أو الزوايا الخطّية حادة. تتركّز الإجهادات ويقل ضبط الطبعة، فصقل وقرّب الزوايا بسنبلة ناعمة.",
                "en": "The surface is rough or the line angles are sharp. Stress concentrates and impressions suffer; finish with a fine bur and round the angles."},
        "high": {"ar": "", "en": ""},
    },
}

FINISH = {
    ("feather", 2): {"ar": "الـ feather edge غير مناسب للتاج السيراميكي (حافة رقيقة قابلة للكسر). حوّله إلى chamfer أو rounded shoulder.",
                     "en": "A feather edge is unsuitable for ceramic crowns (thin edge that chips). Change it to a chamfer or rounded shoulder."},
    ("feather", 1): {"ar": "الـ feather edge مقبول مع المعدن فقط ويصعب التحكم في حدوده. يفضَّل chamfer أو shoulder.",
                     "en": "A feather edge is tolerable only with metal and its limit is hard to control. A chamfer or shoulder is preferred."},
    ("shoulder", 1): {"ar": "الـ shoulder بزاوية داخلية حادة يولّد إجهادات في السيراميك. استدِر الزاوية الداخلية (rounded shoulder).",
                      "en": "A shoulder with a sharp internal angle concentrates stress in ceramic. Round the internal angle (rounded shoulder)."},
}

MARGIN_POS = {
    ("anterior", "supragingival"): {"ar": "الحافة فوق اللثة في الأسنان الأمامية قد تظهر للعين وتؤثر على الجمال. الأفضل عند مستوى اللثة أو أسفلها قليلًا.",
                                    "en": "A supragingival margin on an anterior tooth may show and hurt esthetics. Place it at gum level or slightly below."},
    ("premolar", "subgingival"): {"ar": "الحافة تحت اللثة تصعّب الطباعة وإزالة الأسمنت وقد تؤذي اللثة. الأفضل فوق اللثة أو عند مستواها.",
                                  "en": "A subgingival margin makes impressions and cement cleanup harder and can irritate the gingiva. Prefer supra- or equigingival."},
    ("molar", "subgingival"): {"ar": "الحافة تحت اللثة في الأسنان الخلفية تصعّب الطباعة وإزالة الأسمنت وقد تؤذي اللثة. الأفضل فوق اللثة أو عند مستواها.",
                               "en": "A subgingival margin on a posterior tooth makes impressions and cement cleanup harder and can irritate the gingiva. Prefer supra- or equigingival."},
}

UNDERCUT_MSG = {"ar": "يوجد undercut، وسيمنع جلوس التاج بالكامل. أزِله قبل أخذ الطبعة.",
                "en": "An undercut is present and will stop the crown from seating fully. Remove it before taking the impression."}


def fmt_val(param: str, v) -> str:
    info = PARAM_INFO[param]
    if param == "smoothness":
        return f"{int(v)}/5"
    sep = "" if info["unit"] == "°" else " "
    return f"{v:.{info['dec']}f}{sep}{info['unit']}"


def fmt_req(param: str, ideal) -> str:
    """نص المدى المطلوب لبند رقمي."""
    info = PARAM_INFO[param]
    lo, hi = ideal
    d, u = info["dec"], info["unit"]
    sp = "" if u == "°" else " "
    if param == "smoothness":
        return f"≥ {int(lo)}/5"
    if hi is None:
        return f"≥ {lo:.{d}f}{sp}{u}"
    return f"{lo:.{d}f} – {hi:.{d}f}{sp}{u}"


def advice_for(check: dict, case: dict, lang: str) -> str:
    """جملة النصيحة للبند (فاضية لو البند سليم)."""
    if check["penalty"] == 0:
        return ""
    p = check["param"]
    if p in NUM:
        msg = NUM[p][check["side"]][lang]
        return msg.format(v=fmt_val(p, check["value"]), req=fmt_req(p, check["ideal"]))
    if p == "finish_line":
        return FINISH.get((check["value"], check["penalty"]), {}).get(lang, "")
    if p == "margin_pos":
        return MARGIN_POS.get((case["tooth"], check["value"]), {}).get(lang, "")
    if p == "undercut":
        return UNDERCUT_MSG[lang]
    return ""
