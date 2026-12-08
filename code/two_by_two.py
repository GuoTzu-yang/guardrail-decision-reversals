# -*- coding: utf-8 -*-
"""two_by_two.py —— 第 4 项：2.5 的 2x2 表与平局口径。

关键检查：c=d=0 且 FPR>0 时，判据与 Delta>0 代数等价，
所以 2x2 表若全在对角线，是重言式而非验证。
"""
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase_geometry as PG
import quad as QD


def main():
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
                c0 = {r["case"]: r for r in rs if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in rs if r["arm"] == arm and r["class"] == cls}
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
                TPR = q["vr"] / vn
                FPR = q["orr"] / on
                qr = on / vn
                if FPR > 0:
                    pred = (TPR / FPR) > qr
                else:
                    pred = True
                rows.append({"cd": q["c"] + q["d"], "TPR": TPR, "FPR": FPR,
                             "qr": qr, "delta": q["delta"], "pred": pred})

    n = len(rows)
    cd0 = [r for r in rows if r["cd"] == 0]
    print("# 2x2 表与平局口径")
    print()
    print("总 %d 格；`c+d=0` 的 **%d**（%.1f%%）" % (n, len(cd0), 100 * len(cd0) / n))
    print()

    for lbl, sub in [("`c+d=0`", cd0), ("全部", rows)]:
        print("## %s" % lbl)
        print()
        tie = [r for r in sub if r["delta"] == 0]
        pos = [r for r in sub if r["delta"] > 0]
        neg = [r for r in sub if r["delta"] < 0]
        pp = [r for r in pos if r["pred"]]
        pn = [r for r in pos if not r["pred"]]
        npw = [r for r in neg if r["pred"]]
        nn = [r for r in neg if not r["pred"]]
        print("| | $\\Delta>0$ | $\\Delta<0$ | 合计 |")
        print("| --- | --- | --- | --- |")
        print("| 判据「赢」 | **%d** | %d | %d |" % (len(pp), len(npw), len(pp) + len(npw)))
        print("| 判据「亏」 | %d | **%d** | %d |" % (len(pn), len(nn), len(pn) + len(nn)))
        print("| 合计 | %d | %d | %d |" % (len(pos), len(neg), len(pos) + len(neg)))
        print()
        print("平局（$\\Delta=0$）：**%d**" % len(tie))
        tot = len(pos) + len(neg)
        if tot:
            print("一致率（排除平局）：%d / %d = **%.1f%%**"
                  % (len(pp) + len(nn), tot, 100 * (len(pp) + len(nn)) / tot))
        print("off-diagonal：**%d**" % (len(pn) + len(npw)))
        print()

    print("## 判定")
    print()
    tie0 = [r for r in cd0 if r["delta"] == 0]
    print("| 项 | 值 |")
    print("| --- | --- |")
    print("| `c+d=0` 的格 | %d / %d = **%.1f%%** |" % (len(cd0), n, 100 * len(cd0) / n))
    print("| 其中平局（$\\Delta=0$） | **%d** |" % len(tie0))
    print()
    if tie0:
        print("**平局是「一致率」的分母问题**：")
        print("$\\Delta=0$ 的格既不算「赢」也不算「亏」。")
        print("若把它们错算成任一边，一致率会被机械拉低或拉高。")
        print()
        print("**本文的口径**：$\\Delta=0$ 单列，不参与一致率计算。")

    # --- self-check against the figures quoted in the paper ---
    check = [
        ("cells", n, 87),
        ("c=d=0 cells", len(cd0), 48),
        ("ties within c=d=0", len(tie0), 7),
        ("eq:ratio agree (non-tie)", len(pp) + len(nn), 65),
        ("non-tie total", tot, 74),
    ]
    bad = 0
    for label, got, want in check:
        ok = got == want
        if not ok:
            bad += 1
        print("  %-26s computed %4d  paper %4d  %s"
              % (label, got, want, "ok" if ok else "MISMATCH"))
    if bad:
        print("  %d MISMATCH" % bad)
        return 1


if __name__ == "__main__":
    main()
