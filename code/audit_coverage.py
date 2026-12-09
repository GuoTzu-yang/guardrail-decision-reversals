# -*- coding: utf-8 -*-
"""audit_coverage.py -- 包内每个带断言的脚本，是否都在 verify_all 的步骤列表里。

判据：脚本里有 MISMATCH / return 1 / raise SystemExit(1)，就算「会报错」。
这类脚本如果不在 verify_all 里，读者跑一次汇总会漏看它。
"""
import io
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = HERE   # this script lives in code/, next to the scripts it inspects

# 这些不是验证脚本：生成器、库、报告器
NOT_ASSERTING = {"cases_v2.py", "figures.py", "fig_phase.py", "fig_dist.py",
                 "fig11_geometry.py", "figstyle.py", "quad.py", "phase_geometry.py",
                 "external_classifier.py", "pipeline.py", "pipeline7.py",
                 "derive_fourcell.py",   # generator: aggregates decision tables
                 "run_readme_steps.py",  # slow: runs 10 subprocesses incl. all figures
                 "verify_data_only.py",  # aggregator: runs the data subset, would recurse
                 "audit_coverage.py"}    # this file: it checks the others, not itself


def main():
    va = io.open(os.path.join(CODE, "verify_all.py"), encoding="utf-8").read()
    in_va = set(re.findall(r'\("([\w.]+\.py)"', va))

    asserting = []
    for f in sorted(os.listdir(CODE)):
        if not f.endswith(".py") or f == "verify_all.py" or f in NOT_ASSERTING:
            continue
        s = io.open(os.path.join(CODE, f), encoding="utf-8").read()
        if re.search(r"MISMATCH|raise\s+SystemExit\(1\)|return\s+1\s*(?:$|[#\n])|return\s+0\s+if", s, re.M):
            asserting.append(f)

    missing = [f for f in asserting if f not in in_va]
    extra = [f for f in in_va if f not in asserting and os.path.exists(os.path.join(CODE, f))]

    print("  %d scripts assert something" % len(asserting))
    print("  verify_all covers %d" % len(in_va))
    print()
    print("  == asserting but NOT in verify_all ==")
    print("  %s" % (", ".join(missing) or "none"))
    print()
    print("  == in verify_all but not asserting ==")
    print("  %s" % (", ".join(extra) or "none"))
    print()

    # 逐个列出，便于人工核对
    print("  %-24s %s" % ("script", "in verify_all"))
    print("  " + "-" * 42)
    for f in asserting:
        print("  %-24s %s" % (f, "yes" if f in in_va else "NO  <-- gap"))
    print()
    if missing:
        print("  %d gap: %s" % (len(missing), ", ".join(missing)))
        return 1
    print("  coverage ok: %d asserting scripts, all %d covered" % (len(asserting), len(asserting)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
