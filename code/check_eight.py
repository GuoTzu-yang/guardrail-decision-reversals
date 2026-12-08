# -*- coding: utf-8 -*-
"""check_eight.py -- AI 读取 PDF 文本时的八项可读性，逐项断言。

八项：乱码、公式、章节、数字、断词、表格、表号、引用编号。
此前只有前六项被 check_readable 覆盖，且那六项里「公式」只查字符是否出现。
这一版把八项都落成可执行判断，并给出每项的实测值。
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

try:
    import pymupdf
except ImportError:
    print("  pymupdf not available")
    raise SystemExit(2)

BUILDS = [("JSS", "build-jss-en", None), ("IST", "build-ist-en", "[1]")]
LIGATURES = "ﬁﬂﬀﬃﬄ"
MATH = "ηΔ×−≥≤∈τρλ"
# 论文里必须能在 PDF 文本中找到的章节标题（去掉编号）
SECTIONS = ["Introduction", "Methodology", "Results", "Discussion",
            "Threats to Validity", "Conclusion"]
# 论文里必须出现的表号（Table 1..9）
TABLES = list(range(1, 10))
# 论文里必须出现的几个关键数字（作为文本可检索的证据）
NUMBERS = ["46.0", "20.7", "87", "0.030", "0.779"]


def check(name, stem, cite_style):
    p = os.path.join(ROOT, stem + ".pdf")
    if not os.path.exists(p):
        print("  %-4s MISSING %s" % (name, stem))
        return 1
    d = pymupdf.open(p)
    raw = "".join(d[i].get_text() for i in range(d.page_count))
    bad = 0

    def say(label, detail, ok):
        nonlocal bad
        if not ok:
            bad += 1
        print("  %-4s %-18s %-34s %s" % (name, label, detail, "ok" if ok else "MISMATCH"))

    # 1 乱码
    repl = raw.count(chr(0xFFFD))
    say("1 mojibake", "replacement chars %d" % repl, repl == 0)

    # 2 公式
    miss = [c for c in MATH if c not in raw]
    say("2 math glyphs", "missing %s" % (miss or "none"), not miss)

    # 3 章节
    ms = [s for s in SECTIONS if s not in raw]
    say("3 sections", "%d/%d found" % (len(SECTIONS) - len(ms), len(SECTIONS)), not ms)

    # 4 数字
    mn = [n for n in NUMBERS if n not in raw]
    say("4 key numbers", "missing %s" % (mn or "none"), not mn)

    # 5 断词
    hy = len(re.findall(r"[a-z]-" + chr(10), raw))
    say("5 hyphen breaks", "%d (upper bound)" % hy, hy <= 50)

    # 6 表格
    tab = len(re.findall(r"Table\s+\d", raw))
    say("6 table mentions", "%d 'Table N'" % tab, tab >= 10)

    # 7 表号
    mt = [n for n in TABLES if not re.search(r"Table\s+%d\b" % n, raw)]
    say("7 table numbers", "missing %s" % (mt or "none"), not mt)

    # 8 引用编号
    if cite_style:
        cites = len(re.findall(r"\[\d+(?:,\s*\d+)*\]", raw))
        say("8 numeric cites", "%d bracketed cites" % cites, cites >= 5)
    else:
        cites = len(re.findall(r"\([A-Z][a-z]+(?: et al\.)?,\s*\d{4}\)", raw))
        say("8 author-year cites", "%d parenthetical cites" % cites, cites >= 5)

    # 连字单独报（不属于八项，但同一类问题）
    liga = sum(raw.count(c) for c in LIGATURES)
    if liga:
        print("  %-4s %-18s %-34s MISMATCH" % (name, "(ligatures)", "%d found" % liga))
        bad += 1
    return bad


def main():
    print("  eight readability checks per build; hyphen count is an upper bound")
    print()
    bad = 0
    for name, stem, style in BUILDS:
        bad += check(name, stem, style)
        print()
    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    print("  eight checks x two builds, all ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
