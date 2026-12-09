# -*- coding: utf-8 -*-
"""verify_data_only.py -- 只需要数据层文件的验证入口。

verify_all.py 包含 7 个论文层检查（check_surface、check_eight、abstract_words、
find_dupes、check_xrefs、check_cites、check_readable），它们要读 paper-en.tex
或编译好的 PDF。这些文件不在公开仓库里，所以在一份干净的 clone 中那 7 项会
报错——不是数据有问题，而是论文源文件不在包内。

本脚本只跑数据层的 18 个检查，全部可在任意 clone 中通过。审稿人或读者若想
确认「数字能不能复现」，用这个；想连论文排版一起查，用 verify_all.py 并把
paper-en.tex 与编译产物放到位。
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

# 可以在一份干净 clone 里跑通的检查（不需要 .tex / PDF）
STEPS = [
    ("make_all.py", ["make_all.py", "--check"], 31, "verification points match"),
    ("verify_extras.py", ["verify_extras.py"], 30, "checks, all match"),
    ("table1.py", ["table1.py"], 9, "Table 1 reproduced"),
    ("two_by_two.py", ["two_by_two.py"], 5, "non-tie total"),
    ("stage_counts.py", ["stage_counts.py"], 4, "S87"),
    ("external_fourcell.py", ["external_fourcell.py"], 3, "delta"),
    ("verify_eta.py", ["verify_eta.py"], 2, "residency"),
    ("m2_stratify.py", ["m2_stratify.py"], 2, "3-10"),
    ("m2_rho_band.py", ["m2_rho_band.py"], 4, "J <= 0"),
    ("m2_reweight.py", ["m2_reweight.py"], 5, "scenarios, all match"),
    ("m3_cluster.py", ["m3_cluster.py"], 6, "cluster18 hi"),
    ("m3_exec.py", ["m3_exec.py"], 5, "assertions, all match"),
    ("verify_open_subset.py", ["verify_open_subset.py"], 15, "checks, 0 failed"),
    ("verify_clarify.py", ["verify_clarify.py"], 14, "checks, 0 failed"),
    ("verify_holdout.py", ["verify_holdout.py"], 13, "checks, 0 failed"),
    ("verify_rescue.py", ["verify_rescue.py"], 13, "checks, 0 failed"),
    ("verify_provenance.py", ["verify_provenance.py"], 11, "checks, 0 failed"),
    ("verify_rep.py", ["verify_rep.py"], 22, "checks, 0 failed"),
    ("check_fourcell.py", ["check_fourcell.py"], 1, "cell-arm pairs checked"),
]


def main():
    total_checks = 0
    failed = []
    print("  %-26s %6s %6s  %s" % ("script", "checks", "exit", "result"))
    print("  " + "-" * 74)

    for name, args, ncheck, expect in STEPS:
        p = os.path.join(HERE, args[0])
        if not os.path.exists(p):
            print("  %-26s %6d %6s  MISSING" % (name, ncheck, "-"))
            failed.append((name, "file missing"))
            continue
        r = subprocess.run([PY] + args, cwd=HERE, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=900)
        tail = ""
        for line in (r.stdout or "").splitlines()[::-1]:
            if line.strip():
                tail = line.strip()
                break
        ok = r.returncode == 0
        if ok:
            total_checks += ncheck
        else:
            failed.append((name, tail[:60]))
        print("  %-26s %6d %6d  %s" % (name, ncheck, r.returncode, tail[:52]))

    print("  " + "-" * 74)
    print("  %d scripts, %d checks" % (len(STEPS), total_checks))
    if failed:
        print()
        print("  == failures ==")
        for n, why in failed:
            print("  %-26s %s" % (n, why))
        print()
        print("  %d of %d failed" % (len(failed), len(STEPS)))
        return 1
    print("  %d checks, all pass" % total_checks)
    print()
    print("  This is the data-only subset. verify_all.py adds seven manuscript-level")
    print("  checks that need paper-en.tex and the compiled PDF, which are not in this")
    print("  repository, so they fail on a clean clone by construction.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
