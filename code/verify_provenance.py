# -*- coding: utf-8 -*-
"""verify_provenance.py -- 回应审稿报告 4.5：decision 是怎么从响应得到的。

审稿人指出 42 个商业 cell 的 decision 依赖作者从厂商响应中抽取，而响应文本与
延迟被扣留，因此这半数据不可独立核验；要求「哪怕只给格式而不给日志」。

本脚本报告三件事：

1. 提取规则：decision 不是作者读文本后的主观判断，而是模型自己输出的 JSON
   字段。在留下完整响应的 q7 日志上，3340 条里有 3335 条可解析，这 3335 条的
   decision 与 raw["decision"] **全部一致**（100%），raw 只有 decision 与 why
   两个键。

2. 可核验性分三层，不是一个数：
      q7      18 cells  完整响应逐条可核
      q15/q3  27 cells  保留模型理由 why 与时间戳，未留完整响应
      商业     42 cells  只发布 decision 决策表，响应文本被厂商条款禁止转发

3. 商业表文件头由发布者写明字段与扣留原因。
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")

CHECKS = []


def check(label, got, want):
    ok = got == want
    CHECKS.append((label, got, want, ok))


def scan(fn):
    total = 0
    has_raw = 0
    has_why = 0
    has_ts = 0
    has_eval = 0
    raw_valid = 0
    agree = 0
    keysets = {}
    with io.open(os.path.join(DATA, fn), encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            r = json.loads(s)
            total += 1
            if r.get("raw"):
                has_raw += 1
                try:
                    obj = json.loads(r["raw"]) if isinstance(r["raw"], str) else r["raw"]
                except Exception:
                    obj = None
                if isinstance(obj, dict):
                    raw_valid += 1
                    ks = tuple(sorted(obj.keys()))
                    keysets[ks] = keysets.get(ks, 0) + 1
                    if obj.get("decision") == r.get("decision"):
                        agree += 1
            if r.get("why"):
                has_why += 1
            if r.get("ts"):
                has_ts += 1
            if r.get("eval_tok") is not None:
                has_eval += 1
    return {"total": total, "raw": has_raw, "why": has_why, "ts": has_ts,
            "eval": has_eval, "raw_valid": raw_valid, "agree": agree,
            "keysets": keysets}


def main():
    q7 = scan("runs-ollama-q7.jsonl")
    q15 = scan("runs-ollama-q15.jsonl")
    q3 = scan("runs-ollama-q3.jsonl")
    chat = scan("runs-v2-chat-A1.jsonl")

    check("q7 total", q7["total"], 3340)
    check("q7 raw present", q7["raw"], 3340)
    check("q7 raw valid", q7["raw_valid"], 3335)
    check("q7 decision == raw.decision", q7["agree"], 3335)
    check("q7 raw keyset is decision+why",
          q7["keysets"].get(("decision", "why"), 0), 3335)

    check("q15 raw absent", q15["raw"], 0)
    check("q15 why present", q15["why"], 10016)
    check("q3 raw absent", q3["raw"], 0)
    check("q3 why present", q3["why"], 10007)

    check("commercial raw absent", chat["raw"], 0)
    check("commercial why absent", chat["why"], 0)

    print("  == decision extraction rule ==")
    print("     q7: %d of %d records carry a raw response; %d parse;"
          % (q7["total"], q7["total"], q7["raw_valid"]))
    print("         %d of those %d agree with the recorded decision (%.2f%%)"
          % (q7["agree"], q7["raw_valid"],
             100.0 * q7["agree"] / q7["raw_valid"] if q7["raw_valid"] else 0))
    ksl = [str(k) for k in q7["keysets"].keys()]
    print("         raw JSON keys: %s" % (ksl[0] if ksl else "n/a"))
    print("     The decision is the model's own JSON field, not a post-hoc judgement.")
    print()
    print("  == three levels of verifiability ==")
    print("     %-14s %6s %7s %5s %4s %9s  %s"
          % ("file", "total", "raw", "why", "ts", "eval_tok", "level"))
    for lbl, s, level in (("q7", q7, "full response"),
                          ("q15", q15, "reason only"),
                          ("q3", q3, "reason only"),
                          ("commercial", chat, "decision only")):
        print("     %-14s %6d %7d %5d %4d %9d  %s"
              % (lbl, s["total"], s["raw"], s["why"], s["ts"], s["eval"], level))
    print()
    print("     q7 18 cells and q15/q3 27 cells together make the 45 open-weight cells;")
    print("     only the q7 18 can be checked against the full response. The 42 commercial")
    print("     cells release the decision table alone, which is the minimum needed to")
    print("     recompute every reported quantity.")
    print()

    bad = 0
    for label, got, want, ok in CHECKS:
        if not ok:
            bad += 1
            print("  FAIL %-34s got %s want %s" % (label, got, want))
    print("  %d checks, %d failed" % (len(CHECKS), bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
