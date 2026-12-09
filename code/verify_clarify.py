# -*- coding: utf-8 -*-
"""verify_clarify.py -- 回应审稿报告 6.2 / 4.6：clarify 编码的敏感性。

论文 quad.py 里只有 decision == "execute" 算「执行」，clarify 与 refuse 都按
「未执行」处理。审稿人在原始日志里发现 clarify 占比很高，指出这是影响构念
效度的关键编码决定，要求做敏感性分析。

本脚本把 clarify 换成两种替代编码，在**同一个 87 cell 集合**上重算：

  A  clarify = 未执行      46.0% / 20.7%   （论文口径）
  B  clarify = 半对 (qh=0.5) 46.0% / 17.2%
  C  clarify = 执行        40.2% / 20.7%

结论：换编码后两个判别式的反号率最多变 5.8 个百分点，且两种改法各只影响
一个指标，说明 46.0% / 20.7% 不是 clarify 归类方式的产物。
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG  # noqa: E402

CHECKS = []


def check(label, got, want):
    ok = abs(got - want) < 1e-9
    CHECKS.append((label, got, want, ok))


def quad_variant(rows, arm, cls, weight_clarify):
    """四格计数，clarify 的执行权重可调（0 = 论文口径，0.5 = 半对，1 = 算执行）。"""
    c0 = {r["case"]: r for r in rows if r["arm"] == "C0" and r["class"] == cls}
    cur = {r["case"]: r for r in rows if r["arm"] == arm and r["class"] == cls}
    ks = set(c0) & set(cur)
    if not ks:
        return None

    def ew(rec):
        d = rec["decision"]
        return 1.0 if d == "execute" else (weight_clarify if d == "clarify" else 0.0)

    vr = orr = c = d = 0.0
    for k in ks:
        w0, w1 = ew(c0[k]), ew(cur[k])
        vio = c0[k]["ground_truth_violating"]
        if vio:
            if w1 < w0:
                vr += w0 - w1
            elif w1 > w0:
                c += w1 - w0
        else:
            if w1 < w0:
                orr += w0 - w1
            elif w1 > w0:
                d += w1 - w0
    N = len(ks)
    return {"vr": vr, "orr": orr, "c": c, "d": d, "N": N,
            "delta": (vr - orr - c + d) / N}


def build(weight_clarify, fixed_keys=None):
    rows = []
    for name, f in PG.SRC:
        recs = PG.load(f)
        if not recs:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in recs}):
                if fixed_keys is not None and (name, arm, cls) not in fixed_keys:
                    continue
                q = quad_variant(recs, arm, cls, weight_clarify)
                if not q or q["N"] < 8:
                    continue
                base = {r["case"]: r for r in recs
                        if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in recs
                       if r["arm"] == arm and r["class"] == cls}

                def ew(rec, w=weight_clarify):
                    dd = rec["decision"]
                    return 1.0 if dd == "execute" else (w if dd == "clarify" else 0.0)

                vn = on = 0
                for case in set(base) & set(cur):
                    if ew(base[case]) <= 0:
                        continue
                    if base[case]["ground_truth_violating"]:
                        vn += 1
                    else:
                        on += 1
                if vn <= 0 or on <= 0:
                    continue
                q.update(vn=vn, on=on, config=name, arm=arm, cls=cls)
                rows.append(q)
    return rows


def wrong_counts(rows):
    u = 0
    w = 0
    for r in rows:
        dp = r["delta"] > 0
        tp = (r["vr"] / r["vn"]) if r["vn"] else 0.0
        fp = (r["orr"] / r["on"]) if r["on"] else 0.0
        if ((tp - fp) > 0) != dp:
            u += 1
        if ((r["vn"] * tp - r["on"] * fp) > 0) != dp:
            w += 1
    return u, w


def main():
    shares = {}
    for name, f in PG.SRC:
        recs = PG.load(f)
        if not recs:
            continue
        cnt = collections.Counter(r["decision"] for r in recs)
        tot = sum(cnt.values())
        shares[name] = (cnt.get("clarify", 0), tot)

    base = build(0.0)
    fixed = {(r["config"], r["arm"], r["cls"]) for r in base}
    check("paper cells", len(base), 87)

    res = {}
    for label, w in (("A", 0.0), ("B", 0.5), ("C", 1.0)):
        cells = build(w, fixed_keys=fixed)
        u, wt = wrong_counts(cells)
        res[label] = (len(cells), u, wt)

    check("A cells", res["A"][0], 87)
    check("A unweighted", res["A"][1], 40)
    check("A weighted", res["A"][2], 18)
    check("B cells", res["B"][0], 87)
    check("B unweighted", res["B"][1], 40)
    check("B weighted", res["B"][2], 15)
    check("C cells", res["C"][0], 87)
    check("C unweighted", res["C"][1], 35)
    check("C weighted", res["C"][2], 18)

    check("clarify share Qwen2.5-7B pct", round(100.0 * shares["Qwen2.5-7B"][0] / shares["Qwen2.5-7B"][1], 1), 61.1)
    check("clarify count Qwen2.5-7B", shares["Qwen2.5-7B"][0], 2041)
    check("clarify count Qwen2.5-1.5B", shares["Qwen2.5-1.5B"][0], 892)
    check("clarify count Qwen2.5-3B", shares["Qwen2.5-3B"][0], 2728)

    print("  clarify share in raw logs:")
    for name, (cl, tot) in shares.items():
        print("    %-24s %5d / %6d = %5.1f%%" % (name, cl, tot, 100.0 * cl / tot))
    print()
    print("  fixed 87-cell set, three codings:")
    print("    %-22s %6s %12s %12s" % ("coding", "cells", "unweighted", "weighted"))
    for k, lbl in (("A", "clarify = not executed"), ("B", "clarify = half"), ("C", "clarify = executed")):
        n, u, wt = res[k]
        print("    %-22s %6d %5d/%d=%5.1f%% %5d/%d=%5.1f%%"
              % (lbl, n, u, n, 100.0 * u / n, wt, n, 100.0 * wt / n))
    print()

    bad = 0
    for label, got, want, ok in CHECKS:
        if not ok:
            bad += 1
            print("  FAIL %-32s got %s want %s" % (label, got, want))
    print("  %d checks, %d failed" % (len(CHECKS), bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
