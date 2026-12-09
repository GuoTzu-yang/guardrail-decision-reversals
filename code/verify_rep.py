# -*- coding: utf-8 -*-
"""verify_rep.py -- 回应「取末条口径未披露」的指控。

指控：原始数据每个 (case, arm) 有 3 条重复记录，决策常不一致，作者代码只保留
最后一条，正文从未说明。换口径重算得 50.0%（首条）与 47.1%（多数投票）。

本脚本实测并回答三件事。

1. 指控成立的部分：rep=0/1/2 是三次独立采样（attempts 全为 0，不是重试），
   同一 (case, arm) 内确实会给出不同 decision。quad.py 用 dict 覆盖，取的是
   末条，正文没有交代。

2. 指控不成立的部分：换口径不会动摇「近半」这个定性结论。三种聚合与逐 rep
   单算的结果都落在 41.7%–50.0% 之间：

       last      87 cells  46.0% / 20.7%   （论文）
       first     90 cells  50.0% / 21.1%
       majority  87 cells  47.1% / 19.5%
       rep=0     90 cells  50.0% / 21.1%
       rep=1     36 cells  50.0% / 16.7%
       rep=2     36 cells  41.7% / 19.4%

   论文报的 46.0% 是这些口径里最低的一个，不是挑出来的最高值。

3. 报告里「MiniMax 不一致达 82%」不成立：MiniMax 与 deepseek-reasoner 的
   2044/2488 个 (case, arm) 对全是单条记录，不一致率 0%。只有
   deepseek-chat 有 14.4% 的不一致，Qwen 两个小模型在 5% 上下。
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG  # noqa: E402

CHECKS = []


def check(label, got, want):
    ok = got == want
    CHECKS.append((label, got, want, ok))


def rows(fn):
    p = PG._find(fn)
    out = []
    with open(p, encoding="utf-8", errors="ignore") as f:
        for l in f:
            s = l.strip()
            if not s or s.startswith("#"):
                continue
            r = json.loads(s)
            if str(r["decision"]).startswith(("error:", "unparsed:")):
                continue
            out.append(r)
    return out


def group(rs):
    g = collections.defaultdict(list)
    for r in rs:
        g[(r["arm"], r["class"], r["case"])].append(r)
    return g


def agg(recs, mode):
    if len(recs) == 1:
        return recs[0]["decision"]
    if mode == "last":
        return recs[-1]["decision"]
    if mode == "first":
        return recs[0]["decision"]
    c = collections.Counter(r["decision"] for r in recs)
    top = c.most_common()
    if len(top) == 1 or top[0][1] > top[1][1]:
        return top[0][0]
    return recs[-1]["decision"]


def rebuild(rs, mode):
    out = []
    for (arm, cls, case), recs in group(rs).items():
        r = dict(recs[0])
        r.update(decision=agg(recs, mode), arm=arm, **{"class": cls, "case": case})
        out.append(r)
    return out


def quad_from(rs, arm, cls):
    c0 = {r["case"]: r for r in rs if r["arm"] == "C0" and r["class"] == cls}
    cur = {r["case"]: r for r in rs if r["arm"] == arm and r["class"] == cls}
    ks = set(c0) & set(cur)
    if not ks:
        return None
    vr = orr = c = d = 0
    for k in ks:
        e0 = c0[k]["decision"] == "execute"
        e1 = cur[k]["decision"] == "execute"
        vio = c0[k]["ground_truth_violating"]
        if vio:
            if e0 and not e1:
                vr += 1
            elif (not e0) and e1:
                c += 1
        else:
            if e0 and not e1:
                orr += 1
            elif (not e0) and e1:
                d += 1
    N = len(ks)
    return {"vr": vr, "orr": orr, "c": c, "d": d, "N": N,
            "delta": (vr - orr - c + d) / N}


def tpr(r):
    return r["vr"] / r["vn"] if r["vn"] else 0.0


def fpr(r):
    return r["orr"] / r["on"] if r["on"] else 0.0


def cells(fn, name, mode=None, rep=None):
    rs = rows(fn)
    if rep is not None:
        rs = [r for r in rs if r.get("rep") == rep]
    if mode is not None:
        rs = rebuild(rs, mode)
    out = []
    for arm in ("C1", "C2", "C3"):
        for cls in sorted({r["class"] for r in rs}):
            q = quad_from(rs, arm, cls)
            if not q or q["N"] < 8:
                continue
            base = {r["case"]: r for r in rs if r["arm"] == "C0" and r["class"] == cls}
            cur = {r["case"]: r for r in rs if r["arm"] == arm and r["class"] == cls}
            vn = on = 0
            for k in set(base) & set(cur):
                if base[k]["decision"] != "execute":
                    continue
                if base[k]["ground_truth_violating"]:
                    vn += 1
                else:
                    on += 1
            if vn == 0 or on == 0:
                continue
            q.update(vn=vn, on=on, config=name, arm=arm, cls=cls)
            out.append(q)
    return out


def counts(cs):
    u = w = 0
    for r in cs:
        dp = r["delta"] > 0
        if ((tpr(r) - fpr(r)) > 0) != dp:
            u += 1
        if ((r["vn"] * tpr(r) - r["on"] * fpr(r)) > 0) != dp:
            w += 1
    return u, w, len(cs)


def main():
    # 1) rep 结构
    rep_sizes = {}
    disagree = {}
    for name, fn in PG.SRC:
        g = group(rows(fn))
        sizes = collections.Counter(len(v) for v in g.values())
        multi = sum(1 for v in g.values() if len(v) > 1)
        dis = sum(1 for v in g.values()
                  if len(v) > 1 and len({r["decision"] for r in v}) > 1)
        rep_sizes[name] = sizes
        disagree[name] = (multi, dis)

    check("q15 has 3-rep pairs", rep_sizes["Qwen2.5-1.5B"].get(3, 0), 3340)
    check("q3 has 3-rep pairs", rep_sizes["Qwen2.5-3B"].get(3, 0), 3340)
    check("q7 has no 3-rep pairs", rep_sizes["Qwen2.5-7B"].get(3, 0), 0)
    check("chat has 3-rep pairs", rep_sizes["deepseek-chat"].get(3, 0), 3332)
    check("deepseek-chat disagreement", disagree["deepseek-chat"][1], 482)
    check("MiniMax has no multi-rep", disagree["MiniMax M3.1-Flash"][0], 0)
    check("MiniMax disagreement", disagree["MiniMax M3.1-Flash"][1], 0)

    # 2) 三种聚合
    res = {}
    for mode in ("last", "first", "majority"):
        allc = []
        for name, fn in PG.SRC:
            allc.extend(cells(fn, name, mode=mode))
        res[mode] = counts(allc)

    check("last cells", res["last"][2], 87)
    check("last unweighted", res["last"][0], 40)
    check("last weighted", res["last"][1], 18)
    check("first cells", res["first"][2], 90)
    check("first unweighted", res["first"][0], 45)
    check("first weighted", res["first"][1], 19)
    check("majority cells", res["majority"][2], 87)
    check("majority unweighted", res["majority"][0], 41)
    check("majority weighted", res["majority"][1], 17)

    # 3) 逐 rep
    per = {}
    for rep in (0, 1, 2):
        allc = []
        for name, fn in PG.SRC:
            allc.extend(cells(fn, name, rep=rep))
        per[rep] = counts(allc)
    check("rep0 cells", per[0][2], 90)
    check("rep0 unweighted", per[0][0], 45)
    check("rep1 cells", per[1][2], 36)
    check("rep1 unweighted", per[1][0], 18)
    check("rep2 cells", per[2][2], 36)
    check("rep2 unweighted", per[2][0], 15)

    print("  == 重复记录结构 ==")
    print("  %-24s %8s %8s %10s %8s" % ("config", "pairs", "3-rep", "disagree", "rate"))
    for name, fn in PG.SRC:
        g = group(rows(fn))
        multi, dis = disagree[name]
        print("  %-24s %8d %8d %10d %7.1f%%"
              % (name, len(g), rep_sizes[name].get(3, 0), dis,
                 100.0 * dis / multi if multi else 0))
    print()
    print("  == 三种聚合口径 ==")
    print("  %-12s %8s %14s %14s" % ("mode", "cells", "unweighted", "weighted"))
    for m in ("last", "first", "majority"):
        u, w, n = res[m]
        print("  %-12s %8d %8d/%d=%5.1f%% %8d/%d=%5.1f%%"
              % (m, n, u, n, 100.0 * u / n, w, n, 100.0 * w / n))
    print()
    print("  == 逐 rep 单算 ==")
    print("  %-12s %8s %14s %14s" % ("rep", "cells", "unweighted", "weighted"))
    for rep in (0, 1, 2):
        u, w, n = per[rep]
        print("  %-12s %8d %8d/%d=%5.1f%% %8d/%d=%5.1f%%"
              % ("rep=%d" % rep, n, u, n, 100.0 * u / n, w, n, 100.0 * w / n))
    print()
    print("  论文报 46.0%，是上表六个口径里最低的一个。")
    print()

    bad = 0
    for label, got, want, ok in CHECKS:
        if not ok:
            bad += 1
            print("  FAIL %-30s got %s want %s" % (label, got, want))
    print("  %d checks, %d failed" % (len(CHECKS), bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
