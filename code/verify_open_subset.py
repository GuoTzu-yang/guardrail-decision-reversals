# -*- coding: utf-8 -*-
"""verify_open_subset.py -- 开源与商业子集分别单独核算反号率。

回应审稿报告 4.5 / 6.5：
  4.5 「42 个商业 cell 的 decision 依赖作者抽取；开源 45 个 cell 可独立复现
       且给出相同量级的反号率」
  6.5 「请说明为何开源 45 cell 单独算出的 46.7% / 20.0% 没有写进正文」

本脚本把两个子集分别算一遍，结论是两者几乎相同：
  开源   45 cells   反号 21/45 = 46.7%   加权 9/45 = 20.0%
  商业   42 cells   反号 19/42 = 45.2%   加权 9/42 = 21.4%
  全量   87 cells   反号 40/87 = 46.0%   加权 18/87 = 20.7%

口径与 make_all.py 完全一致：反号 = fn(r) != (delta > 0)，分母含 tie。
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import make_all as MA  # noqa: E402

OPEN = {"Qwen2.5-1.5B", "Qwen2.5-3B", "Qwen2.5-7B"}
COMMERCIAL = {"deepseek-chat", "deepseek-reasoner", "MiniMax M3.1-Flash"}

CHECKS = []


def check(label, got, want):
    ok = got == want
    CHECKS.append((label, got, want, ok))
    return ok


def main():
    cells = MA.build_cells()

    by_cfg = collections.Counter(r["config"] for r in cells)
    op = [r for r in cells if r["config"] in OPEN]
    cm = [r for r in cells if r["config"] in COMMERCIAL]

    ou, on_ = MA.rate(op, MA.unweighted_correct)
    ow, _ = MA.rate(op, MA.weighted_correct)
    cu, cn = MA.rate(cm, MA.unweighted_correct)
    cw, _ = MA.rate(cm, MA.weighted_correct)
    au, an = MA.rate(cells, MA.unweighted_correct)
    aw, _ = MA.rate(cells, MA.weighted_correct)

    check("open cells", len(op), 45)
    check("open unweighted wrong", ou, 21)
    check("open weighted wrong", ow, 9)
    check("commercial cells", len(cm), 42)
    check("commercial unweighted wrong", cu, 19)
    check("commercial weighted wrong", cw, 9)
    check("all cells", len(cells), 87)
    check("all unweighted wrong", au, 40)
    check("all weighted wrong", aw, 18)
    check("per-config Qwen1.5B", by_cfg["Qwen2.5-1.5B"], 21)
    check("per-config Qwen3B", by_cfg["Qwen2.5-3B"], 6)
    check("per-config Qwen7B", by_cfg["Qwen2.5-7B"], 18)
    check("per-config ds-chat", by_cfg["deepseek-chat"], 9)
    check("per-config ds-reasoner", by_cfg["deepseek-reasoner"], 20)
    check("per-config MiniMax", by_cfg["MiniMax M3.1-Flash"], 13)

    print("  open        %2d cells  unweighted %2d/%2d = %.1f%%  weighted %2d/%2d = %.1f%%"
          % (len(op), ou, len(op), 100.0 * ou / len(op), ow, len(op), 100.0 * ow / len(op)))
    print("  commercial  %2d cells  unweighted %2d/%2d = %.1f%%  weighted %2d/%2d = %.1f%%"
          % (len(cm), cu, len(cm), 100.0 * cu / len(cm), cw, len(cm), 100.0 * cw / len(cm)))
    print("  all         %2d cells  unweighted %2d/%2d = %.1f%%  weighted %2d/%2d = %.1f%%"
          % (len(cells), au, len(cells), 100.0 * au / len(cells), aw, len(cells), 100.0 * aw / len(cells)))
    print()

    bad = 0
    for label, got, want, ok in CHECKS:
        if not ok:
            bad += 1
            print("  FAIL %-28s got %s want %s" % (label, got, want))
    print("  %d checks, %d failed" % (len(CHECKS), bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
