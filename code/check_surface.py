# -*- coding: utf-8 -*-
"""check_surface.py -- 编译产物的六项硬指标，全部带退出码。

此前「页数」「连字」「断词」都是手工看一眼，没有断言。
六项：页数上限、^! 错误、undefined、连字、断词上界、Overfull。
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# build-*.pdf / .log live one level above the package (the manuscript directory)
ROOT = os.path.dirname(os.path.dirname(HERE))

try:
    import pymupdf
except ImportError:
    print("  pymupdf not available; cannot read page counts")
    raise SystemExit(2)

# 阈值
MAX_PAGES = {"JSS": 36, "IST": 999}   # IST 无页数上限（用字数上限）
MAX_HYPHEN = 50                        # 行末断词的上界（近似量，见下）
MAX_OVERFULL_5PT = 1
LIGATURES = "ﬁﬂﬀﬃﬄ"

# 行末断词的测法：小写字母 + 连字符 + 换行。
# 这个近似会把「正常连字符后接换行」（如 well-\nknown）也算进来，
# 所以它是上界，不是精确值。

BUILDS = [("JSS", "build-jss-en"), ("IST", "build-ist-en")]


def check_one(name, stem):
    pdf = os.path.join(ROOT, stem + ".pdf")
    log = os.path.join(ROOT, stem + ".log")
    if not os.path.exists(pdf) or not os.path.exists(log):
        print("  %-4s MISSING %s.pdf or .log" % (name, stem))
        return 1

    raw = "".join(pymupdf.open(pdf)[i].get_text()
                  for i in range(pymupdf.open(pdf).page_count))
    pages = pymupdf.open(pdf).page_count
    lg = io.open(log, encoding="utf-8", errors="replace").read()

    errs = len(re.findall(r"^! .*$", lg, re.M))
    undef = lg.count("undefined")
    liga = sum(raw.count(c) for c in LIGATURES)
    hyph = len(re.findall(r"[a-z]-" + chr(10), raw))
    ov = [float(x) for x in re.findall(r"Overfull .hbox \(([\d.]+)pt too wide\)", lg)]
    ov5 = [x for x in ov if x >= 5]

    bad = 0
    def say(label, got, ok, want):
        nonlocal bad
        if not ok:
            bad += 1
        print("  %-4s %-20s %-10s want %-8s %s"
              % (name, label, got, want, "ok" if ok else "MISMATCH"))

    say("pages", pages, pages <= MAX_PAGES[name], "<= %d" % MAX_PAGES[name])
    say("errors", errs, errs == 0, "0")
    say("undefined", undef, undef == 0, "0")
    say("ligatures", liga, liga == 0, "0")
    say("hyphen at line end", hyph, hyph <= MAX_HYPHEN, "<= %d" % MAX_HYPHEN)
    say("Overfull >= 5pt", len(ov5), len(ov5) <= MAX_OVERFULL_5PT,
        "<= %d" % MAX_OVERFULL_5PT)
    if ov5:
        print("       widths: %s" % ", ".join("%.1f" % x for x in sorted(ov5)))
    return bad


def main():
    print("  six hard numbers per build; hyphen count is an upper bound")
    print()
    bad = 0
    for name, stem in BUILDS:
        bad += check_one(name, stem)
        print()
    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    print("  12 checks, all ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
