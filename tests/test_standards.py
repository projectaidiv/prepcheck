"""اختبارات محرك القواعد والأمثلة: python tests/test_standards.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import standards as S  # noqa: E402

GOOD = dict(tooth="molar", material="emax", occlusal=1.8, axial=1.2, toc=8, height=4.5, margin_width=1.2,
            smoothness=5, finish_line="rounded_shoulder", margin_pos="equigingival", undercut="no")


def test_good_case_is_acceptable():
    ev = S.evaluate(GOOD)
    assert ev["grade"] == "acceptable" and ev["severity"] == 0 and not ev["critical"]


def test_undercut_is_critical():
    ev = S.evaluate({**GOOD, "undercut": "yes"})
    assert "undercut" in ev["critical"] and ev["grade"] == "reject"


def test_feather_edge_on_ceramic_is_critical_but_ok_on_pfm_with_caution():
    assert "finish_line" in S.evaluate({**GOOD, "finish_line": "feather", "margin_width": 0.2})["critical"]
    ev = S.evaluate({**GOOD, "material": "pfm", "finish_line": "feather", "margin_width": 0.2})
    assert "finish_line" not in ev["critical"]


def test_large_taper_is_critical():
    assert "toc" in S.evaluate({**GOOD, "toc": 25})["critical"]


def test_single_warning_needs_correction():
    ev = S.evaluate({**GOOD, "toc": 12})          # أكبر من 10 بقدر بسيط = تنبيه
    assert ev["warns"] == 1 and ev["grade"] == "needs_correction"


def test_two_failures_reject():
    ev = S.evaluate({**GOOD, "height": 2.0, "occlusal": 1.0})
    assert ev["fails"] >= 2 and ev["grade"] == "reject"


def test_height_depends_on_tooth():
    low = {**GOOD, "height": 3.7}
    assert S.evaluate({**low, "tooth": "anterior"})["checks"][3]["penalty"] == 0
    assert S.evaluate({**low, "tooth": "molar"})["checks"][3]["penalty"] == 1


def test_margin_position_depends_on_tooth():
    a = S.evaluate({**GOOD, "tooth": "anterior", "margin_pos": "supragingival"})
    m = S.evaluate({**GOOD, "tooth": "molar", "margin_pos": "supragingival"})
    assert a["warns"] == 1 and m["warns"] == 0


def test_consistency_check():
    assert S.consistency_issues({**GOOD, "finish_line": "feather", "margin_width": 1.5}) == ["margin_width"]
    assert S.consistency_issues(GOOD) == []


def test_examples_in_meta_are_consistent_and_in_range():
    meta = json.loads((ROOT / "model" / "model_meta.json").read_text(encoding="utf-8"))
    for g, ex in meta["examples"].items():
        assert S.consistency_issues(ex) == [], g
        for p in S.NUMERIC:
            lo, hi = meta["ranges"][p]
            assert lo <= ex[p] <= hi, (g, p)
        assert S.evaluate(ex)["grade"] == g, g


if __name__ == "__main__":
    fns = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in fns:
        f()
        print("✓", f.__name__)
    print(f"✅ {len(fns)} اختبارات نجحت")
