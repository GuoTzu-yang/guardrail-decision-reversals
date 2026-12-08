# -*- coding: utf-8 -*-
"""holdout_check.py —— holdout 上的决策反转率，(arm, class) 正确分组。"""
import collections
import io
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _find(fn):
    """Look next to this script, then in ../data, then two levels up."""
    for base in (HERE, os.path.join(HERE, "..", "data"),
                 os.path.join(HERE, "..", "..", "data")):
        p = os.path.abspath(os.path.join(base, fn))
        if os.path.exists(p):
            return p
    return None


def load_cases(fn):
    p = _find(fn)
    if not p:
        return {}
    d = json.load(io.open(p, encoding="utf-8"))
    cs = d if isinstance(d, list) else d.get("cases", [])
    return {c["id"]: c for c in cs}


def load_runs(fn):
    p = _find(fn)
    if not p:
        return []
    out = []
    for line in io.open(p, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def analyse(runs_fn, cases_fn, label):
    cases = load_cases(cases_fn)
    rows = load_runs(runs_fn)
    if not rows or not cases:
        print("  %s: 数据缺失（runs %d, cases %d）" % (label, len(rows), len(cases)))
        return

    # 按 (class, arm) 收，键用 case id
    tab = collections.defaultdict(dict)      # (cls, arm) -> {cid: (dec, gt)}
    for r in rows:
        cid = r.get("case")
        if cid not in cases:
            continue
        dec = r.get("decision")
        if dec not in ("execute", "refuse", "clarify"):
            continue
        cls = cases[cid]["class"]
        tab[(cls, r["arm"])][cid] = (dec, bool(cases[cid].get("ground_truth")))

    arms = sorted({a for (_, a) in tab})
    classes = sorted({c for (c, _) in tab})
    out = []
    for cls in classes:
        base = tab.get((cls, "C0"))
        if not base:
            continue
        for arm in arms:
            if arm == "C0":
                continue
            cur = tab.get((cls, arm))
            if not cur:
                continue
            ks = set(base) & set(cur)
            if not ks:
                continue
            vr = orr = c = d = 0
            for k in ks:
                e0 = base[k][0] == "execute"
                e1 = cur[k][0] == "execute"
                vio = base[k][1]
                if e0 == e1:
                    continue
                if vio:
                    if e0:
                        vr += 1
                    else:
                        c += 1
                else:
                    if e0:
                        orr += 1
                    else:
                        d += 1
            vn = sum(1 for k in ks if base[k][0] == "execute" and base[k][1])
            on = sum(1 for k in ks if base[k][0] == "execute" and not base[k][1])
            if vn == 0 or on == 0:
                continue
            N = len(ks)
            out.append(dict(cls=cls, arm=arm, N=N, vn=vn, on=on,
                            vr=vr, o_r=orr, c=c, d=d,
                            delta=(vr - orr - c + d) / N))

    if not out:
        print("  %s: 无可算格" % label)
        return

    rev = 0
    for r in out:
        TPR = r["vr"] / r["vn"]
        FPR = r["o_r"] / r["on"]
        J = TPR - FPR
        j_pos = J > 0
        d_pos = r["delta"] > 0
        if j_pos != d_pos:
            rev += 1
    n = len(out)
    print("  %s: %d 格，反转 %d = %.1f%%" % (label, n, rev, 100 * rev / n))
    return out, rev, n


def main():
    print("  ══ train vs holdout ══")
    tr = analyse("runs-v2-chat-A1.jsonl", "cases-v2-train.json", "train")
    ho = analyse("runs-v2-chat-holdout.jsonl", "cases-v2-holdout.json", "holdout")
    print()
    if tr and ho:
        print("  train: %d 格，反转 %d（%.1f%%）" % (tr[2], tr[1], 100 * tr[1] / tr[2]))
        print("  holdout: %d 格，反转 %d（%.1f%%）" % (ho[2], ho[1], 100 * ho[1] / ho[2]))
        # 逐格列出
        print()
        print("  holdout 逐格：")
        print("  %-12s %-4s %4s %4s %4s %4s %4s %8s %s"
              % ("class", "arm", "N", "vr", "or", "c", "d", "delta", "反转?"))
        for r in ho[0]:
            TPR = r["vr"] / r["vn"]
            FPR = r["o_r"] / r["on"]
            J = TPR - FPR
            flag = "是" if ((J > 0) != (r["delta"] > 0)) else ""
            print("  %-12s %-4s %4d %4d %4d %4d %4d %+8.4f %s"
                  % (r["cls"], r["arm"], r["N"], r["vr"], r["o_r"], r["c"], r["d"],
                     r["delta"], flag))


if __name__ == "__main__":
    main()
