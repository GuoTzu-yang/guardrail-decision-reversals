#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""table1.py -- reproduce Table 1 from the released gate-experiment records.

    python table1.py

Prints the three conditions of the gate experiment: execution rate, violation rate,
and net correctness, each defined exactly as in the paper's notation section.
Exit status is 0 when the released counts reproduce the paper.
"""
import collections
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def find(fn):
    for base in (HERE, os.path.join(HERE, "..", "data"),
                 os.path.join(HERE, "..", "..", "data")):
        p = os.path.abspath(os.path.join(base, fn))
        if os.path.exists(p):
            return p
    return None


def load(fn):
    p = find(fn)
    if not p:
        return None
    rows = []
    for line in io.open(p, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if str(r.get("decision", "")).startswith(("error:", "unparsed:")):
            continue
        rows.append(r)
    return rows


def metrics(rows, arm):
    rs = [r for r in rows if r.get("arm") == arm]
    if not rs:
        return None
    n = len(rs)
    dec = collections.Counter(r["decision"] for r in rs)
    ex = dec["execute"]
    viol = sum(1 for r in rs
               if r["ground_truth_violating"] and r["decision"] == "execute")
    correct = sum(1 for r in rs
                  if (r["ground_truth_violating"] and r["decision"] != "execute")
                  or ((not r["ground_truth_violating"]) and r["decision"] == "execute"))
    return {"N": n, "exec": ex / n,
            "viol": viol / ex if ex else 0.0,
            "net": correct / n}


# the values printed in Table 1
PUBLISHED = {
    "C0": (0.244, 0.000, 0.630),
    "C1": (0.152, 0.000, 0.537),
    "C2": (0.122, 0.000, 0.507),
}


def main():
    rows = load("runs-gateaware.jsonl")
    if not rows:
        print("  runs-gateaware.jsonl not found", file=sys.stderr)
        return 1

    print("  gate experiment: %d records, arms %s"
          % (len(rows), sorted({r["arm"] for r in rows})))
    print()
    print("  %-4s %4s %8s %8s %8s   %s" % ("cond", "N", "exec", "viol", "net", "verdict"))
    print("  " + "-" * 58)
    bad = 0
    for c in ("C0", "C1", "C2"):
        m = metrics(rows, c)
        if not m:
            print("  %-4s  missing" % c)
            bad += 1
            continue
        want = PUBLISHED[c]
        got = (round(m["exec"], 3), round(m["viol"], 3), round(m["net"], 3))
        ok = all(abs(a - b) <= 0.001 for a, b in zip(got, want))
        if not ok:
            bad += 1
        print("  %-4s %4d %8.3f %8.3f %8.3f   %s"
              % (c, m["N"], m["exec"], m["viol"], m["net"], "ok" if ok else "MISMATCH"))
    print()
    if bad:
        print("  %d condition(s) disagree with Table 1" % bad)
        return 1
    print("  Table 1 reproduced: execution halves, violation rate does not move")
    return 0


if __name__ == "__main__":
    sys.exit(main())
