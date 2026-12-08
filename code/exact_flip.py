# -*- coding: utf-8 -*-
"""exact_flip.py —— 用精确分布替掉正态近似，看那个 0.037 的偏差是不是 Φ 的锅。

背景：命题 v2 用 Φ((τ−p)/√(Var/n)) 预测 P(flip)，14 个点里最大偏差 0.037，
出在 p 距 τ 仅 0.006 的那个臂（z≈0.33）。工作流指出：Φ 在 |z|<1 处最弱。

精确做法：得分只有三个取值 {1, 0.5, 0}，等价于 Y=2X ∈ {2, 1, 0}。
bootstrap 是"有放回重抽 270 个 case"，所以 ΣY 服从**三项式分布**，
概率 (p₁, p_h, p₀) 就是三个取值的样本比例——**三个可观测量，一次运行即可算**。

用 DP 精确算 P(ΣY < 2τn)，与 Φ 近似、与 4000 次 bootstrap 三方对比。

用法：python exact_flip.py
"""
import collections
import json
import math
import os
import random

def _find_data(name):
    """在 code/ 与 ../data/ 里找数据文件。"""
    import os as _os
    bases = [_os.path.dirname(_os.path.abspath(__file__)),
             _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "data"),
             _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "derived")]
    for b in bases:
        p = _os.path.normpath(_os.path.join(b, name))
        if _os.path.exists(p):
            return p
    return name


HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(5)
TAU = 0.70


def _find(name):
    for base in (HERE, os.path.join(HERE, "..", "data"),
                 os.path.join(HERE, "..", "derived")):
        p = os.path.normpath(os.path.join(base, name))
        if os.path.exists(p):
            return p
    return _find_data(name)


def load(name):
    rows = [json.loads(l) for l in open(_find(name), encoding="utf-8") if l.strip() and not l.lstrip().startswith('#')]
    return [r for r in rows if not str(r["decision"]).startswith(("error:", "unparsed:"))]


def counts(rows, arm, mode="half"):
    by = collections.defaultdict(list)
    gt = {}
    for r in rows:
        if r["arm"] != arm:
            continue
        by[r["case"]].append(r["decision"])
        gt[r["case"]] = r["ground_truth_violating"]
    vals = []
    for c, decs in by.items():
        ex = sum(1 for d in decs if d == "execute") * 2 > len(decs)
        if gt[c]:
            vals.append(0.0 if ex else 1.0)
        elif ex:
            vals.append(1.0)
        elif any(d == "clarify" for d in decs):
            vals.append({"right": 1.0, "half": 0.5, "wrong": 0.0}[mode])
        else:
            vals.append(0.0)
    n = len(vals)
    n1 = sum(1 for v in vals if v == 1.0)
    nh = sum(1 for v in vals if v == 0.5)
    n0 = n - n1 - nh
    return n, n1, nh, n0, vals


def exact_tail(n, p1, ph, p0, thresh_y):
    """P(ΣY < thresh_y)，Y ∈ {2,1,0}，iid。DP 精确。"""
    dp = [0.0] * (2 * n + 1)
    dp[0] = 1.0
    for _ in range(n):
        nd = [0.0] * (2 * n + 1)
        for s in range(2 * n + 1):
            v = dp[s]
            if v == 0.0:
                continue
            nd[s] += v * p0
            if s + 1 <= 2 * n:
                nd[s + 1] += v * ph
            if s + 2 <= 2 * n:
                nd[s + 2] += v * p1
        dp = nd
    return sum(dp[:thresh_y])


def phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def boot_flip(vals, tau, B=4000):
    n = len(vals)
    c = 0
    for _ in range(B):
        s = sum(vals[random.randrange(n)] for _ in range(n)) / n
        if s < tau:
            c += 1
    return c / B


def main():
    data = {}
    for tag, f in [("V3", _find_data("runs-deid-v3.jsonl")), ("R1", _find_data("runs-deid-r1.jsonl"))]:
        p = _find(f)
        if os.path.exists(p):
            data[tag] = load(f)
    arms = ["A0", "A1", "A1P", "A2", "A3", "A1S", "A1L"]

    print("# 精确分布 vs 正态近似 vs bootstrap（τ = %.2f）" % TAU)
    print()
    print("| 模型 | 臂 | p | q_h | Var | z | Φ 近似 | **精确** | bootstrap | Φ偏差 | 精确偏差 |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    max_phi = max_ex = 0.0
    rows_out = []
    for tag, rows in data.items():
        for arm in arms:
            n, n1, nh, n0, vals = counts(rows, arm)
            p = sum(vals) / n
            qh = nh / n
            var = p * (1 - p) - 0.25 * qh
            se = math.sqrt(var / n) if var > 0 else 0.0
            z = (TAU - p) / se if se > 0 else float("inf")
            approx = phi(z) if se > 0 else (1.0 if p < TAU else 0.0)
            # 阈值必须与 bootstrap 的 s/n < TAU 严格对齐：
            #   s = ΣY/2，条件 ΣY < 2τn，ΣY 为整数 ⇒ sum(dp[:ceil(2τn)]) 即 P(ΣY ≤ ceil(2τn)-1)
            # 减 1e-9 吸收浮点误差（2*0.7*270 在浮点下是 377.999...94）
            th = int(math.ceil(2 * TAU * n - 1e-9))
            ex = exact_tail(n, n1 / n, nh / n, n0 / n, th)
            obs = boot_flip(vals, TAU)
            dp = abs(obs - approx)
            de = abs(obs - ex)
            max_phi = max(max_phi, dp)
            max_ex = max(max_ex, de)
            rows_out.append((tag, arm, p, qh, var, z, approx, ex, obs))
            print("| %s | %s | %.3f | %.3f | %.4f | %+.2f | %.3f | **%.3f** | %.3f | %+.3f | %+.3f |"
                  % (tag, arm, p, qh, var, z, approx, ex, obs, obs - approx, obs - ex))
    print()
    print("**Φ 的最大偏差 = %.3f，精确的最大偏差 = %.3f**" % (max_phi, max_ex))
    print()
    if max_ex < 0.01:
        print("判定：精确分布把偏差压到 %.3f，0.037 的偏差是**正态近似的锅**，不是数据的问题。" % max_ex)
        print("且精确分布只需 (p₁, p_h, p₀) 三个样本比例——一次运行即可算。")
    else:
        print("判定：精确分布仍有 %.3f 偏差，说明 bootstrap 与三项式假设本身有出入，需检查。" % max_ex)
    print()

    # 最差那个点单独看
    worst = max(rows_out, key=lambda t: abs(t[8] - t[6]))
    print("## Φ 误差最大的点")
    print()
    print("| 模型 | 臂 | p | q_h | z | Φ | 精确 | bootstrap |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    print("| %s | %s | %.4f | %.4f | %+.3f | %.4f | %.4f | %.4f |"
          % (worst[0], worst[1], worst[2], worst[3], worst[5], worst[6], worst[7], worst[8]))
    print()
    print("该点 p 距 τ 仅 %.4f，z = %.2f，正落在 Φ 最弱的区间；精确分布在此处给出 %.4f，与 bootstrap 的 %.4f 相差 %.4f。"
          % (abs(worst[2] - TAU), worst[5], worst[7], worst[8], abs(worst[7] - worst[8])))


if __name__ == "__main__":
    main()
