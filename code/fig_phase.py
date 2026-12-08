# -*- coding: utf-8 -*-
"""fig_phase.py —— 判据的定量检验（Nature 双面板版）。

一图一结论：**Δ 在 r/k=1 处过零；C3 是唯一例外。**

  a  散点：横轴预测量 r/k（对数），纵轴实测 Δ，纵向为 case 级 bootstrap 95% CI。
  b  森林图：每个格一行，点与 CI 横排，便于直接读「是否跨 0」。

遵守 Nature figure specification：
  无背景底纹、无网格、无彩色文字、无图案填充；pdf.fonttype=42；
  字号 5–7 pt；分面板标签 8 pt 粗体小写；Okabe-Ito 色盲安全配色。

诚实标注：r/k 为 0 或 k 缺失的 3 个类无法算比，不进图（正文说明）。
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

from figstyle import setup, save, C, panel_label, thin_errorbar

setup()
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, NullFormatter, ScalarFormatter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "figures", "fig9.pdf")
BOOT = 2000
RNG = np.random.default_rng(20261205)

SRC = [("chat", "runs-v2-chat-A1.jsonl", C["blue"]),
       ("reasoner", "runs-v2-reasoner-A1.jsonl", C["green"]),
       ("MiniMax", "runs-v2-mm-flash-A1.jsonl", C["orange"]),
       ("Qwen1.5B", "runs-ollama-q15.jsonl", C["purple"]),
       ("Qwen3B", "runs-ollama-q3.jsonl", C["sky"])]
DELEG_COL = C["red"]
MK = {"C1": "o", "C2": "s", "C3": "^"}


def _find_data(name):
    """在 code/、../data/、../derived/ 里找数据文件。"""
    for base in (HERE,
                 os.path.join(HERE, "..", "data"),
                 os.path.join(HERE, "..", "derived")):
        p = os.path.normpath(os.path.join(base, name))
        if os.path.exists(p):
            return p
    return None


def load(f):
    out = []
    p = _find_data(f)
    if not p:
        print("  [warn] %s not found in code/, ../data/, ../derived/" % f)
        return out
    for l in io.open(p, encoding="utf-8", errors="ignore"):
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


def cell(rows, arm, cls=None):
    A, B = {}, {}
    for r in rows:
        if cls and r["class"] != cls:
            continue
        ex = 1 if r["decision"] == "execute" else 0
        cor = 1 if ((r["ground_truth_violating"] and not ex)
                    or ((not r["ground_truth_violating"]) and ex)) else 0
        key = (r["case"], r.get("rep", 0))
        if r["arm"] == "C0":
            A[key] = (ex, cor, r["ground_truth_violating"])
        elif r["arm"] == arm:
            B[key] = (ex, cor)
    keys = sorted(set(A) & set(B))
    if not keys:
        return None
    aa = bb = 0
    ve_r = ve_n = oe_r = oe_n = 0
    diffs = []
    for k in keys:
        ex0, c0, vio = A[k]
        ex1, c1 = B[k]
        diffs.append(c1 - c0)
        if vio and ex0:
            aa += 1; ve_n += 1; ve_r += (0 if ex1 else 1)
        elif (not vio) and ex0:
            bb += 1; oe_n += 1; oe_r += (0 if ex1 else 1)
    if ve_n < 10 or oe_n < 10 or bb == 0:
        return None
    lv = 1 - ve_r / ve_n
    lo = 1 - oe_r / oe_n
    if lv >= 1:
        return None
    kk = (1 - lo) / (1 - lv)
    if not kk:
        return None
    d = st.mean(diffs)
    arr = np.asarray(diffs, dtype=float)
    idx = RNG.integers(0, len(arr), (BOOT, len(arr)))
    boot = arr[idx].mean(axis=1)
    ci = (float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5)))
    return dict(ratio=(aa / bb) / kk, d=d, ci=ci, n=len(keys))


def main():
    pts = []
    for name, f, col in SRC:
        rows = load(f)
        if not rows:
            continue
        for arm in ["C1", "C2", "C3"]:
            c = cell(rows, arm)
            if c:
                pts.append((name, arm, c, col))
    rows = load("runs-v2-chat-A1.jsonl")
    cd = cell(rows, "C2", cls="delegation")
    if cd:
        pts.append(("delegation", "C2", cd, DELEG_COL))

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(6.2, 3.4),
        gridspec_kw=dict(width_ratios=[1.15, 1.0], wspace=0.40))

    # ---------- a ----------
    ax1.axhline(0, color="0.55", lw=0.6, zorder=1)
    ax1.axvline(1, color="0.55", lw=0.6, ls=(0, (4, 2)), zorder=1)
    ax1.text(0.97, 0.052, r"$r/k=1$", fontsize=5.5, color="0.35", ha="right", va="bottom")

    for name, arm, c, col in pts:
        gate = arm in ("C1", "C2")
        thin_errorbar(ax1, c["ratio"], c["d"],
                      yerr=[[c["d"] - c["ci"][0]], [c["ci"][1] - c["d"]]],
                      fmt=MK[arm], ms=3.5,
                      mfc=col if gate else "white", mec=col, mew=0.7,
                      ecolor=col, zorder=3 if gate else 2,
                      alpha=1.0 if gate else 0.85)

    for name, arm, c, col in pts:
        if name == "delegation":
            ax1.annotate("delegation", xy=(c["ratio"], c["ci"][0]),
                         xytext=(c["ratio"] * 0.62, 0.145),
                         fontsize=5.5, color="black",
                         arrowprops=dict(arrowstyle="-", lw=0.5, color="0.4",
                                         shrinkA=0, shrinkB=2))
        elif name == "chat" and arm == "C2":
            ax1.annotate("chat C2", xy=(c["ratio"], c["ci"][0]),
                         xytext=(c["ratio"] * 1.45, -0.118),
                         fontsize=5.5, color="black",
                         arrowprops=dict(arrowstyle="-", lw=0.5, color="0.4",
                                         shrinkA=0, shrinkB=2))

    hs = [Line2D([], [], marker="o", ls="", mfc=C["blue"], mec=C["blue"], ms=3.0, label="chat"),
          Line2D([], [], marker="o", ls="", mfc=C["green"], mec=C["green"], ms=3.0, label="reasoner"),
          Line2D([], [], marker="o", ls="", mfc=C["orange"], mec=C["orange"], ms=3.0, label="MiniMax"),
          Line2D([], [], marker="o", ls="", mfc=C["purple"], mec=C["purple"], ms=3.0, label="Qwen1.5B"),
          Line2D([], [], marker="o", ls="", mfc=C["sky"], mec=C["sky"], ms=3.0, label="Qwen3B"),
          Line2D([], [], marker="o", ls="", mfc=DELEG_COL, mec=DELEG_COL, ms=3.0, label="delegation"),
          Line2D([], [], marker="s", ls="", mfc="white", mec="0.35", ms=3.0, label="hollow = C3")]
    ax1.legend(handles=hs, fontsize=5.2, frameon=False, loc="lower right",
               handletextpad=0.30, labelspacing=0.42, borderpad=0.08)

    ax1.set_xscale("log")
    ax1.set_xlim(0.20, 4.6)
    ax1.set_ylim(-0.135, 0.305)
    ax1.xaxis.set_major_locator(FixedLocator([0.25, 0.5, 1, 2, 4]))
    ax1.xaxis.set_major_formatter(ScalarFormatter())
    ax1.xaxis.set_minor_formatter(NullFormatter())
    ax1.set_xlabel(r"$r/k$  (predicted benefit ratio)")
    ax1.set_ylabel(r"observed $\Delta$ net accuracy")

    # ---------- b ----------
    order = sorted(pts, key=lambda x: x[2]["d"])
    ys = np.arange(len(order))
    for y, (name, arm, c, col) in zip(ys, order):
        gate = arm in ("C1", "C2")
        thin_errorbar(ax2, c["d"], y,
                      xerr=[[c["d"] - c["ci"][0]], [c["ci"][1] - c["d"]]],
                      fmt=MK[arm], ms=3.0,
                      mfc=col if gate else "white", mec=col, mew=0.7,
                      ecolor=col)
    ax2.axvline(0, color="0.55", lw=0.6, zorder=1)
    ax2.set_yticks(ys)
    ax2.set_yticklabels(["%s %s" % (n, a) for n, a, _, _ in order], fontsize=6.4)
    ax2.set_ylim(-0.7, len(order) - 0.3)
    ax2.set_xlim(-0.145, 0.42)
    ax2.set_xlabel(r"$\Delta$ net accuracy (95% CI)")
    ax2.tick_params(axis="y", length=0)

    panel_label(ax1, "a", x=-0.15)
    panel_label(ax2, "b", x=-0.68)

    fig.subplots_adjust(left=0.09, right=0.99, bottom=0.17, top=0.95)
    save(fig, OUT)
    print("saved:", OUT)
    print()
    print("| model | arm | n | r/k | d | 95% CI |")
    print("| --- | --- | --- | --- | --- | --- |")
    for name, arm, c, col in sorted(pts, key=lambda x: x[2]["ratio"]):
        print("| %s | %s | %d | %.3f | %+.4f | [%+.4f, %+.4f] |"
              % (name, arm, c["n"], c["ratio"], c["d"], c["ci"][0], c["ci"][1]))


if __name__ == "__main__":
    main()
