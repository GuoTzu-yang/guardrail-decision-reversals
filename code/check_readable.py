# -*- coding: utf-8 -*-
"""check_readable.py -- 全文可搜索性总检：连字、特殊字符、乱码、断词。

面向「AI 读取」：PDF 提取出来的文本应当是干净的、可检索的，没有 ligature
（ﬁ ﬂ 之类）、没有替换字符、没有 LaTeX 残留命令。
"""
import io
import os
import re
import sys
import unicodedata

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

LIGATURES = {
    0xFB00: "ff", 0xFB01: "fi", 0xFB02: "fl", 0xFB03: "ffi",
    0xFB04: "ffl", 0xFB05: "st", 0xFB06: "st",
}

# 数学/希腊字符，应当出现在 PDF 里且可检索
MATH = ["\u03b7", "\u0394", "\u00d7", "\u2212", "\u2265", "\u2264", "\u2208", "\u03c4"]


def main():
    total_bad = 0
    for tag in ("jss", "ist"):
        p = os.path.join(ROOT, "build-%s-en.pdf" % tag)
        d = pymupdf.open(p)
        raw = "".join(d[i].get_text() for i in range(d.page_count))

        print("  === %s (%d pages, %d chars) ===" % (tag.upper(), d.page_count, len(raw)))

        lig = sum(raw.count(chr(c)) for c in LIGATURES)
        print("    ligatures          : %d" % lig)
        total_bad += lig

        repl = raw.count("\ufffd")
        print("    replacement chars  : %d" % repl)
        total_bad += repl

        # LaTeX 残留：反斜杠命令
        cmd = re.findall(r"\\[a-zA-Z]{2,}", raw)
        cmd = [c for c in cmd if c not in ("\\n",)]
        print("    LaTeX commands left: %d %s" % (len(cmd), sorted(set(cmd))[:6] if cmd else ""))
        total_bad += len(cmd)

        # 花括号残留
        braces = raw.count("{") + raw.count("}")
        print("    stray braces       : %d" % braces)
        if braces:
            total_bad += braces

        # 数学字符可用性
        present = [m for m in MATH if m in raw]
        print("    math chars present : %s" % "".join(present))
        print("    math chars missing : %s"
              % ("".join(m for m in MATH if m not in raw) or "none"))

        # 断词检查：常见的行末连字符（字母-换行）
        hyphen_break = len(re.findall(r"[a-z]-" + chr(10), raw))
        print("    hyphen+newline     : %d" % hyphen_break)

        # 抽样：一段正文是否完整成句
        idx = raw.find("An aggregate violation rate")
        if idx < 0:
            idx = raw.find("aggregate violation rate")
        if idx >= 0:
            seg = raw[idx:idx + 180].replace(chr(10), " ")
            print("    sample             : %r" % seg[:150])
        print()

    print("  total readability problems: %d" % total_bad)
    return 0 if total_bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
