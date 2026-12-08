# -*- coding: utf-8 -*-
"""calc_layers.py —— 87 格口径下按 c+d 分层的完整数字，含排除平局。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG
import quad as QD


def build():
    rows = []
    for name, f in PG.SRC:
        rs = PG.load(f)
        if not rs:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in rs}):
                q = QD.quad(rs, arm, cls)
                if not q or q["N"] < 8:
                    continue
                c0 = {r["case"]: r for r in rs
                      if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in rs
                       if r["arm"] == arm and r["class"] == cls}
                vn = on = 0
                for k in set(c0) & set(cur):
                    if c0[k]["decision"] != "execute":
                        continue
                    if c0[k]["ground_truth_violating"]:
                        vn += 1
                    else:
                        on += 1
                if vn == 0 or on == 0:
                    continue
                q.update(vn=vn, on=on)
                rows.append(q)
    return rows


def judge(r):
    TPR = r["vr"] / r["vn"] if r["vn"] else 0.0
    FPR = r["orr"] / r["on"] if r["on"] else 0.0
    ratio = r["on"] / r["vn"] if r["vn"] else 0.0
    pred = (TPR / FPR) > ratio if FPR > 0 else True
    return pred, r["delta"] > 0


def layer(label, rows):
    n = len(rows)
    tie = sum(1 for r in rows if r["delta"] == 0)
    agree = sum(1 for r in rows if judge(r)[0] == judge(r)[1])
    dis = n - agree
    nz = [r for r in rows if r["delta"] != 0]
    ag2 = sum(1 for r in nz if judge(r)[0] == judge(r)[1])
    print("  %-10s 格数 %2d  平局 %d  一致 %d/%d = %.1f%%  不一致 %d"
          % (label, n, tie, agree, n, 100 * agree / n, dis))
    if nz:
        print("  %-10s   排除平局: %d/%d = %.1f%%，不一致 %d"
              % ("", ag2, len(nz), 100 * ag2 / len(nz), len(nz) - ag2))


def main():
    rows = build()
    print("  87 格口径（基线执行两类都非空）")
    print()
    layer("全部", rows)
    print()
    for lbl, f in [("c+d=0", lambda r: r["c"] + r["d"] == 0),
                   ("c+d>0", lambda r: r["c"] + r["d"] > 0)]:
        layer(lbl, [r for r in rows if f(r)])
    print()
    print("  验算: c+d=0 与 c+d>0 之和 = %d"
          % (sum(1 for r in rows if r["c"] + r["d"] == 0)
             + sum(1 for r in rows if r["c"] + r["d"] > 0)))


if __name__ == "__main__":
    main()
