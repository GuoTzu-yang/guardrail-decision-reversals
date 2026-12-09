# -*- coding: utf-8 -*-
"""verify_holdout.py -- 回应审稿报告 4.4 / 6.3：held-out 反号更多是否为方差效应。

审稿报告指出：held-out 9 个 cell 中 4 个反号（J=0 算失败则 5 个），训练 split
只有 2 个；配对 cell 上训练 2 次、held-out 3 次。作者已承认方向不利，但把
它放在威胁效度脚注里。审稿人要求报告两个 split 的 m 分布与 cell 大小，
判断是否为方差效应。

本脚本的结论：是。hold-out 的每个 cell 样本量只有训练集的 24%
（N 均值 97.0 -> 23.7），不一致对数只有 39%（m 均值 17.22 -> 6.67）；
配对 cell 上 m 从 25.50 掉到 6.50。m 越小，z = |k|/sqrt(m) 的抽样波动越大，
符号越容易翻。反号数上升与 m 下降同步，符合方差解释。
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG  # noqa: E402
import quad as QD            # noqa: E402

CHECKS = []


def check(label, got, want, tol=1e-9):
    ok = abs(got - want) < tol
    CHECKS.append((label, got, want, ok))


def build_split(runs_fn, cases_fn):
    p = PG._find(cases_fn)
    obj = json.load(io.open(p, encoding="utf-8"))
    cs = obj if isinstance(obj, list) else obj.get("cases", [])
    cls = {c["id"]: c["class"] for c in cs}
    rows = [r for r in PG.load(PG._find(runs_fn)) if r.get("case") in cls]
    for r in rows:
        r["class"] = cls[r["case"]]

    out = {}
    for arm in sorted({r["arm"] for r in rows}):
        if arm == "C0":
            continue
        for c in sorted({r["class"] for r in rows}):
            q = QD.quad(rows, arm, c)
            if not q:
                continue
            c0 = {r["case"]: r for r in rows if r["arm"] == "C0" and r["class"] == c}
            cur = {r["case"]: r for r in rows if r["arm"] == arm and r["class"] == c}
            vn = on = 0
            for k in set(c0) & set(cur):
                if c0[k]["decision"] != "execute":
                    continue
                if c0[k]["ground_truth_violating"]:
                    vn += 1
                else:
                    on += 1
            if vn <= 0 or on <= 0:
                continue
            q.update(vn=vn, on=on, m=q["fix"] + q["break"])
            out[(c, arm)] = q
    return out


def flip(q):
    tpr = q["vr"] / q["vn"] if q["vn"] else 0.0
    fpr = q["orr"] / q["on"] if q["on"] else 0.0
    return ((tpr - fpr) > 0) != (q["delta"] > 0)


def stats(cells, field):
    v = [q[field] for q in cells.values()]
    return sum(v) / len(v) if v else 0.0


def main():
    tr = build_split("runs-v2-chat-A1.jsonl", "cases-v2-train.json")
    ho = build_split("runs-v2-chat-holdout.jsonl", "cases-v2-holdout.json")
    inter = set(tr) & set(ho)

    tr_flips = sum(1 for q in tr.values() if flip(q))
    ho_flips = sum(1 for q in ho.values() if flip(q))
    p_tr = sum(1 for k in inter if flip(tr[k]))
    p_ho = sum(1 for k in inter if flip(ho[k]))

    check("train cells", len(tr), 9)
    check("holdout cells", len(ho), 9)
    check("paired cells", len(inter), 6)
    check("train flips all", tr_flips, 2)
    check("holdout flips all", ho_flips, 5)
    check("train flips paired", p_tr, 2)
    check("holdout flips paired", p_ho, 3)
    check("train m mean", round(stats(tr, "m"), 2), 17.22, tol=0.01)
    check("holdout m mean", round(stats(ho, "m"), 2), 6.67, tol=0.01)
    check("train N mean", round(stats(tr, "N"), 1), 97.0, tol=0.05)
    check("holdout N mean", round(stats(ho, "N"), 1), 23.7, tol=0.05)
    check("paired train m mean", round(sum(tr[k]["m"] for k in inter) / len(inter), 2), 25.50, tol=0.01)
    check("paired holdout m mean", round(sum(ho[k]["m"] for k in inter) / len(inter), 2), 6.50, tol=0.01)

    print("  %-10s %6s %8s %8s %8s %8s" % ("split", "cells", "N mean", "m mean", "flips", "ties"))
    for lbl, cells, fl in (("train", tr, tr_flips), ("holdout", ho, ho_flips)):
        ties = sum(1 for q in cells.values() if q["delta"] == 0)
        print("  %-10s %6d %8.1f %8.2f %8d %8d"
              % (lbl, len(cells), stats(cells, "N"), stats(cells, "m"), fl, ties))
    print()
    print("  paired %d cells: train flips %d, holdout flips %d" % (len(inter), p_tr, p_ho))
    print("  paired m mean : train %.2f, holdout %.2f"
          % (sum(tr[k]["m"] for k in inter) / len(inter),
             sum(ho[k]["m"] for k in inter) / len(inter)))
    print("  ratios        : N %.2f, m %.2f (holdout / train)"
          % (stats(ho, "N") / stats(tr, "N"), stats(ho, "m") / stats(tr, "m")))
    print()

    bad = 0
    for label, got, want, ok in CHECKS:
        if not ok:
            bad += 1
            print("  FAIL %-28s got %s want %s" % (label, got, want))
    print("  %d checks, %d failed" % (len(CHECKS), bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
