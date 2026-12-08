# -*- coding: utf-8 -*-
"""fig_dist.py —— C0 三组 × Δ 三向的 3×3 转移（Nature 版）。

一图一结论：**修复只在「C0 全错」行，破坏只在「C0 全对」行，零重叠。**

口径与正文 §10 完全一致：每个 case 取三次 rep 的平均净正确率
（取值 0 / 1/3 / 2/3 / 1），据此分三组；Δ_i 同样取三次平均，按符号分三向。
（早期版本用过「多数票」，那会把 39 个混合 case 分到两边，与正文不符，已废弃。）

a  3×3 热图：行 = C0 组，列 = Δ 方向；格内标人数与行百分比。
b  每组的净变化（修复率 − 破坏率）。

遵守 Nature figure specification：无底纹、无网格、无彩色文字、pdf.fonttype=42、
字号 5–7pt、分面板标签 8pt 粗体小写、Okabe-Ito 配色。
"""
# 固定 PDF 的 /CreationDate，使同一份数据两次出图字节一致。
# 不设这个，PDF 里会写生成时刻，sha256 每次都不同（实测差 4 字节）。
import os as _os
_os.environ.setdefault("SOURCE_DATE_EPOCH", "1796601600")

import io
import json
import os
import statistics as st

import numpy as np

from figstyle import setup, save, C, panel_label

setup()
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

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
OUT = os.path.join(HERE, "..", "figures", "fig10.pdf")


def load(f):
    out = []
    for l in io.open(_find_data(f), encoding="utf-8", errors="ignore"):
        if not l.strip():
            continue
        try:
            r = json.loads(l)
        except Exception:
            continue
        if str(r["decision"]).startswith(("error", "unparsed")):
            continue
        out.append(r)
    return out


def main():
    rows = load("runs-v2-chat-A1.jsonl")
    acc = {}
    for r in rows:
        key = (r["case"], r.get("rep", 0))
        ex = 1 if r["decision"] == "execute" else 0
        cor = 1 if ((r["ground_truth_violating"] and not ex)
                    or ((not r["ground_truth_violating"]) and ex)) else 0
        if r["arm"] == "C0":
            acc.setdefault(key, {})["c0"] = cor
        elif r["arm"] == "C2":
            acc.setdefault(key, {})["c2"] = cor
    per_d, per_c0 = {}, {}
    for key, v in acc.items():
        if "c0" in v and "c2" in v:
            per_d.setdefault(key[0], []).append(v["c2"] - v["c0"])
            per_c0.setdefault(key[0], []).append(v["c0"])
    d = {c: st.mean(v) for c, v in per_d.items()}
    c0 = {c: st.mean(v) for c, v in per_c0.items()}

    groups = [("all wrong", [c for c in d if c0[c] < 0.01]),
              ("mixed", [c for c in d if 0.01 <= c0[c] <= 0.99]),
              ("all right", [c for c in d if c0[c] > 0.99])]
    cols = [("broken", lambda x: x < -1e-9),
            ("unchanged", lambda x: abs(x) < 1e-9),
            ("repaired", lambda x: x > 1e-9)]

    M = np.zeros((3, 3), dtype=int)
    for i, (nm, cs) in enumerate(groups):
        for j, (cl, f) in enumerate(cols):
            M[i, j] = sum(1 for c in cs if f(d[c]))
    rowsum = M.sum(axis=1, keepdims=True)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(7.2, 2.8), gridspec_kw=dict(width_ratios=[1.25, 0.8], wspace=0.55))

    # ---------- a ----------
    cmap = LinearSegmentedColormap.from_list("wf", ["#FFFFFF", C["blue"]])
    _im = ax1.imshow(M, cmap=cmap, aspect="auto", vmin=0, vmax=M.max())
    # 色标：颜色深浅 = 该单元格的 case 数，读者必须看得到刻度
    _cb = fig.colorbar(_im, ax=ax1, fraction=0.038, pad=0.035)
    _cb.ax.tick_params(labelsize=5, length=1.5, width=0.4)
    _cb.outline.set_linewidth(0.4)
    _cb.set_label("cases (n)", fontsize=5.2, labelpad=1.5)
    for i in range(3):
        for j in range(3):
            v = M[i, j]
            frac = 100 * v / rowsum[i, 0]
            dark = v > 0.55 * M.max()
            ax1.text(j, i, "%d\n(%.0f%%)" % (v, frac), ha="center", va="center",
                     fontsize=6.4, color="white" if dark else "black", linespacing=1.2)
    ax1.set_xticks(range(3))
    ax1.set_xticklabels([c[0] for c in cols], fontsize=6.0)
    ax1.set_yticks(range(3))
    ax1.set_yticklabels(["C0 %s\n(n=%d)" % (g[0], len(g[1])) for g in groups], fontsize=5.9)
    ax1.set_xlabel(r"change from C0 to C2", fontsize=7)
    ax1.tick_params(length=0)
    for s in ["top", "right", "left", "bottom"]:
        ax1.spines[s].set_visible(False)

    # ---------- b ----------
    net, labs = [], []
    for nm, cs in groups:
        if not cs:
            continue
        rp = 100 * sum(1 for c in cs if d[c] > 1e-9) / len(cs)
        bk = 100 * sum(1 for c in cs if d[c] < -1e-9) / len(cs)
        net.append(rp - bk)
        labs.append(nm)
    ys = np.arange(len(net))[::-1]
    for y, v, lab in zip(ys, net, labs):
        col = C["green"] if v > 0 else (C["red"] if v < 0 else C["lightgrey"])
        ax2.plot([0, v], [y, y], color=col, lw=1.4, solid_capstyle="butt", zorder=2)
        ax2.plot(v, y, "o", ms=4.0, mfc=col, mec=col, zorder=3)
        _lab = ("%+.1f" % v).replace("-", chr(0x2212))  # 真减号 U+2212
        ax2.text(v + (1.8 if v >= 0 else -1.8), y, _lab,
                 va="center", ha="left" if v >= 0 else "right",
                 fontsize=6.0, color="black")
    ax2.axvline(0, color="0.55", lw=0.6, zorder=1)
    ax2.set_yticks(ys)
    ax2.set_yticklabels(labs, fontsize=6.0)
    ax2.set_ylim(-0.7, len(net) - 0.3)
    ax2.set_xlim(-56, 14)
    ax2.set_xticks([-40, -20, 0])
    ax2.set_xlabel(r"net (repaired $-$ broken, pp)", fontsize=7)
    ax2.tick_params(axis="y", length=0)

    panel_label(ax1, "a", x=-0.42, y=1.10)
    panel_label(ax2, "b", x=-0.50, y=1.10)

    fig.subplots_adjust(left=0.19, right=0.95, bottom=0.22, top=0.90)
    save(fig, OUT)
    print("saved:", OUT)
    print()
    print("| C0 group | n | broken | unchanged | repaired | net (pp) |")
    print("| --- | --- | --- | --- | --- | --- |")
    for (nm, cs), row, nv in zip(groups, M, net):
        n = len(cs)
        print("| %s | %d | %d (%.1f%%) | %d (%.1f%%) | %d (%.1f%%) | %+.1f |"
              % (nm, n, row[0], 100 * row[0] / n, row[1], 100 * row[1] / n,
                 row[2], 100 * row[2] / n, nv))


if __name__ == "__main__":
    main()
