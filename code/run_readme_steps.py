# -*- coding: utf-8 -*-
"""run_readme_steps.py -- 按 README 的顺序跑 5.5 到 5.8，记录退出码与关键行。"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
CODE = os.path.join(PKG, "code")

STEPS = [
    ("5.5", "decision_flip.py"),
    ("5.6", "cross_z15b.py"),
    ("5.6", "cp_bound.py"),
    ("5.6", "exact_flip.py"),
    ("5.7", "risk_budget.py"),
    ("5.7", "misuse_rate.py"),
    ("5.8", "figures.py"),
    ("5.8", "fig_phase.py"),
    ("5.8", "fig_dist.py"),
    ("5.8", "fig11_geometry.py"),
]


def main():
    figs_before = {}
    fdir = os.path.join(PKG, "figures")
    for f in os.listdir(fdir):
        p = os.path.join(fdir, f)
        figs_before[f] = (os.path.getsize(p), os.path.getmtime(p))

    rows = []
    for step, script in STEPS:
        r = subprocess.run([sys.executable, script], cwd=CODE,
                           capture_output=True, text=True, errors="replace")
        out = (r.stdout or "") + (r.stderr or "")
        err = [ln for ln in out.split("\n") if ln.strip().startswith(("Traceback", "Error", "error"))]
        last = [ln.strip() for ln in out.split("\n") if ln.strip()][-1:] or [""]
        rows.append((step, script, r.returncode, last[0][:70], err[:1]))

    print("  %-5s %-20s %4s  %s" % ("step", "script", "exit", "last output line"))
    print("  " + "-" * 86)
    for step, script, rc, last, err in rows:
        flag = "" if rc == 0 else "   <-- FAIL"
        print("  %-5s %-20s %4d  %s%s" % (step, script, rc, last, flag))
        if err:
            print("           %s" % err[0][:80])
    print()

    # 图是否被重写
    print("  == figures/ after the run ==")
    changed = 0
    for f in sorted(os.listdir(fdir)):
        p = os.path.join(fdir, f)
        sz, mt = os.path.getsize(p), os.path.getmtime(p)
        old = figs_before.get(f)
        if old is None:
            print("    %-20s NEW  %8d B" % (f, sz))
            changed += 1
        elif old[1] != mt:
            print("    %-20s rewritten  %8d B (was %d)" % (f, sz, old[0]))
            changed += 1
    print("    %d of %d figures rewritten" % (changed, len(os.listdir(fdir))))
    print()

    fails = [r for r in rows if r[2] != 0]
    print("  %d steps run, %d failed" % (len(rows), len(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
