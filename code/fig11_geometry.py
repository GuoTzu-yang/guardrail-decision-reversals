# -*- coding: utf-8 -*-
"""fig11_geometry.py —— 门禁相图：Δ = C·(r−k) 的几何结构。

两个面板：
  (a) (r−k, Δ)：点按配置着色，显示「判据边界 r=k 处 Δ=0」
  (b) 相图：横轴 r−k（带符号）、纵轴 log C，灰线是 Δ = C(r−k) 的等值线

遵守 Nature figure specification（同 figstyle）。
"""
# 固定 PDF 的 /CreationDate，使同一份数据两次出图字节一致。
# 不设这个，PDF 里会写生成时刻，sha256 每次都不同（实测差 4 字节）。
import os as _os
_os.environ.setdefault("SOURCE_DATE_EPOCH", "1796601600")

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from figstyle import setup, save, C, panel_label

setup()
import matplotlib.pyplot as plt

sys.path.insert(0, HERE)
import phase_geometry as PG

OUT = os.path.join(HERE, "..", "figures", "fig11.pdf")

LABEL = {
    "Qwen2.5-1.5B": "Qwen1.5B",
    "Qwen2.5-3B": "Qwen3B",
    "Qwen2.5-7B": "Qwen7B",
    "deepseek-chat": "chat",
    "deepseek-reasoner": "reasoner",
    "MiniMax M3.1-Flash": "MiniMax",
}
COL = {
    "Qwen2.5-1.5B": C["purple"],
    "Qwen2.5-3B": C["sky"],
    "Qwen2.5-7B": C["green"],
    "deepseek-chat": C["blue"],
    "deepseek-reasoner": C["orange"],
    "MiniMax M3.1-Flash": C["red"],
}
MK = {"C1": "o", "C2": "s", "C3": "^"}


def gather():
    pts = []
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        for arm in PG.ARMS:
            p = PG.point(rows, arm)
            if p:
                pts.append((name, arm, p))
    return pts


def main():
    pts = gather()
    if not pts:
        print("没有数据")
        return

    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.55))

    # ---------- (a) ----------
    ax = axes[0]
    for name in COL:
        sel = [(a, p) for n, a, p in pts if n == name]
        if not sel:
            continue
        # 按条件顺序（C1→C2→C3）连虚线，显示「同一配置的条件轨迹」
        order = {"C1": 0, "C2": 1, "C3": 2}
        sel = sorted(sel, key=lambda x: order.get(x[0], 9))
        xs = [p["r"] - p["k"] for _, p in sel]
        ys = [p["delta"] for _, p in sel]
        ax.plot(xs, ys, ls=(0, (2, 1.5)), color=COL[name], lw=0.75,
                alpha=0.6, zorder=2)
        ax.scatter(xs, ys, s=28, facecolor=COL[name], edgecolor="white",
                   linewidth=0.5, zorder=3, label=LABEL[name])
    ax.axhline(0, color="0.35", lw=0.8, zorder=1)
    ax.axvline(0, color="0.35", lw=0.8, ls=":", zorder=1)
    ax.text(0.10, -0.002, r"criterion $r=k$", fontsize=6.0, color="0.35", va="top", ha="left")
    ax.set_xlabel(r"$r-k$")
    ax.set_ylabel(r"$\Delta$ (net acc.)")
    panel_label(ax, "a")
    ax.set_xlim(-4.3, 0.7)
    h, l = ax.get_legend_handles_labels()
    _leg1 = ax.legend(h, l, loc="upper left", fontsize=6.0, frameon=False,
                      handletextpad=0.3, borderpad=0.15, labelspacing=0.2, ncol=2)
    ax.add_artist(_leg1)

    # ---------- (b) ----------
    ax = axes[1]
    xs = np.linspace(-4.2, 0.5, 400)
    ys = np.logspace(-2.4, -0.4, 400)
    X, Y = np.meshgrid(xs, ys)
    Z = Y * X
    levels = [-0.08, -0.06, -0.04, -0.02, 0.00, 0.01]
    cs = ax.contour(X, Y, Z, levels=levels, colors="0.65", linewidths=0.65, zorder=1)
    ax.clabel(cs, fmt="%g", fontsize=6.0, inline=True, inline_spacing=1.8)
    for name in COL:
        for a, p in [(a, p) for n, a, p in pts if n == name]:
            ax.scatter(p["r"] - p["k"], p["C"], s=30, marker=MK.get(a, "o"),
                       facecolor=COL[name], edgecolor="white", linewidth=0.5, zorder=3)
    ax.set_yscale("log")
    ax.set_xlabel(r"$r-k$")
    ax.set_ylabel(r"$C=\frac{b}{N}(1-\lambda_v)$")
    panel_label(ax, "b")
    ax.set_xlim(-4.3, 0.7)

    fig.tight_layout(pad=0.3, w_pad=0.9)
    save(fig, OUT)
    print("saved:", OUT)
    print("  %d 个点" % len(pts))


if __name__ == "__main__":
    main()
