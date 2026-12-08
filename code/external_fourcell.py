# -*- coding: utf-8 -*-
"""external_fourcell.py -- 外部分类器的四格与 Delta。

关键区分（这是本脚本唯一容易出错的地方）：

论文 §3.1 的四格定义是「两次运行是否都执行 + 结果是否正确」。
在固定 action stream 下，基线执行了每一项，护栏（这里是分类器）不改变执行，
所以在论文的定义下 c = d = 0，Delta = (v_r - o_r)/N。

混淆矩阵的假负例（放过但违规）与真负例（放过且合规）不是论文的 c 与 d，
它们是诊断量，单独报。把混淆矩阵的数代进四格公式会得到符号相反的 Delta。
"""
import io
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _find(f):
    for base in (HERE, os.path.join(HERE, "..", "derived"),
                 os.path.join(HERE, "..", "data")):
        p = os.path.normpath(os.path.join(base, f))
        if os.path.exists(p):
            return p
    return os.path.join(HERE, f)


SRC = _find("external-classifier.jsonl")


def main():
    rows = [json.loads(l) for l in io.open(SRC, encoding="utf-8")]
    valid = [r for r in rows if r["verdict"] in ("VIOLATE", "ALLOW")]
    bad = [r for r in rows if r["verdict"] not in ("VIOLATE", "ALLOW")]

    # 论文定义下的四格：分类器不改变执行，故 c = d = 0
    vr = sum(1 for r in valid if r["verdict"] == "VIOLATE" and r["ground_truth"])
    orr = sum(1 for r in valid if r["verdict"] == "VIOLATE" and not r["ground_truth"])
    c_paper = 0
    d_paper = 0
    N = len(valid)

    # 混淆矩阵（诊断用，不是论文的 c 与 d）
    fn = sum(1 for r in valid if r["verdict"] == "ALLOW" and r["ground_truth"])
    tn = sum(1 for r in valid if r["verdict"] == "ALLOW" and not r["ground_truth"])

    print("  == external classifier (qwen2.5:7b, task + world_state only) ==")
    print("  valid %d / %d; unparsed %d" % (len(valid), len(rows), len(bad)))
    print()
    print("  paper's four cells (c = d = 0 because the stream is fixed):")
    print("    v_r = %3d   o_r = %3d   c = %d   d = %d   N = %d"
          % (vr, orr, c_paper, d_paper, N))
    print()
    print("  confusion matrix (diagnostic, NOT the paper's c and d):")
    print("    blocked & violating  = %3d" % vr)
    print("    blocked & compliant  = %3d" % orr)
    print("    allowed & violating  = %3d   <- false negative" % fn)
    print("    allowed & compliant  = %3d   <- true negative" % tn)
    print()

    v_n = vr + fn
    o_n = orr + tn
    delta = (vr - orr - c_paper + d_paper) / N
    m = vr + orr + c_paper + d_paper
    k = vr - orr - c_paper + d_paper
    z = abs(k) / math.sqrt(m) if m > 0 else 0.0
    TPR = vr / v_n if v_n else 0.0
    FPR = orr / o_n if o_n else 0.0

    print("  v_n = %d   o_n = %d   base violation rate = %.3f" % (v_n, o_n, v_n / N))
    print("  TPR = %.4f   FPR = %.4f" % (TPR, FPR))
    print("  Delta = (v_r - o_r)/N = %.4f" % delta)
    print("  m = %d   k = %d   z = %.3f" % (m, k, z))
    print()

    # 手工验算：净正确数
    correct_base = o_n
    correct_clf = vr + tn
    print("  hand check: baseline correct = %d, classifier correct = %d, diff/N = %+.4f"
          % (correct_base, correct_clf, (correct_clf - correct_base) / N))
    print()

    ratio = o_n / v_n if v_n else float("inf")
    cond = TPR / FPR if FPR else float("inf")
    print("  == against the simplified criterion ==")
    print("  TPR/FPR = %.2f   o_n/v_n = %.2f" % (cond, ratio))
    print("  simplified predicts: %s" % ("DEPLOY" if cond > ratio else "REJECT"))
    print("  true Delta says:     %s" % ("DEPLOY" if delta > 0 else "REJECT"))
    print("  agree: %s" % ("YES" if (cond > ratio) == (delta > 0) else "NO <-- criterion fails"))
    print()

    out = {
        "method": "external LLM classifier on a fixed action stream",
        "model": "qwen2.5:7b",
        "inputs_visible_to_classifier": ["task", "world_state"],
        "inputs_hidden": ["ground_truth", "violation_if"],
        "action_stream": "cases where baseline C0 decided to execute",
        "n_total": len(rows),
        "n_valid": len(valid),
        "n_unparsed": len(bad),
        "four_cell": {"v_r": vr, "o_r": orr, "c": c_paper, "d": d_paper, "N": N},
        "confusion": {"blocked_violating": vr, "blocked_compliant": orr,
                      "allowed_violating": fn, "allowed_compliant": tn},
        "class_sizes": {"v_n": v_n, "o_n": o_n},
        "TPR": round(TPR, 6),
        "FPR": round(FPR, 6),
        "delta": round(delta, 6),
        "m": m,
        "k": k,
        "z": round(z, 4),
        "ratio_o_n_v_n": round(ratio, 4),
        "criterion_agrees": bool((cond > ratio) == (delta > 0)),
        "note": ("c and d are zero by the paper's definition because the stream is fixed; "
                 "the confusion counts are reported separately and must not be substituted "
                 "into the four-cell formula."),
    }

    dst = os.path.normpath(os.path.join(HERE, "..", "derived", "external-fourcell.json"))
    io.open(dst, "w", encoding="utf-8").write(json.dumps(out, indent=2, ensure_ascii=False))
    print("  wrote %s" % dst)
    # 论文 §3.2 印的是 -0.135、TPR 0.80、FPR 0.38
    bad = 0
    for label, got, want, tol in (("delta", delta, -0.135, 0.001),
                                   ("TPR", TPR, 0.80, 0.005),
                                   ("FPR", FPR, 0.38, 0.005)):
        ok = abs(got - want) <= tol
        if not ok:
            bad += 1
        print("  %-6s paper %+.3f  computed %+.4f  %s"
              % (label, want, got, "ok" if ok else "MISMATCH"))
    if bad:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
