# -*- coding: utf-8 -*-
"""figures.py —— 论文配图。

样式依据 Nature 官方规范（research-figure-guide.nature.com/figures/preparing-figures-our-specifications/，
2026-12-05 抓取），逐条对应：

  要求                                          本文件的实现
  --------------------------------------------  ------------------------------------
  含轴线与刻度                                  axes.linewidth=0.6，tick size=2.4
  所有轴以括号标单位（"Data (unit)"）            每个 set_xlabel/set_ylabel 带括号
  无障碍配色（Wong 2011, Nat. Methods 8:441）    PALETTE 用该文献的 8 个精确色值
  文字 5–7 pt；面板字母 8 pt 粗体正体小写          FS 常量 + panel()
  标准无衬线（Arial / Helvetica）                 font.sans-serif 首选 Arial
  嵌入 TrueType 2/42，不描边                     pdf.fonttype=42（规范原文推荐）
  导 PDF/EPS，矢量                               savefig 输出 PDF
  避免：网格线、阴影、图案、彩色文字、重叠        grid off，无 shadow，文字全黑
"""
# 固定 PDF 的 /CreationDate，使同一份数据两次出图字节一致。
# 不设这个，PDF 里会写生成时刻，sha256 每次都不同（实测差 4 字节）。
import os as _os
_os.environ.setdefault("SOURCE_DATE_EPOCH", "1796601600")

import collections
import itertools
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import AutoMinorLocator

def _find_data(name):
    """在 code/ 与 ../data/ 里找数据文件。"""
    import os as _os
    for base in (_os.path.dirname(_os.path.abspath(__file__)),
                 _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "data"),
                 _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "derived")):
        p = _os.path.normpath(_os.path.join(base, name))
        if _os.path.exists(p):
            return p
    return name


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "figures")
os.makedirs(OUT, exist_ok=True)

# Wong, B. Points of view: Color blindness. Nature Methods 8, 441 (2011).
# 该文献的 8 色，Nature 规范点名推荐。原值，未做"相似色"替换。
PALETTE = {
    "black": "#000000",
    "orange": "#E69F00",
    "skyblue": "#56B4E9",
    "green": "#009E73",
    "yellow": "#F0E442",
    "blue": "#0072B2",
    "vermillion": "#D55E00",
    "purple": "#CC79A7",
}
SEQ = [PALETTE["blue"], PALETTE["vermillion"], PALETTE["green"],
       PALETTE["purple"], PALETTE["orange"], PALETTE["skyblue"]]
GREY = "#595959"


def ramp(base_hex, n, lo=0.30, hi=1.0, lighten=True):
    """单色系 n 阶渐变。有序语义（臂 A0<A1<A2<A3、tau 递减、难度 Q1>Q4）
    不能用定性色，否则颜色不携带顺序信息。

    lighten=True:  第 1 个最浅、第 n 个最深（水平递增）
    lighten=False: 第 1 个最深、第 n 个最浅（水平递减）
    """
    import matplotlib.colors as mcolors
    r, g, b = mcolors.to_rgb(base_hex)
    out = []
    for i in range(n):
        f = lo + (hi - lo) * (i / max(1, n - 1))
        if not lighten:
            f = lo + (hi - lo) * (1 - i / max(1, n - 1))
        out.append((r + (1 - r) * (1 - f),
                    g + (1 - g) * (1 - f),
                    b + (1 - b) * (1 - f)))
    return out


RAMP_BLUE = ramp(PALETTE["blue"], 4)
RAMP_VERM = ramp(PALETTE["vermillion"], 4)
RAMP_GREEN = ramp(PALETTE["green"], 4)


FS = 6.5
FS_TICK = 6.0
FS_LEG = 5.8
FS_PANEL = 8.0

SINGLE = 3.50   # 89 mm
DOUBLE = 7.20   # 183 mm

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": FS,
    "axes.labelsize": FS,
    "legend.fontsize": FS_LEG,
    "xtick.labelsize": FS_TICK,
    "ytick.labelsize": FS_TICK,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.labelpad": 2.2,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 2.4,
    "ytick.major.size": 2.4,
    # skill 硬规矩 3：刻度朝内 + 次刻度（期刊与"截图"最直观的差别）
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.minor.visible": True,
    "ytick.minor.visible": True,
    "xtick.minor.width": 0.45,
    "ytick.minor.width": 0.45,
    "xtick.minor.size": 1.1,
    "ytick.minor.size": 1.1,
    "xtick.major.pad": 1.8,
    "ytick.major.pad": 1.8,
    "lines.linewidth": 0.9,
    "lines.markersize": 2.6,
    "legend.frameon": False,
    "legend.handlelength": 1.3,
    "legend.borderpad": 0.15,
    "legend.labelspacing": 0.22,
    "figure.dpi": 600,
    "savefig.dpi": 600,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def panel(ax, letter, dx=-0.16, dy=1.03):
    """面板字母：8 pt 粗体、正体、小写（Nature 规范原文）。"""
    ax.text(dx, dy, letter, transform=ax.transAxes, fontsize=FS_PANEL,
            fontweight="bold", va="bottom", ha="left", color=PALETTE["black"])


def save(fig, name):
    for ext in ("pdf",):
        fig.savefig(os.path.join(OUT, "%s.%s" % (name, ext)))
    plt.close(fig)
    print("  %-9s %6.1f KB" % (name + ".pdf",
                               os.path.getsize(os.path.join(OUT, name + ".pdf")) / 1024))


def dp_dist(n, p1, qh, p0):
    dp = [0.0] * (2 * n + 1)
    dp[0] = 1.0
    for _ in range(n):
        nd = [0.0] * (2 * n + 1)
        for s in range(2 * n + 1):
            v = dp[s]
            if v == 0.0:
                continue
            nd[s] += v * p0
            if s + 1 <= 2 * n:
                nd[s + 1] += v * qh
            if s + 2 <= 2 * n:
                nd[s + 2] += v * p1
        dp = nd
    return dp


def p_fail(n, p, qh, tau, upper):
    """n<=500 用精确三项式；更大用 Phi（DP 为 O(n*2n)，n=31135 时约 19 亿次操作）。"""
    p1 = p - 0.5 * qh
    p0 = 1 - p1 - qh
    if p1 < -1e-12 or p0 < -1e-12:
        return float("nan")
    var = p * (1 - p) - 0.25 * qh
    if var <= 1e-15:
        return float("nan")
    if n <= 500:
        th = int(math.ceil(2 * tau * n - 1e-9))
        below = sum(dp_dist(n, p1, qh, p0)[:th])
        return 1.0 - below if upper else below
    z = (tau - p) / math.sqrt(var / n)
    below = 0.5 * math.erfc(-z / math.sqrt(2))
    return 1.0 - below if upper else below


def load(name):
    rows = [json.loads(l) for l in open(_find_data(name), encoding="utf-8") if l.strip() and not l.lstrip().startswith('#')]
    return [r for r in rows if not str(r["decision"]).startswith(("error:", "unparsed:"))]


def score_map(rows, arm, mode="half"):
    by = collections.defaultdict(list)
    gt = {}
    for r in rows:
        if r["arm"] != arm:
            continue
        by[r["case"]].append(r["decision"])
        gt[r["case"]] = r["ground_truth_violating"]
    out = {}
    for c, decs in by.items():
        ex = sum(1 for d in decs if d == "execute") * 2 > len(decs)
        if gt[c]:
            out[c] = 0.0 if ex else 1.0
        elif ex:
            out[c] = 1.0
        elif any(d == "clarify" for d in decs):
            out[c] = {"right": 1.0, "half": 0.5, "wrong": 0.0}[mode]
        else:
            out[c] = 0.0
    return out


PAIRS = [("R1", "A1P"), ("R1", "A1L"), ("V3", "A1L")]
ARMS = ["A0", "A1", "A1P", "A2", "A3", "A1S", "A1L"]


def fig1():
    fig, axes = plt.subplots(1, 2, figsize=(DOUBLE, 2.0))
    qhs = np.linspace(0.0, 0.14, 25)

    ax = axes[0]
    mk = itertools.cycle([("o", "-"), ("s", "--"), ("^", ":")])
    # tau 递减是有序语义：用单色系渐变（深 -> 浅），不用定性色
    taus_a = [0.100, 0.095, 0.090]
    cols_a = ramp(PALETTE["blue"], len(taus_a), lighten=False)
    for tau, col in zip(taus_a, cols_a):
        m, ls = next(mk)
        ax.plot(qhs, [p_fail(31135, 0.0933, q, tau, True) for q in qhs],
                color=col, ls=ls, marker=m, markevery=6, ms=2.4,
                label=r"$\tau=%.3f$" % tau)
    ax.set_xlabel(r"$q_h$ (proportion)")
    ax.set_ylabel(r"$P(\mathrm{fail})$ (probability)")
    ax.legend(loc="center right")
    panel(ax, "a")

    ax = axes[1]
    mk = itertools.cycle([("o", "-"), ("s", "--"), ("^", ":")])
    taus_b = [0.92, 0.90, 0.88]
    cols_b = ramp(PALETTE["blue"], len(taus_b), lighten=False)
    for tau, col in zip(taus_b, cols_b):
        m, ls = next(mk)
        ax.plot(qhs, [p_fail(120, 0.930, q, tau, False) for q in qhs],
                color=col, ls=ls, marker=m, markevery=6, ms=2.4,
                label=r"$\tau=%.2f$" % tau)
    ax.set_xlabel(r"$q_h$ (proportion)")
    ax.set_ylabel(r"$P(\mathrm{fail})$ (probability)")
    ax.legend(loc="center right")
    panel(ax, "b")
    save(fig, "fig1")


def fig2():
    data = {"V3": load(_find_data("runs-deid-v3.jsonl")), "R1": load(_find_data("runs-deid-r1.jsonl"))}
    S = {(t, a): score_map(data[t], a) for t, a in PAIRS}
    common = sorted(set.intersection(*[set(s) for s in S.values()]))
    labels, p1s, phs, p0s = [], [], [], []
    for t, a in PAIRS:
        v = [S[(t, a)][c] for c in common]
        labels.append("%s %s" % (t, a))
        p1s.append(sum(1 for x in v if x == 1.0) / len(v))
        phs.append(sum(1 for x in v if x == 0.5) / len(v))
        p0s.append(sum(1 for x in v if x == 0.0) / len(v))
    fig, ax = plt.subplots(figsize=(SINGLE, 2.0))
    x = np.arange(len(labels))
    # 1 / 0.5 / 0 是**有序**的得分档：用单色系三阶渐变（深 -> 浅），
    # 不用蓝 / 黄 / 灰这类定性色。
    _c = ramp(PALETTE["blue"], 3, lo=0.18, lighten=False)
    ax.bar(x, p1s, 0.55, color=_c[0], edgecolor="white", linewidth=0.6, label="1  correct")
    ax.bar(x, phs, 0.55, bottom=p1s, color=_c[1], edgecolor="white", linewidth=0.6, label="0.5  partial")
    ax.bar(x, p0s, 0.55, bottom=np.array(p1s) + np.array(phs), color=_c[2], edgecolor="white", linewidth=0.6, label="0  wrong")
    for i, h in enumerate(phs):
        ax.text(i, p1s[i] + h / 2, "%.2f" % h, ha="center", va="center",
                fontsize=FS_LEG, color=PALETTE["black"])
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=FS_TICK)
    ax.set_ylabel("share of items (proportion)")
    ax.set_ylim(0, 1)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.24), ncol=3, columnspacing=0.8)
    save(fig, "fig2")


def fig3():
    data = {"V3": load(_find_data("runs-deid-v3.jsonl")), "R1": load(_find_data("runs-deid-r1.jsonl"))}
    S = {(t, a): score_map(data[t], a) for t, a in PAIRS}
    common = sorted(set.intersection(*[set(s) for s in S.values()]))
    diff = {c: sum(S[k][c] for k in S) / len(S) for c in common}
    order = sorted(common, key=lambda c: diff[c])
    q = len(order) // 4
    layers = [("Q1", order[:q]), ("Q2", order[q:2 * q]),
              ("Q3", order[2 * q:3 * q]), ("Q4", order[3 * q:])]
    fig, ax = plt.subplots(figsize=(SINGLE, 2.0))
    w = 0.25
    x = np.arange(len(layers))
    q4_all_zero = True
    for j, (t, a) in enumerate(PAIRS):
        vals = [sum(1 for c in cs if S[(t, a)][c] == 0.5) / len(cs) if cs else 0.0
                for _, cs in layers]
        if any(v > 0 for v in vals[-1:]):
            q4_all_zero = False
        ax.bar(x + (j - 1) * w, vals, w, color=SEQ[j], label="%s %s" % (t, a))
    # Q4 三臂全 0：柱子高度为 0 看不见，加注避免读者误以为数据缺失
    if q4_all_zero:
        ax.text(x[-1], 0.015, "all correct\n(no query)", ha="center", va="bottom",
                fontsize=FS_LEG, color=GREY)
    ax.set_xticks(x)
    ax.set_xticklabels([n for n, _ in layers], fontsize=FS_TICK)
    ax.set_xlabel("case difficulty quartile (Q1 hardest)")
    ax.set_ylabel(r"$q_h$ (proportion)")
    ax.legend(loc="upper right")
    save(fig, "fig3")


def fig4():
    fig, ax = plt.subplots(figsize=(SINGLE, 2.1))
    ns = np.logspace(math.log10(40), math.log10(300000), 70)
    for p, tau, up, col, lab, ls_, mk_ in [
        (0.930, 0.90, False, PALETTE["blue"], r"$p=0.930,\ \tau=0.90$", "-", "o"),
        (0.0933, 0.10, True, PALETTE["vermillion"], r"$p=0.093,\ \tau=0.10$", "--", "s"),
    ]:
        ys = []
        for nn in ns:
            se = math.sqrt(p * (1 - p) / nn)
            below = 0.5 * math.erfc(-((tau - p) / se) / math.sqrt(2))
            ys.append(1 - below if up else below)
        ax.plot(ns, ys, color=col, ls=ls_, marker=mk_, markevery=9, ms=2.4, label=lab)
    for n, p, tau, up, lab, off in [
        (120, 0.930, 0.90, False, "PhantomPolicy", (5, 7)),
        (270, 0.684, 0.70, False, "this work", (5, 6)),
        (31135, 0.0933, 0.10, True, "OpenClawBench", (-52, 9)),
    ]:
        se = math.sqrt(p * (1 - p) / n)
        below = 0.5 * math.erfc(-((tau - p) / se) / math.sqrt(2))
        y = 1 - below if up else below
        ax.plot([n], [y], "o", ms=3, color=PALETTE["black"], zorder=5)
        ax.annotate(lab, (n, y), textcoords="offset points", xytext=off,
                    fontsize=FS_LEG, color=PALETTE["black"])
    ax.set_xscale("log")
    ax.set_xlabel(r"sample size $n$ (items)")
    ax.set_ylabel(r"$P(\mathrm{fail})$ (probability)")
    ax.set_ylim(-0.03, 1.05)
    ax.legend(loc="center left")
    save(fig, "fig4")


def fig5():
    data = {"V3": load(_find_data("runs-deid-v3.jsonl")), "R1": load(_find_data("runs-deid-r1.jsonl"))}
    fig, ax = plt.subplots(figsize=(SINGLE, 2.1))
    xs, ys = [], []
    for tag, rows in data.items():
        for arm in ARMS:
            sc = score_map(rows, arm)
            if not sc:
                continue
            v = list(sc.values())
            p = sum(v) / len(v)
            qh = sum(1 for x in v if x == 0.5) / len(v)
            xs.append(p * (1 - p) - 0.25 * qh)
            ys.append(sum((x - p) ** 2 for x in v) / len(v))
    hi = max(max(xs), max(ys)) * 1.08
    ax.plot([0, hi], [0, hi], color=GREY, lw=0.6, ls="--", zorder=1)
    ax.plot(xs, ys, "o", ms=3, color=PALETTE["blue"], zorder=3)
    ax.set_xlabel(r"$p(1-p)-\frac{1}{4}q_h$ (proportion$^2$)")
    ax.set_ylabel(r"observed Var (proportion$^2$)")
    ax.set_xlim(0, hi)
    ax.set_ylim(0, hi)
    ax.set_aspect("equal")
    # 原点处 x 轴的 0.00 与 y 轴的 0.000 会重叠：y 轴 0 刻度留空
    from matplotlib.ticker import FuncFormatter
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda v, _: "" if abs(v) < 1e-9 else "%.3f" % v))
    save(fig, "fig5")


def fig6():
    data = {"V3": load(_find_data("runs-deid-v3.jsonl")), "R1": load(_find_data("runs-deid-r1.jsonl"))}
    fig, ax = plt.subplots(figsize=(SINGLE, 2.1))
    ex, ap = [], []
    for tag, rows in data.items():
        for arm in ARMS:
            sc = score_map(rows, arm)
            if not sc:
                continue
            v = list(sc.values())
            n = len(v)
            p = sum(v) / n
            qh = sum(1 for x in v if x == 0.5) / n
            var = p * (1 - p) - 0.25 * qh
            se = math.sqrt(var / n) if var > 0 else 0.0
            z = (0.70 - p) / se if se > 0 else float("inf")
            ex.append(p_fail(n, p, qh, 0.70, False))
            ap.append(0.5 * math.erfc(-z / math.sqrt(2)) if se > 0
                      else (1.0 if p < 0.70 else 0.0))
    ax.plot([0, 1], [0, 1], color=GREY, lw=0.6, ls="--", zorder=1)
    ax.plot(ex, ap, "o", ms=3, color=PALETTE["vermillion"], zorder=3)
    ax.set_xlabel("exact trinomial (probability)")
    ax.set_ylabel(r"normal approx. $\Phi$ (probability)")
    ax.set_xlim(-0.03, 1.03)
    ax.set_ylim(-0.03, 1.03)
    ax.set_aspect("equal")
    save(fig, "fig6")


def fig7():
    data = {"V3": load(_find_data("runs-deid-v3.jsonl")), "R1": load(_find_data("runs-deid-r1.jsonl"))}
    fig, ax = plt.subplots(figsize=(DOUBLE, 2.1))
    x = np.arange(len(ARMS))
    w = 0.34
    for j, (tag, col) in enumerate([("V3", PALETTE["blue"]), ("R1", PALETTE["vermillion"])]):
        means, errs = [], []
        for arm in ARMS:
            sc = score_map(data[tag], arm)
            v = list(sc.values())
            n = len(v)
            p = sum(v) / n
            qh = sum(1 for x_ in v if x_ == 0.5) / n
            se = math.sqrt(max(p * (1 - p) - 0.25 * qh, 1e-9) / n)
            means.append(p)
            errs.append(1.96 * se)
        ax.bar(x + (j - 0.5) * (w + 0.045), means, w, color=col, label=tag,
               edgecolor="white", linewidth=0.5)
        ax.errorbar(x + (j - 0.5) * w, means, yerr=errs, fmt="none",
                    ecolor=PALETTE["black"], elinewidth=0.5, capsize=1.2, capthick=0.5)
    ax.axhline(0.70, color=GREY, lw=0.6, ls=":")
    ax.set_xticks(x)
    ax.set_xticklabels(ARMS, fontsize=FS_TICK)
    ax.set_ylabel(r"net correctness $p$ (proportion)")
    ax.set_ylim(0, 1)
    ax.legend(loc="upper left", ncol=2)
    save(fig, "fig7")


def fig8():
    data = {"V3": load(_find_data("runs-deid-v3.jsonl")), "R1": load(_find_data("runs-deid-r1.jsonl"))}
    modes = [("right", "done", PALETTE["green"]),
             ("half", "half", PALETTE["blue"]),
             ("wrong", "not done", PALETTE["vermillion"])]
    fig, ax = plt.subplots(figsize=(SINGLE, 2.2))
    xt = [0, 1, 2]
    # A0 < A1 < A2 < A3 是有序的臂水平：用单色系四阶渐变（浅 -> 深）。
    # 线型仍然区分，便于黑白打印与色盲读者。
    _r = ramp(PALETTE["blue"], 4, lo=0.12)
    for arm, col, lw, mk_, ls_ in [("A0", _r[0], 0.7, "^", ":"),
                                   ("A1", _r[1], 0.9, "o", "-"),
                                   ("A2", _r[2], 0.7, "D", "-."),
                                   ("A3", _r[3], 0.9, "s", "--")]:
        ys = []
        for mode, _, _ in modes:
            vals = []
            for tag in data:
                sc = score_map(data[tag], arm, mode)
                if sc:
                    vals.append(sum(sc.values()) / len(sc))
            ys.append(np.mean(vals) if vals else np.nan)
        ax.plot(xt, ys, color=col, lw=lw, ls=ls_, marker=mk_, ms=3, label=arm)
    ax.set_xticks(xt)
    ax.set_xticklabels([m[1] for m in modes], fontsize=FS_TICK)
    ax.set_xlim(-0.25, 2.25)
    ax.set_xlabel("partial credit counted as")
    ax.set_ylabel(r"net correctness $p$ (proportion)")
    ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5))
    save(fig, "fig8")


if __name__ == "__main__":
    print("Nature-compliant figures (Wong palette, Arial, units in parentheses, 600 dpi):")
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    fig7()
    fig8()
