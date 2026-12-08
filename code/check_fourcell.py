# -*- coding: utf-8 -*-
"""check_fourcell.py -- 验证 derived/*-fourcell.json 的 96 对四格能从 data/ 重算。

论文 §3.8 说 "the four cells follow from it by aggregation"。这个脚本就是核对那次聚合。
四份 json，每份 8 类 × 3 arm = 24 对，合计 96 对。
"""
import glob
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import quad as QD
import phase_geometry as PG

PKG = os.path.dirname(HERE)
DERIVED = os.path.join(PKG, "derived")

# json 的 source_file 字段指向 data/ 里的文件
PAIRS = [
    ("runs-v2-chat-A1-fourcell.json", "runs-v2-chat-A1.jsonl"),
    ("runs-v2-reasoner-A1-fourcell.json", "runs-v2-reasoner-A1.jsonl"),
    ("runs-v2-mm-flash-A1-fourcell.json", "runs-v2-mm-flash-A1.jsonl"),
    ("runs-v2-chat-holdout-fourcell.json", "runs-v2-chat-holdout.jsonl"),
]


def main():
    total = 0
    bad = 0
    zero_m = 0

    for js, src in PAIRS:
        p = os.path.join(DERIVED, js)
        if not os.path.exists(p):
            print("  MISSING %s" % js)
            bad += 1
            continue
        obj = json.load(io.open(p, encoding="utf-8"))
        recs = PG.load(os.path.join(PKG, "data", src))
        if not recs:
            print("  cannot load data/%s" % src)
            bad += 1
            continue

        n_ok = n_bad = 0
        for cell in obj["cells"]:
            cls = cell["class"]
            for arm, want in cell["arms"].items():
                q = QD.quad(recs, arm, cls)
                exp = {"N": want["N"], "vr": want["v_r"], "orr": want["o_r"],
                       "c": want["c"], "d": want["d"]}
                if q is None:
                    # no case survives the filter: quad() returns None, the json writes N=0.
                    # Both say "no data here"; treat them as the same statement.
                    if exp["N"] == 0 and not any(exp[k] for k in ("vr", "orr", "c", "d")):
                        n_ok += 1
                        zero_m += 1
                    else:
                        n_bad += 1
                        if n_bad <= 3:
                            print("  %s %s/%s: recompute None but json says %s"
                                  % (js, cls, arm, exp))
                    continue
                got = {k: q[k] for k in ("N", "vr", "orr", "c", "d")}
                if got["vr"] + got["orr"] + got["c"] + got["d"] == 0:
                    zero_m += 1
                if got == exp:
                    n_ok += 1
                else:
                    n_bad += 1
                    if n_bad <= 3:
                        print("  %s %s/%s: got %s  json %s" % (js, cls, arm, got, exp))
        total += n_ok + n_bad
        bad += n_bad
        print("  %-40s %2d ok, %d mismatch" % (js, n_ok, n_bad))

    print()
    print("  %d cell-arm pairs checked, %d match, %d mismatch" % (total, total - bad, bad))
    print("  (%d of them have m = 0, which is why the paper's screened set is smaller)"
          % zero_m)
    print()
    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
