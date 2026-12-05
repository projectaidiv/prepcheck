"""PrepCheck — فاحص جودة تحضير التاج. شغّله بالأمر:  streamlit run app.py"""
from html import escape

import streamlit as st

from drawing import drawing_svg
from advice import PARAM_NAMES, advice_for, fmt_req, fmt_val
from model_utils import load_model_and_meta, model_files_exist, predict, quality_score, sklearn_mismatch
from standards import (CATEGORICAL, FEATURES, FINISH_LINES, FINISH_SUITABILITY, GRADES, MARGIN_POS,
                       MARGIN_POS_PENALTY, MATERIALS, NUMERIC, PARAM_INFO, TEETH, band,
                       consistency_issues, evaluate)
from translations import TEXTS

st.set_page_config(page_title="PrepCheck", page_icon="🦷", layout="wide", initial_sidebar_state="collapsed")

INK, SOFT = "#14264F", "#5A6B8E"
COL = {"ok": "#137C5A", "warn": "#B86E00", "fail": "#C0264B"}
STATUS_COLOR = {0: COL["ok"], 1: COL["warn"], 2: COL["fail"]}
GRADE_COLOR = {"acceptable": COL["ok"], "needs_correction": COL["warn"], "reject": COL["fail"]}
MARK = {"ok": "✓", "warn": "!", "fail": "✕"}

# ---------------- الحالة الابتدائية واللغة ----------------
DEFAULTS = {"tooth": "molar", "material": "emax", "finish_line": "rounded_shoulder",
            "margin_pos": "equigingival", "undercut": False}
for _p in NUMERIC:
    DEFAULTS[_p] = PARAM_INFO[_p]["default"]


def key(f):
    return f"in_{f}"


for _f, _v in DEFAULTS.items():
    st.session_state.setdefault(key(_f), _v)
    st.session_state[key(_f)] = st.session_state[key(_f)]   # يحفظ القيم حتى لو تغيّرت اللغة (الـ label بيتغيّر)
st.session_state.setdefault("lang", "ar")

lang = st.session_state["lang"]
t = TEXTS[lang]

# ---------------- الشكل (CSS): ورقة رسم هندسي بالحبر الأزرق على أبيض ----------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Readex+Pro:wght@300;400;500;600&display=swap');
:root { color-scheme: light; --ink:#14264F; --soft:#5A6B8E; --line:#C9D3EA; --grid:#E6ECF8;
        --ok:#137C5A; --warn:#B86E00; --bad:#C0264B; --blue:#2447C8; }
html, body, .stApp, .stMarkdown, button, label, p, li, h1, h2, h3, h4, input, td, th, select, textarea {
    font-family: 'Readex Pro', 'Segoe UI', Tahoma, sans-serif; }
.stApp { background: #fff; }
__RTL__
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stSidebar"],
[data-testid="collapsedControl"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent; height: 0; }
.block-container { max-width: 1120px; padding-top: 1.4rem; padding-bottom: 3rem; }

.top { display:flex; align-items:center; gap:.9rem; padding-bottom:.9rem; border-bottom:2px solid var(--ink); }
.top svg { flex:0 0 auto; }
.bname { font-size:1.55rem; font-weight:600; line-height:1.2; letter-spacing:.2px; }
.bsub { color:var(--soft); font-size:.95rem; margin-top:.15rem; }

.stTabs [data-baseweb="tab-list"] { gap:.2rem; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { height:2.6rem; padding:0 1.1rem; font-weight:500; }
.stTabs [aria-selected="true"] { color: var(--blue); }

.sec { display:flex; align-items:center; gap:.6rem; margin:1.3rem 0 .5rem; padding-bottom:.35rem; border-bottom:1px solid var(--line); }
.sec .n { width:1.6rem; height:1.6rem; border:1.5px solid var(--ink); border-radius:3px; display:inline-flex;
          align-items:center; justify-content:center; font-weight:600; font-size:.9rem; }
.sec .tt { font-weight:600; font-size:1.08rem; }
.hint { color:var(--soft); font-size:.9rem; margin:-.1rem 0 .7rem; line-height:1.8; }
.ltr { direction:ltr; unicode-bidi:isolate; display:inline-block; }
.req { color:var(--soft); font-size:.82rem; margin:-.7rem 0 .5rem; unicode-bidi:plaintext; }

.sheet { border:1.5px solid var(--ink); border-radius:4px; background:#fff; }
.sheet .cap { padding:.45rem .8rem; border-bottom:1.5px solid var(--ink); font-weight:600; font-size:.92rem; }
.sheet .draw { direction:ltr; background-image:radial-gradient(#D6DEF1 1px, transparent 1px); background-size:16px 16px;
               padding:.4rem .4rem 0; }
.sheet .draw svg { width:100%; height:auto; display:block; }
.tblock { display:grid; grid-template-columns:repeat(5,1fr); border-top:1.5px solid var(--ink); }
.tblock > div { padding:.4rem .6rem; border-inline-start:1px solid var(--line); font-size:.78rem; color:var(--soft); }
.tblock > div:first-child { border-inline-start:0; }
.tblock b { display:block; color:var(--ink); font-size:.95rem; font-weight:600; line-height:1.4; }
.tblock b.ok { color:var(--ok); } .tblock b.warn { color:var(--warn); } .tblock b.fail { color:var(--bad); }
.sheetnote { color:var(--soft); font-size:.78rem; margin:.5rem .1rem 0; line-height:1.7; }

.verdict { display:flex; gap:1.6rem; align-items:center; flex-wrap:wrap; border-top:2px solid var(--ink); padding:1.2rem 0 1rem; }
.stamp { border:3px solid; border-radius:6px; padding:.6rem 1.1rem; transform:rotate(-1.5deg); min-width:210px; }
.stamp .g { font-size:1.55rem; font-weight:600; line-height:1.4; }
.stamp .d { font-size:.85rem; color:var(--ink); margin-top:.2rem; line-height:1.7; max-width:21rem; }
.scorebox { flex:1; min-width:240px; }
.scorebox .lbl { color:var(--soft); font-size:.85rem; }
.scorebox .num { font-size:2.3rem; font-weight:600; line-height:1.15; direction:ltr; text-align:start; }
.ruler { position:relative; height:12px; margin:.5rem 0 .2rem; direction:ltr; border:1px solid var(--ink);
         background:linear-gradient(90deg,#F6D5DD 0 40%,#F8E6C6 40% 75%,#CFEBDD 75% 100%); }
.ruler::after { content:""; position:absolute; inset:0;
         background:repeating-linear-gradient(90deg, transparent 0 calc(10% - 1px), rgba(20,38,79,.35) calc(10% - 1px) 10%); }
.ruler .mk { position:absolute; top:-7px; bottom:-7px; width:3px; background:var(--ink); z-index:2; transform:translateX(-50%); }
.ruler-l { display:flex; justify-content:space-between; direction:ltr; color:var(--soft); font-size:.75rem; }
.confbox { color:var(--soft); font-size:.85rem; text-align:center; }
.confbox b { display:block; color:var(--ink); font-size:1.3rem; font-weight:600; direction:ltr; }

.fixes { margin:.4rem 0 1rem; display:flex; gap:.5rem; flex-wrap:wrap; align-items:center; font-size:.92rem; }
.fixes .chip { border:1px solid var(--ink); border-radius:3px; padding:.12rem .6rem; font-size:.88rem; }

.ihead, .irow { display:grid; grid-template-columns:2rem 1fr 11rem 12rem; gap:.8rem; align-items:start; }
.ihead { color:var(--soft); font-size:.82rem; padding:.3rem 0; border-bottom:2px solid var(--ink); }
.irow { padding:.65rem 0; border-bottom:1px solid var(--grid); }
.irow .mark { width:1.6rem; height:1.6rem; border-radius:3px; display:flex; align-items:center; justify-content:center;
              font-weight:600; font-size:.95rem; color:#fff; }
.irow.ok .mark { background:var(--ok); } .irow.warn .mark { background:var(--warn); } .irow.fail .mark { background:var(--bad); }
.iname { font-weight:500; }
.iadv { font-size:.88rem; line-height:1.85; margin-top:.15rem; }
.irow.warn .iadv { color:#7C4A00; } .irow.fail .iadv { color:#8E1B38; }
.ival, .ireq { font-size:.92rem; }
.ireq { color:var(--soft); }

.pbar { display:flex; height:14px; border:1px solid var(--ink); direction:ltr; margin:.5rem 0 .4rem; }
.pbar div { height:100%; }
.plegend { display:flex; gap:1.2rem; flex-wrap:wrap; font-size:.88rem; }
.plegend i { display:inline-block; width:.7rem; height:.7rem; margin-inline-end:.35rem; border-radius:2px; }
.plegend b { direction:ltr; unicode-bidi:isolate; }

.tbl { width:100%; border-collapse:collapse; font-size:.92rem; margin:.3rem 0 1.2rem; }
.tbl th { text-align:start; font-weight:500; color:var(--soft); border-bottom:2px solid var(--ink); padding:.45rem .6rem; }
.tbl td { border-bottom:1px solid var(--grid); padding:.55rem .6rem; unicode-bidi:plaintext; }
.tbl .c { text-align:center; }
.legend-s { color:var(--soft); font-size:.85rem; margin:-.7rem 0 1.2rem; }

.disc { border:1.5px solid var(--warn); border-radius:4px; padding:.7rem 1rem; margin-top:1.4rem; line-height:1.9;
        font-size:.92rem; background:#FFFAF0; }
.note { border-inline-start:4px solid var(--soft); padding:.35rem .9rem; margin:.5rem 0; line-height:1.9; font-size:.92rem; background:#F6F8FD; }
.note.warn { border-color:var(--warn); background:#FFFAF0; } .note.bad { border-color:var(--bad); background:#FFF5F7; }

.stButton > button { border-radius:3px; font-weight:500; }
.stButton > button[kind="primary"] { background:var(--ink); border-color:var(--ink); color:#fff; padding:.55rem 1rem; }
.stButton > button[kind="primary"]:hover { background:var(--blue); border-color:var(--blue); }
.st-key-inspect_row [data-testid="stHorizontalBlock"] { align-items:stretch; }
.st-key-sheetcol { position:sticky; top:.8rem; }

@media (max-width:760px) {
  .ihead { display:none; }
  .irow { grid-template-columns:2rem 1fr; }
  .irow .ival, .irow .ireq { grid-column:2; }
  .tblock { grid-template-columns:repeat(2,1fr); }
  .verdict { gap:1rem; }
}
</style>
"""
RTL_CSS = """
.block-container { direction: rtl; text-align: right; }
[data-testid="stSlider"] { direction: ltr; }
[data-testid="stSlider"] [data-testid="stWidgetLabel"] { direction: rtl; text-align: right; width: 100%; }
[data-testid="stWidgetLabel"] { text-align: right; }
""" if lang == "ar" else ""
st.markdown(CSS.replace("__RTL__", RTL_CSS), unsafe_allow_html=True)

LOGO = (
    '<svg width="46" height="46" viewBox="0 0 40 40" aria-hidden="true">'
    '<rect x="1" y="1" width="38" height="38" rx="3" fill="none" stroke="#14264F" stroke-width="1.6"/>'
    '<path d="M11 13c0-2.6 2.1-4.2 4.6-4.2 2 0 2.7 1 4.4 1s2.4-1 4.4-1c2.5 0 4.6 1.600 4.600 4.200 0 5-2 6.100-2.200 11'
    '-.2 4-.9 8-2.600 8-1.800 0-1.600-6-4.200-6s-2.400 6-4.200 6c-1.700 0-2.400-4-2.600-8C13 19.100 11 18 11 13z" '
    'fill="none" stroke="#2447C8" stroke-width="1.800" stroke-linejoin="round"/></svg>'
)


# ---------------- دوال مساعدة ----------------
def current_case():
    c = {f: st.session_state[key(f)] for f in FEATURES if f != "undercut"}
    c["undercut"] = "yes" if st.session_state[key("undercut")] else "no"
    for p in NUMERIC:
        c[p] = int(c[p]) if PARAM_INFO[p]["dec"] == 0 else round(float(c[p]), PARAM_INFO[p]["dec"])
    return c


def cat_label(param, value):
    if param == "finish_line":
        return t["fl_" + value]
    if param == "margin_pos":
        return t["mp_" + value]
    if param == "undercut":
        return t[value]
    return str(value)


def load_example(grade, meta):
    ex = meta["examples"][grade]
    for f in FEATURES:
        v = ex[f]
        if f == "undercut":
            st.session_state[key(f)] = (v == "yes")
        elif f in NUMERIC:
            st.session_state[key(f)] = int(round(v)) if PARAM_INFO[f]["dec"] == 0 else round(float(v), PARAM_INFO[f]["dec"])
        else:
            st.session_state[key(f)] = v
    st.session_state.pop("result", None)


def reset_all():
    for f, v in DEFAULTS.items():
        st.session_state[key(f)] = v
    st.session_state.pop("result", None)


def sheet_html(case, ev):
    n = {s: sum(c["status"] == s for c in ev["checks"]) for s in ("ok", "warn", "fail")}
    return (
        f'<div class="sheet"><div class="cap">{t["sheet_title"]}</div>'
        f'<div class="draw">{drawing_svg(case, ev)}</div>'
        f'<div class="tblock"><div>{t["tb_tooth"]}<b>{t["tooth_" + case["tooth"]]}</b></div>'
        f'<div>{t["tb_material"]}<b>{escape(t["mat_" + case["material"]].split(" (")[0])}</b></div>'
        f'<div>{t["tb_ok"]}<b class="ok">{n["ok"]}</b></div><div>{t["tb_warn"]}<b class="warn">{n["warn"]}</b></div>'
        f'<div>{t["tb_fail"]}<b class="fail">{n["fail"]}</b></div></div></div>'
        f'<div class="sheetnote">{t["sheet_legend"]}<br>{t["sheet_note"]}</div>'
    )


# ---------------- عرض النتيجة ----------------
def bd(text, p):
    """الأرقام والوحدات تتعرض LTR عشان ماتتعكسش في الصفحة العربية."""
    return f'<span class="ltr">{escape(text)}</span>' if p in NUMERIC else escape(text)


def checks_html(case, ev):
    rows = ""
    for c in ev["checks"]:
        p = c["param"]
        if p in NUMERIC:
            val, req = fmt_val(p, c["value"]), fmt_req(p, c["ideal"])
        else:
            val = cat_label(p, c["value"])
            req = " / ".join(cat_label(p, i) for i in c["ideal"])
        adv = advice_for(c, case, lang)
        rows += (f'<div class="irow {c["status"]}"><div class="mark">{MARK[c["status"]]}</div>'
                 f'<div><div class="iname">{escape(PARAM_NAMES[p][lang])}</div>'
                 + (f'<div class="iadv">{escape(adv)}</div>' if adv else "")
                 + f'</div><div class="ival">{bd(val, p)}</div><div class="ireq">{bd(req, p)}</div></div>')
    head = (f'<div class="ihead"><div></div><div>{t["col_item"]}</div><div>{t["col_measured"]}</div>'
            f'<div>{t["col_required"]}</div></div>')
    return head + rows


def render_result(res, meta):
    case, probs, top, conf = res["case"], res["probs"], res["top"], res["conf"]
    ev = evaluate(case)
    crit = ev["critical"]
    final = "reject" if crit else top
    score = quality_score(probs, bool(crit))
    gc = GRADE_COLOR[final]

    st.markdown(f'<div class="sec"><span class="n">3</span><span class="tt">{t["result_title"]}</span></div>',
                unsafe_allow_html=True)
    if case != current_case():
        st.warning(t["stale"])
    st.markdown(
        f'<div class="verdict"><div class="stamp" style="border-color:{gc};color:{gc}">'
        f'<div class="g">{t["grade_" + final]}</div><div class="d">{t["grade_desc_" + final]}</div></div>'
        f'<div class="scorebox"><div class="lbl">{t["quality_score"]}</div><div class="num">{score}<span style="font-size:1rem;color:{SOFT}"> / 100</span></div>'
        f'<div class="ruler"><div class="mk" style="left:{score}%"></div></div>'
        f'<div class="ruler-l"><span>0</span><span>50</span><span>100</span></div></div>'
        f'<div class="confbox">{t["confidence"]}<b>{conf * 100:.0f}%</b></div></div>',
        unsafe_allow_html=True)

    notes = ""
    if crit:
        names = "، ".join(PARAM_NAMES[c][lang] for c in crit) if lang == "ar" else ", ".join(PARAM_NAMES[c][lang] for c in crit)
        notes += f'<div class="note bad">{escape(t["override_note"].format(names=names))}</div>'
    elif conf < 0.60:
        notes += f'<div class="note warn">{t["low_conf"]}</div>'
    if not crit and ev["grade"] != top:
        notes += f'<div class="note">{escape(t["rules_diff"].format(g=t["grade_" + ev["grade"]]))}</div>'
    if consistency_issues(case):
                mw_txt = format(case["margin_width"], ".1f")
        notes += f'<div class="note warn">{escape(t["consistency_warn"].format(v=mw_txt))}</div>'
    outside = [p for p in NUMERIC if not (meta["ranges"][p][0] <= case[p] <= meta["ranges"][p][1])]
    if outside:
        notes += f'<div class="note warn">{escape(t["range_warn"].format(names=", ".join(outside)))}</div>'
    if notes:
        st.markdown(notes, unsafe_allow_html=True)

    bad = sorted([c for c in ev["checks"] if c["penalty"]], key=lambda c: -c["weight"] * c["penalty"])[:3]
    if bad:
        chips = "".join(f'<span class="chip">{escape(PARAM_NAMES[c["param"]][lang])}</span>' for c in bad)
        st.markdown(f'<div class="fixes"><b>{t["fix_first"]}:</b>{chips}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="fixes"><b style="color:{COL["ok"]}">✓ {t["all_good"]}</b></div>', unsafe_allow_html=True)

    st.markdown(f'<div class="sec"><span class="n">≡</span><span class="tt">{t["list_title"]}</span></div>',
                unsafe_allow_html=True)
    st.markdown(checks_html(case, ev), unsafe_allow_html=True)

    st.markdown(f'<div class="sec"><span class="n">%</span><span class="tt">{t["probs_title"]}</span></div>',
                unsafe_allow_html=True)
    seg = "".join(f'<div style="width:{probs.get(g, 0) * 100:.1f}%;background:{GRADE_COLOR[g]}"></div>' for g in GRADES)
    leg = "".join(f'<span><i style="background:{GRADE_COLOR[g]}"></i>{t["grade_" + g].split("،")[0]} <b>{probs.get(g, 0) * 100:.1f}%</b></span>'
                  for g in GRADES)
    st.markdown(f'<div class="pbar">{seg}</div><div class="plegend">{leg}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="disc">{t["disclaimer"]}</div>', unsafe_allow_html=True)


# ---------------- صفحة الفحص ----------------
def inspect_tab():
    if not model_files_exist():
        st.error(t["model_missing"])
        return
    try:
        _, meta = load_model_and_meta()
    except Exception as ex:  # noqa: BLE001
        st.error(f"{t['model_error']}\n\n`{type(ex).__name__}: {ex}`")
        return
    if set(meta["features"]) != set(FEATURES):
        st.error("model_meta.json features do not match standards.FEATURES")
        return
    mm = sklearn_mismatch(meta)
    if mm:
        st.warning(t["version_warn"].format(trained=mm[0], installed=mm[1]))

    with st.container(key="inspect_row"):
        left, right = st.columns([1.05, 1], gap="large")

        with left:
            st.markdown(f'<div class="sec"><span class="n">1</span><span class="tt">{t["step1"]}</span></div>'
                        f'<div class="hint">{t["case_hint"]}</div>', unsafe_allow_html=True)
            st.radio(t["tooth"], TEETH, format_func=lambda v: t["tooth_" + v], horizontal=True, key=key("tooth"))
            st.radio(t["material"], MATERIALS, format_func=lambda v: t["mat_" + v], horizontal=True, key=key("material"))

            st.markdown(f'<div class="sec"><span class="n">2</span><span class="tt">{t["step2"]}</span></div>'
                        f'<div class="hint">{t["meas_hint"]}</div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            c1.selectbox(t["finish_line"], FINISH_LINES, format_func=lambda v: t["fl_" + v], key=key("finish_line"))
            c2.selectbox(t["margin_pos"], MARGIN_POS, format_func=lambda v: t["mp_" + v], key=key("margin_pos"))

            tooth, mat, fl = st.session_state[key("tooth")], st.session_state[key("material")], st.session_state[key("finish_line")]

            def slider(col, p):
                info = PARAM_INFO[p]
                lo, hi, tl, th = band(p, tooth, mat, fl)
                ideal = (lo, None if p in ("height", "smoothness") else hi)
                with col:
                    if p == "smoothness":
                        st.select_slider(f"{PARAM_NAMES[p][lang]}", options=[1, 2, 3, 4, 5],
                                         format_func=lambda v: t[f"smooth_{v}"], key=key(p))
                    elif info["dec"] == 0:
                        st.slider(f"{PARAM_NAMES[p][lang]} ({info['unit']})", int(info["hard"][0]), int(info["hard"][1]),
                                  step=int(info["step"]), key=key(p))
                    else:
                        st.slider(f"{PARAM_NAMES[p][lang]} ({info['unit']})", float(info["hard"][0]), float(info["hard"][1]),
                                  step=float(info["step"]), format=f"%.{info['dec']}f", key=key(p))
                    st.markdown(f'<div class="req">{t["required"]}: <span class="ltr">{escape(fmt_req(p, ideal))}</span></div>', unsafe_allow_html=True)

            for pa, pb in (("occlusal", "axial"), ("toc", "height"), ("margin_width", "smoothness")):
                a, b = st.columns(2)
                slider(a, pa)
                slider(b, pb)
            st.toggle(t["undercut"], key=key("undercut"))

            st.markdown(f"**{t['samples']}**")
            sc = st.columns(3)
            for col_, g in zip(sc, GRADES):
                col_.button(t["sample_" + g], key=f"ex_{g}", on_click=load_example, args=(g, meta), use_container_width=True)

        case = current_case()
        ev_live = evaluate(case)
        with right:
            with st.container(key="sheetcol"):
                st.markdown(sheet_html(case, ev_live), unsafe_allow_html=True)
                go = st.button(t["inspect_btn"], type="primary", use_container_width=True, key="inspect")
                st.button(t["reset"], key="reset", on_click=reset_all, use_container_width=True)

    if go:
        with st.spinner(t["inspecting"]):
            top, conf, probs = predict(case)
        st.session_state["result"] = {"case": dict(case), "top": top, "conf": conf, "probs": probs}
        st.rerun()

    res = st.session_state.get("result")
    if res:
        render_result(res, meta)
    else:
        st.markdown(f'<div class="hint" style="margin-top:1rem">{t["fill_hint"]}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="disc">{t["disclaimer"]}</div>', unsafe_allow_html=True)


# ---------------- صفحة المعايير ----------------
def standards_tab():
    st.markdown(f'<div class="sec"><span class="n">§</span><span class="tt">{t["std_title"]}</span></div>'
                f'<div class="hint">{t["std_intro"]}</div>', unsafe_allow_html=True)

    def rng(lo, hi, unit):
        return f"{lo:g} – {hi:g} {unit}"

    st.markdown(f"**{t['std_t1']}**")
    head = "".join(f"<th>{c}</th>" for c in t["std_t1_cols"])
    rows = ""
    for m in MATERIALS:
        o = band("occlusal", "molar", m, "chamfer")
        a = band("axial", "molar", m, "chamfer")
        tc = band("toc", "molar", m, "chamfer")
        mc = band("margin_width", "molar", m, "chamfer")
        ms = band("margin_width", "molar", m, "shoulder")
        rows += (f"<tr><td><b>{escape(t['mat_' + m])}</b></td><td>{rng(o[0], o[1], 'mm')}</td><td>{rng(a[0], a[1], 'mm')}</td>"
                 f"<td>{rng(tc[0], tc[1], '°')}</td><td>{rng(mc[0], mc[1], 'mm')}</td><td>{rng(ms[0], ms[1], 'mm')}</td></tr>")
    st.markdown(f'<table class="tbl"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>', unsafe_allow_html=True)

    st.markdown(f"**{t['std_t2']}**")
    rows = "".join(f"<td>{band('height', tth, 'emax', 'chamfer')[0]:g} mm</td>" for tth in TEETH)
    heads = "".join(f"<th>{t['tooth_' + tth]}</th>" for tth in TEETH)
    st.markdown(f'<table class="tbl"><thead><tr>{heads}</tr></thead><tbody><tr>{rows}</tr></tbody></table>', unsafe_allow_html=True)

    sym = {0: ("✔", COL["ok"]), 1: ("⚠", COL["warn"]), 2: ("✖", COL["fail"])}
    st.markdown(f"**{t['std_t3']}**")
    heads = "<th></th>" + "".join(f"<th class='c'>{t['fl_' + f]}</th>" for f in FINISH_LINES)
    rows = ""
    for m in MATERIALS:
        cells = "".join(f"<td class='c' style='color:{sym[FINISH_SUITABILITY[m][f]][1]}'>{sym[FINISH_SUITABILITY[m][f]][0]}</td>"
                        for f in FINISH_LINES)
        rows += f"<tr><td><b>{escape(t['mat_' + m])}</b></td>{cells}</tr>"
    st.markdown(f'<table class="tbl"><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table>'
                f'<div class="legend-s">{t["std_t3_legend"]}</div>', unsafe_allow_html=True)

    st.markdown(f"**{t['std_t4']}**")
    heads = "<th></th>" + "".join(f"<th class='c'>{t['mp_' + mp]}</th>" for mp in MARGIN_POS)
    rows = ""
    for tth in TEETH:
        cells = "".join(f"<td class='c' style='color:{sym[MARGIN_POS_PENALTY[tth][mp]][1]}'>{sym[MARGIN_POS_PENALTY[tth][mp]][0]}</td>"
                        for mp in MARGIN_POS)
        rows += f"<tr><td><b>{t['tooth_' + tth]}</b></td>{cells}</tr>"
    st.markdown(f'<table class="tbl"><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table>', unsafe_allow_html=True)

    st.markdown(f"**{t['std_grade_title']}**")
    st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(t["std_grade"], 1)))


# ---------------- صفحة عن المشروع ----------------
def about_tab():
    st.markdown(f'<div class="sec"><span class="n">i</span><span class="tt">{t["about_title"]}</span></div>', unsafe_allow_html=True)
    st.write(t["about_intro"])
    st.subheader(t["about_how_title"])
    st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(t["about_how"], 1)))
    st.subheader(t["about_data_title"])
    st.write(t["about_data"])
    st.subheader(t["about_model_title"])
    st.write(t["about_model"])
    if model_files_exist():
        try:
            _, meta = load_model_and_meta()
            labels = ("عدد العينات", "دقة الاختبار", "Cross-validation (5-fold)") if lang == "ar" else \
                     ("Samples", "Test accuracy", "Cross-validation (5-fold)")
            vals = (f"{meta['n_samples']:,}", f"{meta['test_accuracy'] * 100:.1f}%",
                    f"{meta['cv_mean'] * 100:.1f}% ± {meta['cv_std'] * 100:.1f}")
            head = "".join(f"<th>{x}</th>" for x in labels)
            body = "".join(f"<td>{x}</td>" for x in vals)
            st.markdown(f'<table class="tbl"><thead><tr>{head}</tr></thead><tbody><tr>{body}</tr></tbody></table>',
                        unsafe_allow_html=True)
        except Exception:  # noqa: BLE001
            pass
    st.subheader(t["about_limits_title"])
    st.markdown("\n".join(f"- {i}" for i in t["about_limits"]))
    st.markdown(f'<div class="disc">{t["disclaimer"]}</div>', unsafe_allow_html=True)


# ---------------- الهيكل العام ----------------
hc1, hc2 = st.columns([5, 1.6])
with hc1:
    st.markdown(f'<div class="top">{LOGO}<div><div class="bname">{t["brand"]}</div>'
                f'<div class="bsub">{t["brand_sub"]}</div></div></div>', unsafe_allow_html=True)
with hc2:
    st.radio("language", ["ar", "en"], format_func=lambda k: {"ar": "العربية", "en": "English"}[k],
             horizontal=True, key="lang", label_visibility="collapsed")

tab_a, tab_b, tab_c = st.tabs([t["tab_inspect"], t["tab_standards"], t["tab_about"]])
with tab_a:
    inspect_tab()
with tab_b:
    standards_tab()
with tab_c:
    about_tab()
