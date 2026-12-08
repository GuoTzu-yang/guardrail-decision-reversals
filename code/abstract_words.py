# -*- coding: utf-8 -*-
"""abstract_words.py -- 从 tex 源按 VENUE 分支分别提取摘要并计词。"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# paper-en.tex sits two levels above this file: code/ -> repro-package/ -> manuscript dir
TEX = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "paper-en.tex")
B = chr(92)


def main():
    s = io.open(TEX, encoding="utf-8").read()
    i = s.find(B + "begin{abstract}")
    j = s.find(B + "end{abstract}")
    body = s[i + len(B + "begin{abstract}"):j]
    # 去掉注释行
    lines = [ln for ln in body.split(chr(10)) if not ln.lstrip().startswith("%")]
    body = chr(10).join(lines)

    # 按 \iffalse/\else/\fi 或 \ifdefined\VENUE 切分
    m = re.search(re.escape(B) + r"ifx" + re.escape(B) + r"VENUE" + re.escape(B)
                  + r"\w+(.*?)" + re.escape(B) + r"else(.*?)" + re.escape(B) + r"fi", body, re.S)
    if m:
        branch_true, branch_false = m.group(1), m.group(2)
        # \ifdefined\VENUE 为真 = IST 分支（因为默认 \def\VENUE{IST}）
        jss, ist = branch_true, branch_false
    else:
        ist = jss = body

    def wc(txt):
        t = re.sub(re.escape(B) + r"[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^}]*\})?", " ", txt)
        t = t.replace("$", "").replace("{", "").replace("}", "")
        t = t.replace("%", "").replace("&", " ").replace("~", " ")
        t = re.sub(r"\s+", " ", t).strip()
        return len(t.split()), t

    over = 0
    for name, txt, cap in (("IST", ist, 300), ("JSS", jss, 250)):
        n, t = wc(txt)
        ok = n <= cap
        if not ok:
            over += 1
        print("  %s abstract: %d words (cap %d)  %s"
              % (name, n, cap, "OK" if ok else "MISMATCH"))
        print("    %r" % t[:120])
        print()

    # 五维标签（IST）
    labels = [x for x in ["Context", "Objectives", "Methods", "Results", "Conclusion"]
              if x in ist]
    print("  IST labels present: %s" % labels)
    if len(labels) != 5:
        print("  MISMATCH: IST abstract is missing %s"
              % [x for x in ["Context", "Objectives", "Methods", "Results", "Conclusion"]
                 if x not in ist])
        return 1
    if over:
        print("  %d abstract(s) over the cap" % over)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
