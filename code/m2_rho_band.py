# -*- coding: utf-8 -*-
"""m2_rho_band.py -- rho<1 带的 21 格：反转 10 格来自 J>0 还是 J<=0，c=d=0 还是 c!=d。"""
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

    def rho(r):
        return r["on"] / r["vn"]

    def J(r):
        return r["vr"] / r["vn"] - r["orr"] / r["on"]

    def rev(r):
        return (J(r) > 0) != (r["delta"] > 0)

    band = [r for r in cells if rho(r) < 1]
    print("  rho<1 band: %d cells, %d reversals" % (len(band), sum(1 for r in band if rev(r))))
    print()
    print("  %-24s %4s %5s" % ("subgroup", "n", "rev"))
    print("  " + "-" * 36)
    observed = {}
    for label, pred in [
        ("J > 0 and c=d=0", lambda r: J(r) > 0 and r["c"] == 0 and r["d"] == 0),
        ("J > 0 and c!=d", lambda r: J(r) > 0 and (r["c"] != 0 or r["d"] != 0)),
        ("J <= 0 and c=d=0", lambda r: J(r) <= 0 and r["c"] == 0 and r["d"] == 0),
        ("J <= 0 and c!=d", lambda r: J(r) <= 0 and (r["c"] != 0 or r["d"] != 0)),
    ]:
        sub = [r for r in band if pred(r)]
        got = (len(sub), sum(1 for r in sub if rev(r)))
        observed[label] = got
        print("  %-24s %4d %5d" % (label, got[0], got[1]))
    # the four subgroups the manuscript quotes
    expect = {"J > 0 and c=d=0": (5, 0), "J > 0 and c!=d": (6, 3),
              "J <= 0 and c=d=0": (8, 6), "J <= 0 and c!=d": (2, 1)}
    bad = 0
    for label, want in expect.items():
        got = observed.get(label)
        ok = got == want
        if not ok:
            bad += 1
        print("  %-24s computed %s  paper %s  %s"
              % (label, got, want, "ok" if ok else "MISMATCH"))
    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    print()
    print("  So the reviewer is right that J>0 with c=d=0 never reverses.")
    print("  The 21-cell band's 48%% is 10 reversals: see the split above.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
