# -*- coding: utf-8 -*-
"""verify_counts2.py —— 用原脚本的 load() 与 quad() 核实 111/102/87/68。

这样口径与论文完全一致，避免我另写一套聚合方式引入偏差。
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG
import quad as QD


def cells(N_min=0):
    out = []
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in rows}):
                q = QD.quad(rows, arm, cls)
                if not q or q["N"] < N_min:
                    continue
                q.update(name=name, arm=arm, cls=cls)
                out.append(q)
    return out


def main():
    print("  ══ 用原脚本口径（load + quad）══")
    print()

    allc = cells(0)
    print("  全部格（N>0）: %d" % len(allc))
    print("  N>=8         : %d" % len(cells(8)))
    print()

    def m(r):
        return r["vr"] + r["orr"] + r["c"] + r["d"]

    def k(r):
        return r["vr"] - r["orr"] - r["c"] + r["d"]

    c8 = cells(8)
    print("  ── 在 N>=8 的 %d 格上 ──" % len(c8))
    print("    m > 0                      : %d" % sum(1 for r in c8 if m(r) > 0))
    print("    m > 0 且 k != 0            : %d" % sum(1 for r in c8 if m(r) > 0 and k(r) != 0))
    print("    m == 0                     : %d" % sum(1 for r in c8 if m(r) == 0))
    print("    v_n>0 且 o_n>0             : %d" % sum(1 for r in c8
                                               if (r["vr"] + r["c"]) > 0
                                               and (r["orr"] + r["d"]) > 0))
    print("    m>0 且 v_n>0 且 o_n>0      : %d" % sum(1 for r in c8
                                               if m(r) > 0
                                               and (r["vr"] + r["c"]) > 0
                                               and (r["orr"] + r["d"]) > 0))
    print("    v_r > 0                    : %d" % sum(1 for r in c8 if r["vr"] > 0))
    print()

    print("  ── 论文各数的候选口径 ──")
    cand = [
        ("111", "m>0", sum(1 for r in c8 if m(r) > 0)),
        ("102", "m>0 且 k!=0", sum(1 for r in c8 if m(r) > 0 and k(r) != 0)),
        ("87", "m>0 且 v_n>0 且 o_n>0", sum(1 for r in c8 if m(r) > 0
                                          and (r["vr"] + r["c"]) > 0
                                          and (r["orr"] + r["d"]) > 0)),
        ("68", "v_r>0", sum(1 for r in c8 if r["vr"] > 0)),
    ]
    for paper, label, got in cand:
        flag = "OK" if str(got) == paper else "不符"
        print("    论文 %-4s  口径 %-24s 实得 %-4d  %s" % (paper, label, got, flag))

    print()
    print("  ── 交叉核对 ──")
    print("    111 - 102 = 9；实测 m>0 且 k==0 的格: %d"
          % sum(1 for r in c8 if m(r) > 0 and k(r) == 0))
    print("    102 - 87  = 15；实测 m>0 且 k!=0 但有类为空: %d"
          % sum(1 for r in c8 if m(r) > 0 and k(r) != 0
                and ((r["vr"] + r["c"]) == 0 or (r["orr"] + r["d"]) == 0)))


if __name__ == "__main__":
    main()
