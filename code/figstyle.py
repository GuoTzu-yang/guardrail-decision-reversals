# -*- coding: utf-8 -*-
"""figstyle.py —— Nature 图的统一样式（fig9 / fig10 用）。

本模块与 `figures.py`（fig1–fig8 用）**保持同一套标准**：
尺寸、字号、配色、线宽全部对齐 `figures.py` 的常量，避免同一篇论文出现两套图风。

依据 Nature 官方 figure specification
（research-figure-guide.nature.com/figures/preparing-figures-our-specifications/）：

  We require
    - 必须有轴线和刻度线
    - 轴标签带单位，形如 Data (unit)
    - 色盲友好配色（Wong 2011 / Okabe-Ito）
    - 文字最小 5 pt
    - 标准无衬线字体（Arial / Helvetica）

  We avoid
    - 背景网格线            → 不用 ax.grid，也不用装饰性底纹
    - 多余图标与装饰元素
    - 投影
    - 图案填充              → 用实色，不用 hatch
    - 文字压在杂乱背景上
    - 文字重叠
    - 彩色文字              → 标记用颜色，文字一律黑色

  Text
    - 正文 5–7 pt；分面板标签 8 pt 粗体、直立、小写 a/b/c

  Exporting
    - 优先 pdf / eps，文字保留为矢量
    - **Matplotlib 必须设 pdf.fonttype=42**，否则默认 Type 3 字体 TeX 读不了
      （此前 xelatex 报 "Unable to load picture or PDF file" 正是此因）
    - RGB 色彩空间

与 figures.py 的对应关系（数值完全相同）：
    PALETTE  ↔ figures.PALETTE（Wong 2001 的 8 色，原值）
    SINGLE   ↔ figures.SINGLE = 3.50 英寸（89 mm，Nature 单栏）
    DOUBLE   ↔ figures.DOUBLE = 7.20 英寸（183 mm，Nature 双栏）
    FS       ↔ figures.FS      = 6.5
    FS_TICK  ↔ figures.FS_TICK = 6.0
    FS_LEG   ↔ figures.FS_LEG  = 5.8
    FS_PANEL ↔ figures.FS_PANEL= 8.0
"""
# 固定 PDF 的 /CreationDate，使同一份数据两次出图字节一致。
# 不设这个，PDF 里会写生成时刻，sha256 每次都不同（实测差 4 字节）。
import os as _os
_os.environ.setdefault("SOURCE_DATE_EPOCH", "1796601600")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Wong, B. Points of view: Color blindness. Nature Methods 8, 441 (2011).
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
C = {
    "blue": PALETTE["blue"],
    "orange": PALETTE["orange"],
    "green": PALETTE["green"],
    "red": PALETTE["vermillion"],
    "purple": PALETTE["purple"],
    "sky": PALETTE["skyblue"],
    "yellow": PALETTE["yellow"],
    "black": PALETTE["black"],
    "grey": "#595959",
    "lightgrey": "#BBBBBB",
}

SINGLE = 3.50   # 89 mm
DOUBLE = 7.20   # 183 mm
FS = 6.5
FS_TICK = 6.0
FS_LEG = 5.8
FS_PANEL = 8.0


def setup():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": FS,
        "mathtext.fontset": "dejavusans",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "axes.linewidth": 0.6,
        "axes.labelsize": FS,
        "axes.labelpad": 2.2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.minor.width": 0.5,
        "ytick.minor.width": 0.5,
        "xtick.major.size": 2.4,
        "ytick.major.size": 2.4,
        "xtick.minor.size": 1.3,
        "ytick.minor.size": 1.3,
        "xtick.labelsize": FS_TICK,
        "ytick.labelsize": FS_TICK,
        "legend.frameon": False,
        "legend.fontsize": FS_LEG,
        "legend.handletextpad": 0.4,
        "legend.labelspacing": 0.25,
        "legend.borderpad": 0.0,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
        "figure.dpi": 150,
        "lines.linewidth": 0.8,
        "lines.markersize": 3.0,
    })


def save(fig, path):
    import os
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fig.savefig(path)
    return path


def panel_label(ax, s, x=-0.18, y=1.06):
    """8 pt 粗体直立小写分面板标签，按 Nature 规范。"""
    ax.text(x, y, s, transform=ax.transAxes, fontsize=FS_PANEL,
            fontweight="bold", va="bottom", ha="left", color=PALETTE["black"])


def thin_errorbar(ax, x, y, yerr=None, xerr=None, **kw):
    """统一的细误差棒：0.6pt 线宽、2pt 帽宽。"""
    kw.setdefault("elinewidth", 0.6)
    kw.setdefault("capsize", 2.0)
    kw.setdefault("capthick", 0.6)
    kw.setdefault("lw", 0.0)
    return ax.errorbar(x, y, yerr=yerr, xerr=xerr, **kw)
