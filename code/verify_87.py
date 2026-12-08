# -*- coding: utf-8 -*-
"""verify_87.py —— 用 two_by_two.py 的 vn/on 口径核实 87。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG
import quad as QD


def main():
    kept = []
    dropped_vn = dropped_on = dropped_both = 0
    total = 0
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in rows}):
                q = QD.quad(rows, arm, cls)
                if not q or q["N"] < 8:
                    continue
                total += 1
                # two_by_two.py 的口径：只数基线执行的项
                c0 = {r["case"]: r for r in rows
                      if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in rows
                       if r["arm"] == arm and r["class"] == cls}
                vn = on = 0
                for kk in set(c0) & set(cur):
                    if c0[kk]["decision"] != "execute":
                        continue
                    if c0[kk]["ground_truth_violating"]:
                        vn += 1
                    else:
                        on += 1
                if vn == 0 and on == 0:
                    dropped_both += 1
                    continue
                if vn == 0:
                    dropped_vn += 1
                    continue
                if on == 0:
                    dropped_on += 1
                    continue
                kept.append((name, arm, cls, vn, on))

    print("  N>=8 的格总数: %d" % total)
    print("  基线执行里违规项为 0 的格: %d" % dropped_vn)
    print("  基线执行里合规项为 0 的格: %d" % dropped_on)
    print("  两类都为 0 的格: %d" % dropped_both)
    print()
    print("  **保留 %d 格**（论文说 87）" % len(kept))
    print()
    print("  核对: %d - %d - %d - %d = %d"
          % (total, dropped_vn, dropped_on, dropped_both,
             total - dropped_vn - dropped_on - dropped_both))
    print()
    if len(kept) == 87:
        print("  ✓ 87 的口径确认：N>=8 且「基线执行」中违规项与合规项都非空")
    else:
        print("  ✗ 仍不符")


if __name__ == "__main__":
    main()
