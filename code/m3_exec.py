# -*- coding: utf-8 -*-
"""m3_exec.py -- M3：基线执行率的敏感性，以及 o/c 不对称的分解。

审稿人问三件事：
  (a) baseline 仅执行 195/835（held-out 46/209），结论对执行率多敏感？
  (b) 47/134 被低执行率裁掉，剩下 87 格是否代表典型部署？
  (c) §3.3 说 821 项变差里 91% 是合规被误拦——多少来自判据缺陷，
      多少来自低执行率下 c/d 天然稀疏？
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG
import quad as QD


def main():
    # ---- 1. 基线执行率 ----
    print("  == baseline execution rate per file ==")
    tot_items = 0
    tot_exec = 0
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        base = {r["case"]: r for r in rows if r["arm"] == "C0"}
        n = len(base)
        ex = sum(1 for r in base.values() if r["decision"] == "execute")
        tot_items += n
        tot_exec += ex
        print("    %-22s %5d items, %5d executed (%4.1f%%)" % (name, n, ex, 100.0 * ex / n if n else 0))
    print("    %-22s %5d items, %5d executed (%4.1f%%)"
          % ("ALL", tot_items, tot_exec, 100.0 * tot_exec / tot_items))
    print()

    # ---- 2. 四格合计与 o/c 不对称 ----
    print("  == summed four cells over the 87 analysable cells ==")
    tot = collections.Counter()
    cells = 0
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        classes = sorted({r["class"] for r in rows})
        for arm in PG.ARMS:
            for cls in classes:
                q = QD.quad(rows, arm, cls)
                if not q or q["N"] < 8:
                    continue
                base = {r["case"]: r for r in rows
                        if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in rows
                       if r["arm"] == arm and r["class"] == cls}
                if not (set(base) & set(cur)):
                    continue
                # 两类都要定义才进 87
                vn = on = 0
                for case in set(base) & set(cur):
                    if base[case]["decision"] != "execute":
                        continue
                    if base[case]["ground_truth_violating"]:
                        vn += 1
                    else:
                        on += 1
                if vn == 0 or on == 0:
                    continue
                for k in ("vr", "orr", "c", "d", "N"):
                    tot[k] += q[k]
                cells += 1
    print("    cells %d" % cells)
    for k in ("vr", "orr", "c", "d", "N"):
        print("    %-4s %6d" % (k, tot[k]))
    worsen = tot["orr"] + tot["c"]
    print("    worsening = o_r + c = %d" % worsen)
    if worsen:
        print("    share from o_r (blocked compliant) = %.1f%%"
              % (100.0 * tot["orr"] / worsen))
        print("    share from c   (allowed violation) = %.1f%%"
              % (100.0 * tot["c"] / worsen))
    print()

    # ---- 3. c 与执行率的关系 ----
    print("  == why c is sparse at this execution rate ==")
    ex_rate = 1.0 * tot_exec / tot_items
    print("    baseline execution rate          = %.1f%%" % (100 * ex_rate))
    print("    c requires baseline NOT to execute and the arm to execute a violation")
    print("    so c is bounded above by the non-executed share, here %.1f%% of items"
          % (100 * (1 - ex_rate)))
    print("    o_r requires baseline to execute and the arm to block, so it is bounded")
    print("    by the executed share, here %.1f%%" % (100 * ex_rate))
    print()
    ratio = (1 - ex_rate) / ex_rate if ex_rate else 0
    print("    the two bounds differ by a factor of %.2f at this rate" % ratio)
    print("    that factor alone predicts an o/c asymmetry of %.0f:1"
          % (1 / ratio if ratio else 0))
    print()

    # ---- 4. 若执行率变化，c 的上界如何变 ----
    print("  == if the baseline executed more ==")
    print("    %-14s %-22s %-22s" % ("exec rate", "max c (share of items)", "o_r/c upper bound"))
    for r in (0.23, 0.50, 0.75, 0.90, 1.00):
        max_c = 1 - r
        print("    %5.0f%%         %-22s %.1f:1"
              % (100 * r, "%.0f%%" % (100 * max_c), (r / max_c) if max_c > 0 else float("inf")))
    print()

    # ---- 5. 断言：与论文可核对的四个数 ----
    print("  == assertions against the paper ==")
    bad = 0

    def chk(label, got, want, tol):
        nonlocal bad
        ok = abs(got - want) <= tol
        if not ok:
            bad += 1
        print("    %-34s %10.2f  paper %8.2f  %s"
              % (label, got, want, "ok" if ok else "MISMATCH"))

    chk("worsening = o_r + c", worsen, 821, 0)
    chk("o_r share of worsening (%)", 100.0 * tot["orr"] / worsen, 90.9, 0.2)
    chk("baseline execution rate (%)", 100.0 * tot_exec / tot_items, 40.0, 0.2)
    chk("o_r/c ratio", 1.0 * tot["orr"] / tot["c"], 9.9, 0.2)
    chk("analysable cells", cells, 87, 0)
    print()
    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    print("  execution-rate sensitivity: 5 assertions, all match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
