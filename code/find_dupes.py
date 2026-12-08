# -*- coding: utf-8 -*-
"""find_dupes.py -- 找近似重复的句子（次要问题 1：重复句）。"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "paper-en.tex")
B = chr(92)
ENVS = ["table", "table*", "tabular", "tabular*", "tabularx", "longtable",
        "equation", "equation*", "align", "align*", "figure", "figure*",
        "enumerate", "itemize"]


def strip_envs(s):
    for e in ENVS:
        s = re.sub(re.escape(B) + r"begin\{" + re.escape(e) + r"\}.*?"
                   + re.escape(B) + r"end\{" + re.escape(e) + r"\}", " ", s, flags=re.S)
    return s


def clean(seg):
    s = strip_envs(seg)
    s = re.sub(re.escape(B) + r"(label|ref|cite|eqref)\{[^}]*\}", "X", s)
    s = re.sub(re.escape(B) + r"\w+\*?(\[[^\]]*\])?(\{[^}]*\})?", " ", s)
    s = s.replace("$", "").replace("&", " ").replace("%", " ").replace("\\\\", " ")
    s = re.sub(r"[{}]", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def norm(s):
    s = s.lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(s.split())


def main():
    raw = io.open(TEX, encoding="utf-8").read()
    i = raw.find("Introduction")
    j = raw.find("CRediT")
    body = raw[i:j]
    paras = [clean(p) for p in re.split(r"\n\s*\n", body)]
    sents = []
    for p in paras:
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", p):
            if len(s.split()) >= 8:
                sents.append(s.strip())
    print("  %d sentences (>=8 words)" % len(sents))
    print()

    # 1. 完全相同
    seen = {}
    for s in sents:
        k = norm(s)
        seen.setdefault(k, []).append(s)
    exact = {k: v for k, v in seen.items() if len(v) > 1}
    print("  exact duplicates: %d" % len(exact))
    for k, v in list(exact.items())[:4]:
        print("    x%d: %s" % (len(v), v[0][:96]))
    print()

    # 2. 高重叠（8-gram Jaccard > 0.6）
    def grams(s, n=8):
        w = norm(s).split()
        return {tuple(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}

    gs = [(s, grams(s)) for s in sents]
    pairs = []
    for a in range(len(gs)):
        for b in range(a + 1, len(gs)):
            A, Bg = gs[a][1], gs[b][1]
            if not A or not Bg:
                continue
            inter = len(A & Bg)
            if inter == 0:
                continue
            jac = inter / len(A | Bg)
            if jac >= 0.30:
                pairs.append((jac, gs[a][0], gs[b][0]))
    pairs.sort(reverse=True)
    print("  near-duplicate pairs (Jaccard >= 0.30 on 8-grams): %d" % len(pairs))
    for jac, a, b in pairs[:10]:
        print("    %.2f" % jac)
        print("      A: %s" % a[:100])
        print("      B: %s" % b[:100])

    # exact duplicates must be zero; near-duplicates are reported for review, not scored
    if exact:
        print("  MISMATCH: %d exact duplicate sentence(s)" % len(exact))
        for k in list(exact)[:5]:
            print("    %s" % k[:100])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
