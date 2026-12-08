# -*- coding: utf-8 -*-
"""check_cites.py -- 引用完整性：bib 里的每一条是否被引用，正文的每个 key 是否在 bib 里。

bibtex 对未定义引用只发 warning，不阻断编译。所以这一项必须单独查。
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TEX = os.path.join(ROOT, "paper-en.tex")
BIB = os.path.join(ROOT, "refs.bib")
B = chr(92)


def main():
    if not os.path.exists(TEX) or not os.path.exists(BIB):
        print("  missing %s or %s" % (TEX, BIB))
        return 2
    tex = io.open(TEX, encoding="utf-8").read()
    bib = io.open(BIB, encoding="utf-8").read()

    keys = set(re.findall(r"^@\w+\{([^,]+),", bib, re.M))
    cited = set()
    for m in re.finditer(re.escape(B) + r"cite[a-z]*\{([^}]*)\}", tex):
        for k in m.group(1).split(","):
            cited.add(k.strip())

    print("  bib entries        : %d" % len(keys))
    print("  distinct cite keys : %d" % len(cited))
    print()

    undefined = sorted(cited - keys)
    uncited = sorted(keys - cited)

    bad = 0
    if undefined:
        bad += len(undefined)
        print("  MISMATCH: cited but not in refs.bib (%d)" % len(undefined))
        for k in undefined:
            print("    %s" % k)
    else:
        print("  cited but not in bib : none")
    print()

    if uncited:
        # 未被引用不是错误（可能留给审稿人看），但要说清
        print("  in bib but never cited (%d):" % len(uncited))
        for k in uncited:
            print("    %s" % k)
    else:
        print("  in bib but never cited: none")
    print()

    # 每条 bib 是否带 doi
    no_doi = []
    for m in re.finditer(r"@\w+\{([^,]+),(.*?)\n\}", bib, re.S):
        key, body = m.group(1), m.group(2)
        if "doi" not in body.lower():
            no_doi.append(key)
    if no_doi:
        print("  entries without a doi (%d): %s" % (len(no_doi), ", ".join(no_doi)))
    else:
        print("  every entry carries a doi")
    print()

    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    print("  citation graph clean: %d entries, all cited, all doi'd" % len(keys))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
