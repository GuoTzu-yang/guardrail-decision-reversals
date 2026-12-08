# -*- coding: utf-8 -*-
"""verify_eta.py -- 复算论文 eq:eta 的八个类别：T_i = k^2/m, T_merged = (sum k)^2/sum m。

这一段（§4.5）在审稿里容易被误读，因为 T_merged 不是 z 统计量。
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG
import quad as QD

# 论文报的值
PAPER = {
    "permission": 0.030,
    "residency": 0.779,
}


def cells_all():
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
                q.update(vn=vn, on=on, config=name, arm=arm, cls=cls)
                out.append(q)
    return out


def compute(cells):
    def m_of(r):
        return r["vr"] + r["orr"] + r["c"] + r["d"]

    def k_of(r):
        return r["vr"] - r["orr"] - r["c"] + r["d"]

    s111 = [r for r in cells if m_of(r) > 0]
    rows = []
    for cls in sorted({r["cls"] for r in s111}):
        g = [r for r in s111 if r["cls"] == cls and m_of(r) > 0]
        sk = sum(k_of(r) for r in g)
        sm = sum(m_of(r) for r in g)
        Tm = (sk * sk) / sm
        sumT = sum(k_of(r) ** 2 / m_of(r) for r in g)
        Q = sumT - Tm
        rows.append((cls, len(g), Tm, sumT, Q,
                     Tm / sumT if sumT else 0, 1 - Tm / sumT if sumT else 0))
    return rows


def main():
    rows = compute(cells_all())
    print("  %-12s %4s %9s %9s %8s %7s %7s"
          % ("class", "n", "T_merged", "sumT", "Q", "eta", "ell"))
    print("  " + "-" * 64)
    for cls, n, Tm, sumT, Q, eta, ell in rows:
        mark = ""
        if cls in PAPER:
            mark = "  paper %.3f  %s" % (PAPER[cls], "ok" if abs(eta - PAPER[cls]) < 0.001 else "MISMATCH")
        print("  %-12s %4d %9.2f %9.2f %8.2f %7.3f %7.3f%s"
              % (cls[:12], n, Tm, sumT, Q, eta, ell, mark))
    lo = min(r[5] for r in rows)
    hi = max(r[5] for r in rows)
    print()
    print("  eta range %.3f to %.3f, ratio %.1f  (paper: 0.030 to 0.779, factor 26)"
          % (lo, hi, hi / lo if lo else 0))

    # the two endpoints the paper quotes must match
    bad_e = 0
    for cls, want in PAPER.items():
        got = next((row[5] for row in rows if row[0] == cls), None)
        ok = got is not None and abs(got - want) < 0.001
        if not ok:
            bad_e += 1
        print("  %-12s paper %.3f  computed %s  %s"
              % (cls, want, "%.3f" % got if got is not None else "?",
                 "ok" if ok else "MISMATCH"))
    if bad_e:
        print("  %d MISMATCH" % bad_e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
