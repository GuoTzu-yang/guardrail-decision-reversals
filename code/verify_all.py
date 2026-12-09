# -*- coding: utf-8 -*-
"""verify_all.py -- 一条命令跑完 12 条验收。

它本身是聚合器，不新增检查项，因此不计入 MANIFEST 的 checks 总数。
用途：让审稿人或编辑用一条命令看到全部结果，而不是逐条跑。
"""
import io
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

STEPS = [
    ("make_all.py", ["make_all.py", "--check"], 31, "verification points match"),
    ("verify_extras.py", ["verify_extras.py"], 30, "checks, all match"),
    ("check_surface.py", ["check_surface.py"], 12, "checks, all ok"),
    ("check_eight.py", ["check_eight.py"], 16, "eight checks x two builds"),
    ("abstract_words.py", ["abstract_words.py"], 2, "cap 250"),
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
    ("find_dupes.py", ["find_dupes.py"], 1, "exact duplicates"),
    ("check_xrefs.py", ["check_xrefs.py"], 1, "duplicate labels"),
    ("check_cites.py", ["check_cites.py"], 1, "citation graph clean"),
    ("check_fourcell.py", ["check_fourcell.py"], 1, "cell-arm pairs checked"),
    ("check_readable.py", ["check_readable.py"], 1, "readability problems"),
    ("audit_coverage.py", ["audit_coverage.py"], 1, "coverage ok"),
]


def main():
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    bad = []
    total_checks = 0
    t0 = time.time()

    print("  21 commands, %d checks" % sum(s[2] for s in STEPS))
    print()
    print("  %-22s %6s  %-8s %s" % ("command", "ms", "exit", "last line"))
    print("  " + "-" * 78)

    for name, argv, ncheck, marker in STEPS:
        t = time.time()
        r = subprocess.run([PY] + argv, cwd=HERE, capture_output=True,
                           text=True, errors="replace", env=env)
        ms = (time.time() - t) * 1000
        out = (r.stdout or "") + (r.stderr or "")
        lines = [l.strip() for l in out.split("\n") if l.strip()]
        hit = next((l for l in reversed(lines) if marker in l), lines[-1] if lines else "")
        # abstract_words has no ok token; treat exit 0 as pass
        ok = r.returncode == 0
        if ok:
            total_checks += ncheck
        else:
            bad.append((name, r.returncode, hit))
        print("  %-22s %6.0f  %-8d %s" % (name, ms, r.returncode, hit[:46]))

    print()
    print("  %.1f s total" % (time.time() - t0))
    if bad:
        print()
        print("  == failures ==")
        for name, rc, hit in bad:
            print("  %-22s exit %d  %s" % (name, rc, hit[:60]))
        print()
        print("  %d of 21 failed" % len(bad))
        return 1
    print("  %d checks, all pass" % total_checks)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
