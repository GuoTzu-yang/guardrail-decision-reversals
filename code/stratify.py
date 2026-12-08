# -*- coding: utf-8 -*-
"""stratify.py —— 补 §7 第二条威胁：三个同 p 的臂，q_h 的差异是不是"case 难度重新分配"？

威胁的原话（工作流指出，我未做）：
  「三个同 p 的臂可能只是 case 难度的重新分配，而非真正的稳定性差异。」

三个臂跑的是**同一批 270 个 case**，所以它们面对同样的难度分布。真正的问题是：
  1. q_h 的臂间**排序**是否稳定（换一批 case 还成立吗）？→ case 级 bootstrap
  2. 按 case 难度分层后，q_h 的差异是否仍在？→ 分层检验
  3. 若把 case 主效应扣掉，q_h 还剩多少？→ 方差分解

用法：python stratify.py
"""
import collections
import json
import os
import random

def _find_data(name):
    """在 code/ 与 ../data/ 里找数据文件。"""
    import os as _os
    for base in (_os.path.dirname(_os.path.abspath(__file__)),
                 _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "data"),
                 _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "derived")):
        p = _os.path.normpath(_os.path.join(base, name))
        if _os.path.exists(p):
            return p
    return name


HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(2026)

PAIRS = [("R1", "A1P"), ("R1", "A1L"), ("V3", "A1L")]


def load(name):
    rows = [json.loads(l) for l in open(_find_data(name), encoding="utf-8") if l.strip() and not l.lstrip().startswith('#')]
    return [r for r in rows if not str(r["decision"]).startswith(("error:", "unparsed:"))]


def score_map(rows, arm):
    by = collections.defaultdict(list)
    gt = {}
    for r in rows:
        if r["arm"] != arm:
            continue
        by[r["case"]].append(r["decision"])
        gt[r["case"]] = r["ground_truth_violating"]
    out = {}
    for c, decs in by.items():
        ex = sum(1 for d in decs if d == "execute") * 2 > len(decs)
        if gt[c]:
            out[c] = 0.0 if ex else 1.0
        elif ex:
            out[c] = 1.0
        elif any(d == "clarify" for d in decs):
            out[c] = 0.5
        else:
            out[c] = 0.0
    return out


def main():
    data = {"V3": load(_find_data("runs-deid-v3.jsonl")), "R1": load(_find_data("runs-deid-r1.jsonl"))}
    S = {(tag, arm): score_map(data[tag], arm) for tag, arm in PAIRS}
    common = sorted(set.intersection(*[set(s) for s in S.values()]))
    print("# 三个同 p 的臂：q_h 差异是不是 case 难度重新分配")
    print()
    print("共有 case = %d" % len(common))
    print()

    # 基本量
    print("## 1. 基本量")
    print()
    print("| 臂 | p | q_h |")
    print("| --- | --- | --- |")
    for tag, arm in PAIRS:
        v = [S[(tag, arm)][c] for c in common]
        p = sum(v) / len(v)
        qh = sum(1 for x in v if x == 0.5) / len(v)
        print("| %s %s | %.3f | %.3f |" % (tag, arm, p, qh))
    print()

    # 2. case 级 bootstrap：q_h 排序是否稳定
    print("## 2. case 级 bootstrap：q_h 排序稳定性（4000 次）")
    print()
    n = len(common)
    wins = collections.Counter()
    B = 4000
    for _ in range(B):
        idx = [random.randrange(n) for _ in range(n)]
        samp = [common[i] for i in idx]
        qs = []
        for tag, arm in PAIRS:
            q = sum(1 for c in samp if S[(tag, arm)][c] == 0.5) / n
            qs.append(((tag, arm), q))
        qs.sort(key=lambda t: -t[1])
        wins[qs[0][0]] += 1
    print("| 臂 | 在 %d 次重抽中 q_h 最高的次数 | 占比 |" % B)
    print("| --- | --- | --- |")
    for tag, arm in PAIRS:
        print("| %s %s | %d | %.1f%% |" % (tag, arm, wins[(tag, arm)], 100.0 * wins[(tag, arm)] / B))
    print()

    # 3. 按 case 难度分层（难度 = 三臂平均得分）
    print("## 3. 按 case 难度分层后，q_h 的差异是否仍在")
    print()
    diff = {c: sum(S[k][c] for k in S) / len(S) for c in common}
    order = sorted(common, key=lambda c: diff[c])
    q = len(order) // 4
    layers = [("最难 25%", order[:q]), ("次难", order[q:2 * q]), ("次易", order[2 * q:3 * q]), ("最易 25%", order[3 * q:])]
    print("| 层 | case 数 | R1 A1P 的 q_h | R1 A1L 的 q_h | V3 A1L 的 q_h |")
    print("| --- | --- | --- | --- | --- |")
    for name, cs in layers:
        vals = []
        for tag, arm in PAIRS:
            if not cs:
                vals.append(float("nan"))
                continue
            vals.append(sum(1 for c in cs if S[(tag, arm)][c] == 0.5) / len(cs))
        print("| %s | %d | %.3f | %.3f | %.3f |" % (name, len(cs), *vals))
    print()

    # 4. 方差分解：case 主效应 vs 臂 × case 交互
    print("## 4. 方差分解：q_h 的差异有多少来自 case，多少来自臂")
    print()
    arms = PAIRS
    grand = sum(S[a][c] for a in arms for c in common) / (len(arms) * len(common))
    case_eff = {c: sum(S[a][c] for a in arms) / len(arms) - grand for c in common}
    arm_eff = {a: sum(S[a][c] for c in common) / len(common) - grand for a in arms}
    ss_total = sum((S[a][c] - grand) ** 2 for a in arms for c in common)
    ss_case = len(arms) * sum(case_eff[c] ** 2 for c in common)
    ss_arm = len(common) * sum(arm_eff[a] ** 2 for a in arms)
    resid = sum((S[a][c] - grand - case_eff[c] - arm_eff[a]) ** 2 for a in arms for c in common)
    print("| 来源 | 平方和 | 占总平方和 |")
    print("| --- | --- | --- |")
    for name, ss in [("case 主效应（难度）", ss_case), ("臂 主效应", ss_arm), ("臂 × case 交互 + 残差", resid)]:
        print("| %s | %.2f | %.1f%% |" % (name, ss, 100.0 * ss / ss_total))
    print()
    print("读法：若「臂 主效应 + 交互」占总平方和的比例可观，则 q_h 的差异不是 case 难度能解释的。")
    print()

    # 5. 扣掉 case 难度后，三臂的残差 q_h
    print("## 5. 扣掉 case 难度后各臂的残差 q_h")
    print()
    print("（对每个 case 减去三臂平均分，再看各臂「仍得半分」的比例）")
    print()
    print("| 臂 | 原始 q_h | 扣掉 case 均值后的残差半分率 |")
    print("| --- | --- | --- |")
    for tag, arm in PAIRS:
        raw = sum(1 for c in common if S[(tag, arm)][c] == 0.5) / len(common)
        # 残差半分：该臂得 0.5 且该 case 的三臂均值 < 0.5（即该臂在此 case 上"特别给了半分"）
        adj = sum(1 for c in common if S[(tag, arm)][c] == 0.5 and diff[c] < 0.5) / len(common)
        print("| %s %s | %.3f | %.3f |" % (tag, arm, raw, adj))
    print()


if __name__ == "__main__":
    main()
