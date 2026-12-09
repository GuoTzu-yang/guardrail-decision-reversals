# -*- coding: utf-8 -*-
"""verify_rescue.py -- 回应审稿报告 6.1 / 4.1：26 个「救回」与 4 个「弄坏」cell。

审稿报告 §4.1 要求把 base-rate 加权的贡献拆细，不要笼统说「加权把错误从 46%
压到 20.7%」。本脚本给出拆分：

  救回（非加权判错、加权判对）  26 个
      纯 base-rate（c = d = 0）  18 个
      靠 c - d 项                 8 个
      两者重叠                    0 个
  弄坏（非加权判对、加权判错）   4 个，全部 c != d

另外两条交叉检验：
  加权式的 18 个错误全部落在 c != d 的 cell；
  48 个 c = d = 0 的 cell 里加权式零错误。

注：审稿报告写的是「18 靠纯 base-rate、7 靠 c - d、1 个重叠」，18 + 7 - 1 = 24，
不等于 26。本脚本的核算给出 18 + 8 = 26、无重叠。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import make_all as MA  # noqa: E402

CHECKS = []


def check(label, got, want):
    ok = got == want
    CHECKS.append((label, got, want, ok))


def main():
    cells = MA.build_cells()
    check("cells", len(cells), 87)

    rescued, broken = [], []
    for r in cells:
        dp = MA.delta_positive(r)
        u_wrong = MA.unweighted_correct(r) != dp
        w_wrong = MA.weighted_correct(r) != dp
        if u_wrong and not w_wrong:
            rescued.append(r)
        elif (not u_wrong) and w_wrong:
            broken.append(r)

    def cdzero(r):
        return r["c"] == 0 and r["d"] == 0

    res_base = [r for r in rescued if cdzero(r)]
    res_cd = [r for r in rescued if not cdzero(r)]
    brk_cd = [r for r in broken if not cdzero(r)]
    brk_base = [r for r in broken if cdzero(r)]

    cd_cells = [r for r in cells if cdzero(r)]
    w_err = [r for r in cells if MA.weighted_correct(r) != MA.delta_positive(r)]

    check("rescued total", len(rescued), 26)
    check("rescued pure base-rate", len(res_base), 18)
    check("rescued via c-d", len(res_cd), 8)
    check("rescued overlap", len(rescued) - (len(res_base) + len(res_cd)), 0)
    check("broken total", len(broken), 4)
    check("broken all c!=d", len(brk_cd), 4)
    check("broken none c=d=0", len(brk_base), 0)
    check("c=d=0 cells", len(cd_cells), 48)
    check("weighted errors total", len(w_err), 18)
    check("weighted errors all c!=d", sum(1 for r in w_err if not cdzero(r)), 18)
    check("weighted errors in c=d=0", sum(1 for r in w_err if cdzero(r)), 0)
    check("rescued + broken", len(rescued) + len(broken), 30)

    print("  rescued (unweighted wrong, weighted right) : %d" % len(rescued))
    print("    of which c=d=0 pure base-rate           : %d" % len(res_base))
    print("    of which c!=d via the c-d term          : %d" % len(res_cd))
    print("  broken  (unweighted right, weighted wrong) : %d, all c!=d" % len(broken))
    print("  weighted errors %d, all in c!=d cells; c=d=0 cells %d carry none"
          % (len(w_err), len(cd_cells)))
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
