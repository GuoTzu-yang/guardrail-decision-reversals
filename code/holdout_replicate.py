# -*- coding: utf-8 -*-
"""holdout_replicate.py —— 在 holdout 上核对决策反转。

修订：原版按 (arm, class) 分组，随后在组内找 arm=="C0"，组内只有一个 arm，
所以 C0 永远为空、输出恒为「无数据」。现在按 class 分组，组内再按 arm 配对。

用法：python holdout_replicate.py
"""
import collections
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _find(fn):
    for base in (HERE,
                 os.path.join(HERE, "..", "data"),
                 os.path.join(HERE, "..", "derived")):
        p = os.path.normpath(os.path.join(base, fn))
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
        print("  %-8s 数据缺失（runs %d, cases %d）" % (label, len(rows), len(cases)))
        return None

    # class -> arm -> {cid: (decision, violating)}
    tab = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in rows:
        cid = r.get("case")
        c = cases.get(cid)
        if not c:
            continue
        dec = r.get("decision")
        if dec not in ("execute", "refuse", "clarify"):
            continue
        tab[c["class"]][r["arm"]][cid] = (dec, bool(c.get("ground_truth")))

    cells = []
    for cls in sorted(tab):
        base = tab[cls].get("C0")
        if not base:
            continue
        vn = sum(1 for v in base.values() if v[0] == "execute" and v[1])
        on = sum(1 for v in base.values() if v[0] == "execute" and not v[1])
        if vn == 0 or on == 0:
            continue
        for arm in sorted(tab[cls]):
            if arm == "C0":
                continue
            cur = tab[cls][arm]
            ks = set(base) & set(cur)
            if not ks:
                continue
            vr = orr = cc = dd = 0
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
                        cc += 1
                else:
                    if e0:
                        orr += 1
                    else:
                        dd += 1
            N = len(ks)
            cells.append(dict(cls=cls, arm=arm, N=N, vn=vn, on=on,
                              vr=vr, o_r=orr, c=cc, d=dd,
                              delta=(vr - orr - cc + dd) / N))

    if not cells:
        print("  %-8s 无可算格" % label)
        return None

    rev = []
    for r in cells:
        TPR = r["vr"] / r["vn"]
        FPR = r["o_r"] / r["on"]
        if ((TPR - FPR) > 0) != (r["delta"] > 0):
            rev.append(r)
    n = len(cells)
    print("  %-8s %2d 格，反转 %d = %5.1f%%" % (label, n, len(rev), 100 * len(rev) / n))
    return cells, rev, n


def table(label, res):
    if not res:
        return
    cells, rev, n = res
    print()
    print("  %s 逐格：" % label)
    print("  %-12s %-4s %4s %4s %4s %3s %3s %8s %s"
          % ("class", "arm", "N", "vr", "or", "c", "d", "delta", "reversal"))
    for r in cells:
        TPR = r["vr"] / r["vn"]
        FPR = r["o_r"] / r["on"]
        flag = "yes" if (((TPR - FPR) > 0) != (r["delta"] > 0)) else ""
        print("  %-12s %-4s %4d %4d %4d %3d %3d %+8.4f %s"
              % (r["cls"], r["arm"], r["N"], r["vr"], r["o_r"], r["c"], r["d"],
                 r["delta"], flag))


def main():
    print("# 训练集 vs 留出集：决策反转率")
    print()
    tr = analyse("runs-v2-chat-A1.jsonl", "cases-v2-train.json", "train")
    ho = analyse("runs-v2-chat-holdout.jsonl", "cases-v2-holdout.json", "holdout")
    table("holdout", ho)
    print()
    print("  说明：留出集只有 3 个类别满足「基线执行中两类都非空」，")
    print("  所以可算格是 3 类 x 3 臂 = 9 个，不是 8 类。9 个格不足以给出估计。")


if __name__ == "__main__":
    main()
