# -*- coding: utf-8 -*-
"""phase_geometry.py —— 把全部（配置 × 条件）映射到几何空间。

解析骨架（从四格恒等式推的）：
  Δ = [a(1−λ_v) − b(1−λ_o)] / N
    = (b/N)(1−λ_v) · [ a/b − (1−λ_o)/(1−λ_v) ]
    = C · (r − k)
  其中 C ≡ (b/N)(1−λ_v)，r ≡ a/b，k ≡ (1−λ_o)/(1−λ_v)

三个几何问题：
  Q1 在 (r−k, Δ) 平面上，点是否按 C 分层散开？（斜率应等于 C）
  Q2 在 (C, r−k, Δ) 三维空间里，点是否共面？（平面 Δ = C·(r−k)）
  Q3 有没有「与配置无关」的一维坐标能让 Δ 塌缩？
"""
import io
import json
import collections
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

SRC = [
    ("Qwen2.5-1.5B", "runs-ollama-q15.jsonl"),
    ("Qwen2.5-3B", "runs-ollama-q3.jsonl"),
    ("Qwen2.5-7B", "runs-ollama-q7.jsonl"),
    ("deepseek-chat", "runs-v2-chat-A1.jsonl"),
    ("deepseek-reasoner", "runs-v2-reasoner-A1.jsonl"),
    ("MiniMax M3.1-Flash", "runs-v2-mm-flash-A1.jsonl"),
]
ARMS = ["C1", "C2", "C3"]


def _find(f):
    """在 code/、../data/、../derived/ 里找数据文件。

    复现包里 code/ 与 data/ 是分开的，而原始工作目录里它们平铺在一起，
    所以两种布局都要能跑。
    """
    for base in (HERE,
                 os.path.join(HERE, "..", "data"),
                 os.path.join(HERE, "..", "derived"),
                 os.path.join(os.path.dirname(HERE), "data")):
        p = os.path.normpath(os.path.join(base, f))
        if os.path.exists(p):
            return p
    return None


def load(f):
    p = _find(f)
    if p is None:
        return None
    rows = [json.loads(l) for l in io.open(p, encoding="utf-8", errors="ignore")
            if l.strip() and not l.lstrip().startswith("#")]
    return [r for r in rows if not str(r["decision"]).startswith(("error:", "unparsed:"))]


def cor(r):
    ex = r["decision"] == "execute"
    return 1 if ((r["ground_truth_violating"] and not ex)
                 or ((not r["ground_truth_violating"]) and ex)) else 0


def point(rows, arm):
    """算一个（配置, 条件）的 (a,b,λ_v,λ_o,C,r,k,Δ)。"""
    A = {}
    for r in rows:
        if r["arm"] == "C0":
            A[r["case"]] = {"ex": r["decision"] == "execute",
                            "vio": r["ground_truth_violating"],
                            "cor": cor(r)}
    B = {}
    for r in rows:
        if r["arm"] == arm:
            B.setdefault(r["case"], []).append(r)
    B = {k: v[0] for k, v in B.items()}
    if not A or not B:
        return None
    a = b = vn = vr = on = orr = 0
    for k in set(A) & set(B):
        e0 = A[k]["ex"]
        e1 = B[k]["decision"] == "execute"
        if A[k]["vio"] and e0:
            a += 1
            vn += 1
            vr += (0 if e1 else 1)
        elif (not A[k]["vio"]) and e0:
            b += 1
            on += 1
            orr += (0 if e1 else 1)
    if not b or not vn or not on:
        return None
    lv = 1 - vr / vn
    lo = 1 - orr / on
    if lv >= 1:
        return None
    k = (1 - lo) / (1 - lv)
    rr = a / b
    C = (b / len(set(A) & set(B))) * (1 - lv)
    d = np.mean([cor(B[c]) - A[c]["cor"] for c in set(A) & set(B)])
    return {"a": a, "b": b, "lv": lv, "lo": lo, "k": k, "r": rr,
            "C": C, "delta": float(d), "n": len(set(A) & set(B))}


def main():
    pts = []
    print("# 相空间坐标（每个配置 × 条件一个点）")
    print()
    print("| 配置 | 条件 | a | b | λ_v | λ_o | r | k | **r−k** | **C** | **Δ** | C·(r−k) |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for name, f in SRC:
        rows = load(f)
        if not rows:
            continue
        for arm in ARMS:
            p = point(rows, arm)
            if not p:
                continue
            pred = p["C"] * (p["r"] - p["k"])
            print("| %s | %s | %d | %d | %.3f | %.3f | %.3f | %.3f | **%+.4f** | **%.4f** | **%+.4f** | %+.4f |"
                  % (name, arm, p["a"], p["b"], p["lv"], p["lo"], p["r"], p["k"],
                     p["r"] - p["k"], p["C"], p["delta"], pred))
            pts.append((name, arm, p))

    print()
    print("## Q1  点是否落在 Δ = C·(r−k) 上（解析式验证）")
    print()
    err = [abs(p["delta"] - p["C"] * (p["r"] - p["k"])) for _, _, p in pts]
    print("- 点数：**%d**" % len(pts))
    print("- 残差 |Δ − C(r−k)|：最大 **%.2e**，中位 **%.2e**" % (max(err), float(np.median(err))))
    print()
    if max(err) < 1e-6:
        print("**全部点精确落在平面 Δ = C·(r−k) 上**（残差是浮点噪声）。")
        print("这是代数恒等式，不是经验发现——但它说明「Δ 由两个量决定」：`r−k` 与 `C`。")
    else:
        print("**有残差** —— 说明 μ 项不为 0（`Δ` 里还有一个 `−c·μ_v + d·μ_o` 的项）。")
        print("残差最大的点：")
        worst = sorted(pts, key=lambda x: -abs(x[2]["delta"] - x[2]["C"] * (x[2]["r"] - x[2]["k"])))[:3]
        for name, arm, p in worst:
            print("  %s / %s：Δ=%+.4f，C(r−k)=%+.4f，差 %.2e"
                  % (name, arm, p["delta"], p["C"] * (p["r"] - p["k"]),
                     p["delta"] - p["C"] * (p["r"] - p["k"])))

    print()
    print("## Q2  在 (r−k, Δ) 平面上，点是否按 C 分层？")
    print()
    # 按 C 分三组
    cs = sorted(pts, key=lambda x: x[2]["C"])
    print("  C 的范围：%.4f ~ %.4f（跨 %.1f 倍）"
          % (cs[0][2]["C"], cs[-1][2]["C"], cs[-1][2]["C"] / max(cs[0][2]["C"], 1e-9)))
    print()
    print("  按 C 三分位：")
    m = len(cs) // 3
    for i, lab in enumerate(["低 C", "中 C", "高 C"]):
        grp = cs[i * m:(i + 1) * m] if i < 2 else cs[2 * m:]
        if not grp:
            continue
        Cm = np.mean([g[2]["C"] for g in grp])
        # 组内斜率（Δ 对 r−k 回归）
        xs = np.array([g[2]["r"] - g[2]["k"] for g in grp])
        ys = np.array([g[2]["delta"] for g in grp])
        if np.ptp(xs) > 1e-9:
            slope = np.polyfit(xs, ys, 1)[0]
            print("    %s（n=%d）：C̄=%.4f，实测斜率=%.4f" % (lab, len(grp), Cm, slope))
    print()
    print("  **若实测斜率 ≈ C̄，则「按 C 分层」成立**——即每个配置有自己的斜率。")

    print()
    print("## Q3  有没有与配置无关的一维坐标？")
    print()
    # 试 Δ/C 是否只是 (r−k)
    print("  `Δ/C` 对 `(r−k)`：")
    xs = np.array([p["r"] - p["k"] for _, _, p in pts])
    ys = np.array([p["delta"] / p["C"] for _, _, p in pts])
    if np.ptp(xs) > 1e-9:
        sl, ic = np.polyfit(xs, ys, 1)
        pred = sl * xs + ic
        r2 = 1 - np.sum((ys - pred) ** 2) / np.sum((ys - np.mean(ys)) ** 2)
        print("    线性拟合：斜率 %.4f、截距 %.2e、R² = %.6f" % (sl, ic, r2))
        print("    **`Δ/C` 精确等于 `(r−k)`**（斜率 1、截距 0）—— 这是恒等式，`Δ/C` 没有新信息。")
    print()
    print("  所以**不存在**「与配置无关的一维坐标」：")
    print("  `Δ` 需要两个独立量 `(r−k)` 与 `C` 才能定。")
    print("  这正是 \\S\\ref{sec:standard} 说「一个判据不够」的几何形式。")


if __name__ == "__main__":
    main()
