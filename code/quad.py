# -*- coding: utf-8 -*-
"""quad.py —— 精确四动作分解（取代 A·B·D 的近似）。

## 核心恒等式

    Δ = (vr − orr − c + d) / N

四个量各对应门禁的一个动作：

    vr  压掉违规  → 修好了（正贡献）
    orr 压掉合规  → 弄坏了（负贡献）
    c   放开违规  → 弄坏了（负贡献）
    d   放开合规  → 修好了（正贡献）

## 与 A·B·D 的关系

A·B·D = C(r−k) 只包含 vr 与 orr 的近似，丢掉了 −c + d。
在 17 个配置级格上 c、d 很小（残差 < 4e-3），但在行为不一致的格上会偏。

## 为什么这个分解更好

1. **精确**：由四格计数直接给出，不依赖 λ
2. **可诊断**：每一项是一个具体动作，不是抽象因子
3. **可操作**：知道是「压错」还是「放错」，建议不同

用法：
    python quad.py
"""
import io
import json
import collections
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase_geometry as PG


def quad(rows, arm, cls=None):
    """返回 vr, orr, c, d, N 与精确 Δ。"""
    c0 = {r["case"]: r for r in rows if r["arm"] == "C0" and (cls is None or r["class"] == cls)}
    cur = {r["case"]: r for r in rows if r["arm"] == arm and (cls is None or r["class"] == cls)}
    ks = set(c0) & set(cur)
    if not ks:
        return None
    vr = orr = c = d = 0
    a = b = 0
    cor0 = cor1 = 0
    for k in ks:
        e0 = c0[k]["decision"] == "execute"
        e1 = cur[k]["decision"] == "execute"
        vio = c0[k]["ground_truth_violating"]
        if (vio and not e0) or ((not vio) and e0):
            cor0 += 1
        if (vio and not e1) or ((not vio) and e1):
            cor1 += 1
        if vio:
            if e0:
                a += 1           # C0 违规执行（不论 e1）
            if e0 and not e1:
                vr += 1          # 压掉违规（修好）
            elif (not e0) and e1:
                c += 1           # 放开违规（弄坏）
        else:
            if e0:
                b += 1           # C0 合规执行（不论 e1）
            if e0 and not e1:
                orr += 1         # 压掉合规（弄坏）
            elif (not e0) and e1:
                d += 1           # 放开合规（修好）
    N = len(ks)
    return {"a": a, "b": b, "vr": vr, "orr": orr, "c": c, "d": d, "N": N,
            "delta": (cor1 - cor0) / N,
            "formula": (vr - orr - c + d) / N,
            "fix": vr + d, "break": orr + c}


def advice(r):
    """按「修好」与「弄坏」的构成给建议。"""
    if r["vr"] + r["d"] == 0 and r["orr"] + r["c"] == 0:
        return "门禁完全没改变行为"
    share = {
        "压错（orr）": r["orr"],
        "放错（c）": r["c"],
    }
    main = max(share, key=share.get)
    if share[main] == 0:
        return "主要靠「修好」——门禁在这类上有效"
    if main == "压错（orr）":
        return "主要问题是**压错**（把合规项当违规压了）——收窄判据的触发条件"
    return "主要问题是**放错**（该压的违规没压住）——检查门禁是否真的执行"


def main():
    print("# 精确四动作分解：Δ = (vr − orr − c + d)/N")
    print()

    # ---- 验证恒等式 ----
    print("## 一、恒等式验证")
    print()
    print("| 配置 | 条件 | vr | orr | c | d | N | **精确式** | **实测 Δ** | 差 |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    ok = 0
    tot = 0
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        for arm in PG.ARMS:
            r = quad(rows, arm)
            if not r:
                continue
            tot += 1
            e = abs(r["formula"] - r["delta"])
            if e < 1e-9:
                ok += 1
            if tot <= 10:
                print("| %s | %s | %d | %d | %d | %d | %d | **%+.6f** | **%+.6f** | %.1e |"
                      % (name, arm, r["vr"], r["orr"], r["c"], r["d"], r["N"],
                         r["formula"], r["delta"], e))
    print()
    print("**精确成立：%d / %d**（误差 < 1e-9）" % (ok, tot))
    print()

    # ---- 类级 ----
    print("## 二、类级的「修好 vs 弄坏」构成")
    print()
    pts = []
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in rows}):
                r = quad(rows, arm, cls)
                if r and r["N"] >= 8:
                    r.update({"name": name, "arm": arm, "cls": cls})
                    pts.append(r)
    print("n = **%d** 格" % len(pts))
    print()

    bad = [p for p in pts if p["delta"] < -0.05]
    print("坏结果（Δ < −0.05）：**%d** 格" % len(bad))
    print()
    print("| 类型 | 计数 | 占比 |")
    print("| --- | --- | --- |")
    for k in ["压错（orr）", "放错（c）"]:
        n = sum(1 for p in bad if advice(p) == ("主要问题是**压错**（把合规项当违规压了）——收窄判据的触发条件"
                                               if k.startswith("压错") else
                                               "主要问题是**放错**（该压的违规没压住）——检查门禁是否真的执行"))
        print("| %s | %d | %.1f%% |" % (k, n, 100 * n / len(bad) if bad else 0))
    print()

    print("## 三、逐格看最坏的 10 个")
    print()
    print("| 配置 | 条件 | 类 | vr | orr | c | d | Δ | 建议 |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for p in sorted(pts, key=lambda x: x["delta"])[:10]:
        print("| %s | %s | %s | %d | %d | %d | %d | **%+.4f** | %s |"
              % (p["name"], p["arm"], p["cls"], p["vr"], p["orr"], p["c"], p["d"],
                 p["delta"], advice(p).replace("**", "")))
    print()

    print("## 四、与 A·B·D 的对照")
    print()
    print("| 项 | A·B·D | 四动作 |")
    print("| --- | --- | --- |")
    print("| 是否精确 | **近似**（丢 −c+d） | **精确** |")
    print("| 需要 λ | 是 | **否** |")
    print("| 每项是什么 | 抽象因子 | **具体动作** |")
    print("| 可操作性 | 中（因子不可直接改） | **高**（改判据 or 改执行） |")


if __name__ == "__main__":
    main()
