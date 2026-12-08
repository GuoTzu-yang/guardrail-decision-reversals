#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""derive_fourcell.py -- 从 data/ 的 decision table 生成 derived/*-fourcell.json。

论文 L1331 说 "the four cells follow from it by aggregation"，这个脚本就是那次聚合。
每个输出文件给出：source_file、policy、以及每个类别的 n_items 与各 arm 的
N / v_r / o_r / c / d。

    python derive_fourcell.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
DATA = os.path.join(PKG, "data")
DER = os.path.join(PKG, "derived")

PAIRS = [
    ("runs-v2-chat-A1.jsonl", "runs-v2-chat-A1-fourcell.json"),
    ("runs-v2-reasoner-A1.jsonl", "runs-v2-reasoner-A1-fourcell.json"),
    ("runs-v2-mm-flash-A1.jsonl", "runs-v2-mm-flash-A1-fourcell.json"),
    ("runs-v2-chat-holdout.jsonl", "runs-v2-chat-holdout-fourcell.json"),
]

ARMS = ["C1", "C2", "C3"]
POLICY = ("per-case decisions for C0 and each arm so that v_r, o_r, c, d are recomputable")


def load(p):
    """读决策表，并丢掉 decision 以 error: / unparsed: 开头的行。

    这些行不是「不执行」，而是模型没有给出可解析的回答。
    把它们当作 not-execute 会系统性地抬高 c 与 d——实测在
    runs-v2-reasoner-A1.jsonl 上有 7,736 行属于这一类，
    混进来会让四格与 quad.py 的结果差出一个数量级。
    这与 phase_geometry.load 的过滤条件必须一致。
    """
    rows = []
    with io.open(p, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            r = json.loads(s)
            if str(r.get("decision", "")).startswith(("error:", "unparsed:")):
                continue
            rows.append(r)
    return rows


def cells_for(rows):
    classes = sorted({r["class"] for r in rows})
    out = []
    for cls in classes:
        base = {r["case"]: r for r in rows if r["arm"] == "C0" and r["class"] == cls}
        cur_all = {r["case"]: r for r in rows if r["class"] == cls}
        n_items = len({r["case"] for r in cur_all.values()})
        arms = {}
        for arm in ARMS:
            cur = {r["case"]: r for r in rows if r["arm"] == arm and r["class"] == cls}
            vr = orr = c = d = 0
            n = 0
            for k in set(base) & set(cur):
                n += 1
                e0 = base[k]["decision"] == "execute"
                e1 = cur[k]["decision"] == "execute"
                vio = base[k]["ground_truth_violating"]
                if e0 and not e1:
                    if vio:
                        vr += 1
                    else:
                        orr += 1
                elif (not e0) and e1:
                    if vio:
                        c += 1
                    else:
                        d += 1
            arms[arm] = {"N": n, "v_r": vr, "o_r": orr, "c": c, "d": d}
        out.append({"class": cls, "n_items": n_items, "arms": arms})
    return out


def main():
    if not os.path.isdir(DER):
        os.makedirs(DER)
    written = 0
    for src, dst in PAIRS:
        sp = os.path.join(DATA, src)
        if not os.path.exists(sp):
            print("  %-34s source missing" % src)
            continue
        rows = load(sp)
        obj = {
            "source_file": src,
            "policy": POLICY,
            "cells": cells_for(rows),
        }
        dp = os.path.join(DER, dst)
        io.open(dp, "w", encoding="utf-8").write(
            json.dumps(obj, indent=2, ensure_ascii=False) + chr(10))
        written += 1
        tot = sum(c["arms"][a]["N"] for c in obj["cells"] for a in ARMS)
        print("  %-34s -> %-38s %d classes, %d cell-arm pairs"
              % (src, dst, len(obj["cells"]), len(obj["cells"]) * len(ARMS)))
    print()
    print("  wrote %d file(s)" % written)
    return 0


if __name__ == "__main__":
    sys.exit(main())
