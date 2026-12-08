# -*- coding: utf-8 -*-
"""verify_holdout_pair.py -- 逐项核对两侧通过 screen 的格，看是否配对。"""
import collections
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def find(fn):
    for b in (HERE, os.path.join(HERE, "..", "data"),
              os.path.join(HERE, "..", "..", "data"), "data"):
        p = os.path.abspath(os.path.join(b, fn))
        if os.path.exists(p):
            return p
    return None


def cells(runs_fn, cases_fn):
    raw = io.open(find(cases_fn), encoding="utf-8").read()
    obj = json.loads(raw)
    cs = obj if isinstance(obj, list) else obj.get("cases", [])
    cls = {c["id"]: c["class"] for c in cs}
    gt = {c["id"]: bool(c.get("ground_truth")) for c in cs}

    rows = []
    for line in io.open(find(runs_fn), encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            pass

    base = {r["case"]: r["decision"] for r in rows if r["arm"] == "C0"}
    acc = collections.defaultdict(lambda: {"vr": 0, "orr": 0, "vn": 0, "on": 0, "N": 0, "c": 0, "d": 0})
    for r in rows:
        if r["arm"] == "C0":
            continue
        cid = r["case"]
        if cid not in cls:
            continue
        e0 = base.get(cid) == "execute"
        e1 = r["decision"] == "execute"
        a = acc[(cls[cid], r["arm"])]
        if e0:
            if gt[cid]:
                a["vn"] += 1
            else:
                a["on"] += 1
        if e0 and not e1:
            a["N"] += 1
            if gt[cid]:
                a["vr"] += 1
            else:
                a["orr"] += 1
        elif (not e0) and e1:
            a["N"] += 1
            if gt[cid]:
                a["c"] += 1
            else:
                a["d"] += 1

    out = {}
    for (c, arm), a in acc.items():
        if a["vn"] > 0 and a["on"] > 0 and a["N"] > 0:
            out[(c, arm)] = a
    return out


def show(tag, cells_):
    print("  %s: %d 格" % (tag, len(cells_)))
    keys = []
    for (c, arm) in sorted(cells_):
        a = cells_[(c, arm)]
        k = a["vr"] - a["orr"] - a["c"] + a["d"]
        delta = k / a["N"]
        J = (a["vr"] / a["vn"]) - (a["orr"] / a["on"])
        rev = (J > 0) != (delta > 0)
        tie = abs(J) < 1e-12
        keys.append((c, arm))
        print("    %-12s %-3s N=%2d vn=%2d on=%2d  delta=%+.4f  J=%+.4f  反转=%-3s %s"
              % (c, arm, a["N"], a["vn"], a["on"], delta, J,
                 "yes" if rev else "no", "J=0!" if tie else ""))
    nrev = 0
    for (c, arm) in keys:
        a = cells_[(c, arm)]
        k = a["vr"] - a["orr"] - a["c"] + a["d"]
        delta = k / a["N"]
        J = (a["vr"] / a["vn"]) - (a["orr"] / a["on"])
        if (J > 0) != (delta > 0):
            nrev += 1
    print("    反转 %d / %d" % (nrev, len(keys)))
    return set(keys), nrev


def main():
    tr = cells("runs-v2-chat-A1.jsonl", "cases-v2-train.json")
    ho = cells("runs-v2-chat-holdout.jsonl", "cases-v2-holdout.json")
    kt, rt = show("train", tr)
    print()
    kh, rh = show("holdout", ho)
    print()
    inter = kt & kh
    print("  两侧都通过 screen 的格: %d" % len(inter))
    for k in sorted(inter):
        print("    %-12s %s" % k)
    print()
    print("  只在 train: %s" % sorted(kt - kh))
    print("  只在 holdout: %s" % sorted(kh - kt))
    print()
    # 配对后各自反转
    ntr = nho = 0
    for k in inter:
        for tag, tbl, acc in (("t", tr, "tr"), ("h", ho, "ho")):
            a = tbl[k]
            kk = a["vr"] - a["orr"] - a["c"] + a["d"]
            d = kk / a["N"]
            J = (a["vr"] / a["vn"]) - (a["orr"] / a["on"])
            if (J > 0) != (d > 0):
                if tag == "t":
                    ntr += 1
                else:
                    nho += 1
    print("  配对格上: train 反转 %d/%d, holdout 反转 %d/%d" % (ntr, len(inter), nho, len(inter)))


if __name__ == "__main__":
    main()
