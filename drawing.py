"""رسم مقطع التحضير (SVG) — بيتغيّر مع القياسات، وألوان القياسات من محرك القواعد."""
import math

INK = "#14264F"
COL = {"ok": "#137C5A", "warn": "#B86E00", "fail": "#C0264B"}
STATUS_COLOR = {0: COL["ok"], 1: COL["warn"], 2: COL["fail"]}

TXT = 'font-size="12" font-weight="600" style="paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round"'
EXT = 'stroke="#B9C4DE" stroke-dasharray="3 3" stroke-width="1"'
PAT = [0, -1, .6, -.9, .8, -.5, .9, -.7, 0]


def vdim(x, y1, y2, color):
    return (f'<g stroke="{color}" fill="none" stroke-width="1.5"><line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}"/>'
            f'<line x1="{x - 5:.1f}" y1="{y1:.1f}" x2="{x + 5:.1f}" y2="{y1:.1f}"/>'
            f'<line x1="{x - 5:.1f}" y1="{y2:.1f}" x2="{x + 5:.1f}" y2="{y2:.1f}"/></g>')


def hdim(y, x1, x2, color):
    return (f'<g stroke="{color}" fill="none" stroke-width="1.5"><line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}"/>'
            f'<line x1="{x1:.1f}" y1="{y - 5:.1f}" x2="{x1:.1f}" y2="{y + 5:.1f}"/>'
            f'<line x1="{x2:.1f}" y1="{y - 5:.1f}" x2="{x2:.1f}" y2="{y + 5:.1f}"/></g>')


def drawing_svg(case, ev):
    k, W, H, cx, y_g = 20.0, 480, 330, 240, 262
    pen = {c["param"]: c["penalty"] for c in ev["checks"]}
    col = lambda p: STATUS_COLOR[pen[p]]  # noqa: E731
    Hb = {"anterior": 56, "premolar": 66, "molar": 78}[case["tooth"]]
    occ, ax, toc, h, mw, fl = case["occlusal"], case["axial"], case["toc"], case["height"], case["margin_width"], case["finish_line"]
    y_m = y_g + {"supragingival": -16, "equigingival": 0, "subgingival": 15}[case["margin_pos"]]
    hp = h * k
    y_t = y_m - hp
    Ht = max(Hb - hp * math.tan(math.radians(toc / 2)), 8.0)
    wx = lambda tt: Hb - (Hb - Ht) * tt  # noqa: E731
    wy = lambda tt: y_m - hp * tt  # noqa: E731
    w = max(mw * k, 4.0) if fl == "feather" else mw * k
    x_rR, x_rL = cx + Hb + w, cx - Hb - w
    r = min(7.0, w * 0.8)
    ta = min(r / hp, 0.5) if hp else 0
    e = min(0.7 * w, 20.0)
    amp = {5: 0, 4: 0, 3: 2.5, 2: 5, 1: 8}[int(case["smoothness"])]

    top_pts = [(cx - Ht + 2 * Ht * i / 8, y_t + amp * PAT[i]) for i in range(9)]
    top = f"M {top_pts[0][0]:.1f} {top_pts[0][1]:.1f} " + " ".join(f"L {x:.1f} {y:.1f}" for x, y in top_pts[1:])
    if fl == "shoulder":
        right = f"L {cx + Hb:.1f} {y_m:.1f} L {x_rR:.1f} {y_m:.1f} L {x_rR:.1f} {H - 5}"
        left = f"L {x_rL:.1f} {y_m:.1f} L {cx - Hb:.1f} {y_m:.1f}"
    elif fl == "rounded_shoulder":
        right = (f"L {cx + wx(ta):.1f} {wy(ta):.1f} Q {cx + Hb:.1f} {y_m:.1f} {cx + Hb + r:.1f} {y_m:.1f} "
                 f"L {x_rR:.1f} {y_m:.1f} L {x_rR:.1f} {H - 5}")
        left = (f"L {x_rL:.1f} {y_m:.1f} L {cx - Hb - r:.1f} {y_m:.1f} "
                f"Q {cx - Hb:.1f} {y_m:.1f} {cx - wx(ta):.1f} {wy(ta):.1f}")
    elif fl == "chamfer":
        right = (f"L {cx + Hb:.1f} {y_m:.1f} Q {cx + Hb + 0.12 * w:.1f} {y_m + 0.9 * e:.1f} {x_rR:.1f} {y_m + e:.1f} "
                 f"L {x_rR:.1f} {H - 5}")
        left = (f"L {x_rL:.1f} {y_m + e:.1f} Q {cx - Hb - 0.12 * w:.1f} {y_m + 0.9 * e:.1f} {cx - Hb:.1f} {y_m:.1f}")
    else:  # feather
        right = f"L {cx + Hb:.1f} {y_m:.1f} L {x_rR:.1f} {y_m + 14:.1f} L {x_rR:.1f} {H - 5}"
        left = f"L {x_rL:.1f} {y_m + 14:.1f} L {cx - Hb:.1f} {y_m:.1f}"
    up = ""
    if case["undercut"] == "yes":
        up = " ".join(f"L {cx - wx(tt) + off:.1f} {wy(tt):.1f}" for tt, off in [(0.28, 0), (0.40, 13), (0.50, 15), (0.62, 0)])
    close = f"L {top_pts[0][0]:.1f} {top_pts[0][1]:.1f}"
    fill_d = f"{top} {right} L {x_rL:.1f} {H - 5} {left} {up} {close} Z"
    line_d = f"{top} {right} M {x_rL:.1f} {H - 5} {left} {up} {close}"

    y_o = y_t - occ * k
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="preparation section">']
    parts.append(f'<path d="{fill_d}" fill="#FBF4E6" stroke="none"/>')
    parts.append(f'<rect x="0" y="{y_g}" width="{W}" height="{H - y_g}" fill="#F2A7B7" fill-opacity=".28"/>')
    parts.append(f'<line x1="0" y1="{y_g}" x2="{W}" y2="{y_g}" stroke="#D9778F" stroke-width="1.2" stroke-dasharray="5 4"/>')
    parts.append(f'<text x="8" y="{y_g - 5}" font-size="10" fill="#B0566E">gum line</text>')
    parts.append(f'<path d="{line_d}" fill="none" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>')
    if pen["smoothness"]:
        parts.append(f'<path d="{top}" fill="none" stroke="{col("smoothness")}" stroke-width="3" stroke-linejoin="round"/>')
    # شكل السن الأصلي (منقّط)
    parts.append(
        f'<path d="M {cx - Hb - ax * k:.1f} {y_m:.1f} L {cx - Ht - ax * k:.1f} {y_o:.1f} L {cx + Ht + ax * k:.1f} {y_o:.1f} '
        f'L {cx + Hb + ax * k:.1f} {y_m:.1f}" fill="none" stroke="#8A97BC" stroke-width="1.3" stroke-dasharray="6 4" stroke-linejoin="round"/>')
    # الارتفاع (يسار)
    xd = 40
    parts.append(f'<line x1="{xd}" y1="{y_t:.1f}" x2="{cx - Ht - 6:.1f}" y2="{y_t:.1f}" {EXT}/>')
    parts.append(f'<line x1="{xd}" y1="{y_m:.1f}" x2="{x_rL - 6:.1f}" y2="{y_m:.1f}" {EXT}/>')
    parts.append(vdim(xd, y_t, y_m, col("height")))
    parts.append(f'<text x="{xd - 4}" y="{y_t - 8:.1f}" fill="{col("height")}" {TXT}>H {h:.1f} mm</text>')
    # التخفيض الإطباقي (يمين)
    xo = W - 36
    parts.append(f'<line x1="{cx + Ht + 6:.1f}" y1="{y_t:.1f}" x2="{xo}" y2="{y_t:.1f}" {EXT}/>')
    parts.append(f'<line x1="{cx + Ht + ax * k + 6:.1f}" y1="{y_o:.1f}" x2="{xo}" y2="{y_o:.1f}" {EXT}/>')
    parts.append(vdim(xo, y_o, y_t, col("occlusal")))
    parts.append(f'<text x="{xo + 4}" y="{y_o - 8:.1f}" text-anchor="end" fill="{col("occlusal")}" {TXT}>Occ {occ:.1f} mm</text>')
    # التخفيض المحوري
    ya = y_m - hp * 0.55
    xw, xr_ = cx + wx(0.55), cx + wx(0.55) + ax * k
    parts.append(hdim(ya, xw, xr_, col("axial")))
    parts.append(f'<text x="{xr_ + 8:.1f}" y="{ya + 4:.1f}" fill="{col("axial")}" {TXT}>Ax {ax:.1f} mm</text>')
    # TOC داخل السن
    ym_ = y_t + hp * 0.5
    parts.append(f'<rect x="{cx - 38}" y="{ym_ - 13:.1f}" width="76" height="26" rx="3" fill="#fff" stroke="{col("toc")}" stroke-width="1.5"/>')
    parts.append(f'<text x="{cx}" y="{ym_ + 4:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="{col("toc")}">TOC {toc}°</text>')
    for sgn in (-1, 1):
        parts.append(f'<line x1="{cx + sgn * Ht:.1f}" y1="{y_t:.1f}" x2="{cx + sgn * max(Ht - 34 * math.tan(math.radians(toc / 2)), 2):.1f}" '
                     f'y2="{y_t - 34:.1f}" stroke="#8A97BC" stroke-width="1" stroke-dasharray="2 3"/>')
    # الـ margin
    ym2 = y_m + 26
    xa, xb = cx + Hb, cx + Hb + mw * k
    parts.append(f'<line x1="{xa:.1f}" y1="{y_m:.1f}" x2="{xa:.1f}" y2="{ym2 + 6:.1f}" {EXT}/>')
    parts.append(f'<line x1="{xb:.1f}" y1="{y_m + (e if fl == "chamfer" else 0):.1f}" x2="{xb:.1f}" y2="{ym2 + 6:.1f}" {EXT}/>')
    parts.append(hdim(ym2, xa, max(xb, xa + 3), col("margin_width")))
    parts.append(f'<text x="{W - 8}" y="{ym2 + 4:.1f}" text-anchor="end" fill="{col("margin_width")}" {TXT}>M {mw:.1f} mm</text>')
    fl_name = {"chamfer": "Chamfer", "rounded_shoulder": "Rounded shoulder", "shoulder": "Shoulder", "feather": "Feather edge"}[fl]
    parts.append(f'<text x="{W - 8}" y="{y_m - 8:.1f}" text-anchor="end" fill="{col("finish_line")}" {TXT}>{fl_name}</text>')
    if case["undercut"] == "yes":
        ucx, ucy = cx - wx(0.45) + 14, wy(0.45)
        parts.append(f'<circle cx="{ucx:.1f}" cy="{ucy:.1f}" r="17" fill="none" stroke="{COL["fail"]}" stroke-width="1.8" stroke-dasharray="4 3"/>')
        parts.append(f'<text x="{ucx - 24:.1f}" y="{ucy + 4:.1f}" text-anchor="end" fill="{COL["fail"]}" {TXT}>Undercut</text>')
    parts.append("</svg>")
    return "".join(parts)


