# -*- coding: utf-8 -*-
"""check_xrefs.py -- 交叉引用：每个 \ref 的目标是否存在，每个 label 是否被引用。"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "paper-en.tex")
B = chr(92)


def main():
    s = io.open(TEX, encoding="utf-8").read()

    labels = {}
    for m in re.finditer(re.escape(B) + r"label\{([^}]*)\}", s):
        ln = s[:m.start()].count(chr(10)) + 1
        labels.setdefault(m.group(1), []).append(ln)

    refs = {}
    for m in re.finditer(re.escape(B) + r"(?:ref|eqref)\{([^}]*)\}", s):
        ln = s[:m.start()].count(chr(10)) + 1
        refs.setdefault(m.group(1), []).append(ln)

    print("  %d labels, %d distinct ref targets" % (len(labels), len(refs)))
    print()

    dup = {k: v for k, v in labels.items() if len(v) > 1}
    print("  duplicate labels: %s" % (dup or "none"))
    print()

    missing = sorted(k for k in refs if k not in labels)
    print("  refs pointing nowhere: %s" % (missing or "none"))
    for k in missing:
        print("      %s used at lines %s" % (k, refs[k]))
    print()

    unused = sorted(k for k in labels if k not in refs)
    print("  labels never referenced: %s" % (unused or "none"))
    for k in unused:
        print("      %s defined at L%s" % (k, labels[k]))
    print()

    # 检查 \ref 的上下文：是否写成了 "Table~\ref" 但目标是 section
    print("  --- context check: Table/Figure/Section word vs label prefix ---")
    bad = []
    for m in re.finditer(r"(Table|Figure|Fig\.|Section|" + B + r"S)(~|\\,| )" + re.escape(B)
                         + r"ref\{([^}]*)\}", s):
        word, _, lab = m.group(1), m.group(2), m.group(3)
        ln = s[:m.start()].count(chr(10)) + 1
        prefix = lab.split(":")[0]
        expect = {"Table": "tab", "Figure": "fig", "Fig.": "fig",
                  "Section": "sec", B + "S": "sec"}.get(word)
        if expect and prefix != expect:
            bad.append((ln, word, lab))
    for ln, word, lab in bad:
        print("  L%-5d %s~ref{%s}   <-- prefix mismatch" % (ln, word, lab))
    print("  %d mismatches" % len(bad))

    # three ways a cross-reference can fail
    if dup or missing or bad:
        if dup:
            print("  MISMATCH: duplicate labels %s" % sorted(dup))
        if missing:
            print("  MISMATCH: dangling targets %s" % missing)
        if bad:
            print("  MISMATCH: %d prefix mismatch(es)" % len(bad))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
