# -*- coding: utf-8 -*-
"""m2_stratify.py -- M2：把反转按 (rho 带) x (c=d=0 或 c!=d) 分层。

审稿人主张：rho<1 且 J>0 时加权不可能造成反转。
这里逐格检查，并把 Table 7 的五个 rho 带各拆成两半。
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "repro-package", "code"))

import phase_geometry as PG
import quad as QD


def cells87():
    out = []
    for name, f in PG.SRC:
        recs = PG.load(f)
        if not recs:
            continue
        classes = sorted({r["class"] for r in recs})
        for arm in PG.ARMS:
            for cls in classes:
                q = QD.quad(recs, arm, cls)
                if not q or q["N"] < 8:
                    continue
                base = {r["case"]: r for r in recs
                        if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in recs
                       if r["arm"] == arm and r["class"] == cls}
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
                q.update(vn=vn, on=on, config=name, arm=arm, cls=cls)
                out.append(q)
    return out


def main():
    cells = cells87()
    print("  cells: %d" % len(cells))

    def tpr(r):
        return r["vr"] / r["vn"]

    def fpr(r):
        return r["orr"] / r["on"]

    def rho(r):
        return r["on"] / r["vn"]

    def J(r):
        return tpr(r) - fpr(r)

    def delta(r):
        return r["delta"]

    def is_cd0(r):
        return r["c"] == 0 and r["d"] == 0

    # 1. 审稿人断言：rho<1 且 J>0 时，加权判据说 deploy，而 c=d=0 时 Δ>0
    print()
    print("  ===== test the reviewer's claim =====")
    claim = [r for r in cells if rho(r) < 1 and J(r) > 0]
    print("  cells with rho<1 and J>0: %d" % len(claim))
    cd0 = [r for r in claim if is_cd0(r)]
    cdn = [r for r in claim if not is_cd0(r)]
    print("    of which c=d=0 : %d" % len(cd0))
    print("    of which c!=d  : %d" % len(cdn))
    # 在这批里，加权判据说 deploy 吗
    def ratio_says_deploy(r):
        if fpr(r) <= 0:
            return True
        return tpr(r) / fpr(r) > rho(r)
    wrong = [r for r in claim if ratio_says_deploy(r) != (delta(r) > 0)]
    print("    ratio disagrees with Delta>0 on: %d cells" % len(wrong))
    for r in wrong[:6]:
        print("      %-18s %-7s %-8s rho=%.2f J=%+.2f c=%d d=%d delta=%+.4f"
              % (r["config"], r["cls"], r["arm"], rho(r), J(r), r["c"], r["d"], delta(r)))

    # 2. Table 7 重报：每个 rho 带拆成 c=d=0 与 c!=d
    print()
    print("  ===== Table 7, stratified by mechanism =====")
    print("  %-10s %-10s %4s %5s %6s %6s" % ("rho band", "mechanism", "n", "rev", "rate", "wrongJ"))
    print("  " + "-" * 56)
    observed = {}
    for lo, hi in [(0, 1), (1, 2), (2, 3), (3, 10), (10, float("inf"))]:
        band = [r for r in cells if lo <= rho(r) < hi]
        name = "%g-%s" % (lo, "inf" if hi == float("inf") else "%g" % hi)
        for mech, sub in (("c=d=0", [r for r in band if is_cd0(r)]),
                          ("c!=d", [r for r in band if not is_cd0(r)])):
            if not sub:
                continue
            rev = sum(1 for r in sub if (J(r) > 0) != (delta(r) > 0))
            wj = sum(1 for r in sub if (J(r) > 0) != (delta(r) > 0))
            print("  %-10s %-10s %4d %5d %5.0f%% %6d"
                  % (name, mech, len(sub), rev, 100.0 * rev / len(sub), wj))
            observed[(name, mech)] = (len(sub), rev)

    # the two entries Table 7 makes a point of
    expect = {("3-10", "c=d=0"): (7, 0), ("3-10", "c!=d"): (16, 9)}
    bad = 0
    for key, want in expect.items():
        got = observed.get(key)
        ok = got == want
        if not ok:
            bad += 1
        print("  %-16s computed %s  paper %s  %s"
              % ("%s/%s" % key, got, want, "ok" if ok else "MISMATCH"))
    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
