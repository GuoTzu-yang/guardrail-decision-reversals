# -*- coding: utf-8 -*-
"""stage_counts.py -- 显式重放论文的四级筛选，每一级给出计数。

S0  all (config, arm, class) quadruples with a computable quad
S1  N >= 8
S2  m > 0            (at least one discordant pair)
S3  k != 0           (non-zero net flip)
S4  vn > 0 and on > 0 (both classes present)  <-- the 87 the paper reports on
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "repro-package", "code"))

import phase_geometry as PG
import quad as QD


def replay():
    """Return the four stage counts as a dict (used by verify_extras)."""
    s0 = []
    for name, f in PG.SRC:
        recs = PG.load(f)
        if not recs:
            continue
        classes = sorted({r["class"] for r in recs})
        for arm in PG.ARMS:
            for cls in classes:
                q = QD.quad(recs, arm, cls)
                if not q:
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
                q.update(vn=vn, on=on, config=name, arm=arm, cls=cls)
                s0.append(q)

    def m_of(r):
        return r["vr"] + r["orr"] + r["c"] + r["d"]

    def k_of(r):
        return r["vr"] - r["orr"] - r["c"] + r["d"]

    s1 = [r for r in s0 if r["N"] >= 8]
    s2 = [r for r in s1 if m_of(r) > 0]
    s3 = [r for r in s2 if k_of(r) != 0]
    s87 = [r for r in s1 if r["vn"] > 0 and r["on"] > 0]
    return {"S0": len(s0), "S1": len(s1), "S2": len(s2), "S3": len(s3), "S87": len(s87)}


def main():
    s0 = []
    for name, f in PG.SRC:
        recs = PG.load(f)
        if not recs:
            print("  [warn] %s not loaded" % f)
            continue
        classes = sorted({r["class"] for r in recs})
        for arm in PG.ARMS:
            for cls in classes:
                q = QD.quad(recs, arm, cls)
                if not q:
                    continue
                # 基线两类的规模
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
                q.update(vn=vn, on=on, config=name, arm=arm, cls=cls)
                s0.append(q)

    def m_of(r):
        return r["vr"] + r["orr"] + r["c"] + r["d"]

    def k_of(r):
        return r["vr"] - r["orr"] - r["c"] + r["d"]

    s1 = [r for r in s0 if r["N"] >= 8]
    s2 = [r for r in s1 if m_of(r) > 0]
    s3 = [r for r in s2 if k_of(r) != 0]
    # 87 comes from S1, not from S3: two independent branches
    s87 = [r for r in s1 if r["vn"] > 0 and r["on"] > 0]

    print("  %-46s %4d" % ("S0  computable quadruples", len(s0)))
    print("  %-46s %4d" % ("S1  + N >= 8", len(s1)))
    print("  %-46s %4d" % ("S2  + m > 0", len(s2)))
    print("  %-46s %4d" % ("S3  + k != 0", len(s3)))
    print("  %-46s %4d" % ("branch A: 134 -> 87  (both classes, from S1)", len(s87)))
    print()
    print("  paper reports: 134 / 111 / 102 / 87")
    bad = 0
    for label, got, want in (("S0", len(s0), 134), ("S2", len(s2), 111),
                             ("S3", len(s3), 102), ("S87", len(s87), 87)):
        ok = got == want
        if not ok:
            bad += 1
        print("  %-4s got %3d  want %3d  %s" % (label, got, want, "ok" if ok else "MISMATCH"))
    if bad:
        return 1
    print("  configs in PG.SRC: %d (%s)" % (len(PG.SRC), [n for n, _ in PG.SRC]))
    print("  arms: %s" % (PG.ARMS,))
    return 0


if __name__ == "__main__":
    sys.exit(main())
