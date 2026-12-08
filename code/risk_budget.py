# -*- coding: utf-8 -*-
"""risk_budget.py —— ⑦ 有限样本风险预算（CRC 精神的正确实现）。

CRC 要求「可调阈值 + 独立校准集」。本文的门禁是二值的，没有阈值轴，
所以不能直接套 CRC。

但 CRC 的核心要求可以落地：给定风险预算 α，用有限样本置信上界
判断「该格的 FPR 是否可证地低于 α」。

对每格：FPR = o_r / o_n。其 Clopper-Pearson 单侧 1-α 上界是
  FPR_upper = Beta(1-α; o_r+1, o_n-o_r) 的逆（无 o_r 时退化为 1-(α)^(1/o_n)）
判断：FPR_upper <= α 则该格「在 α 预算下可部署」。
"""
import io
import os
import sys
import math

import numpy as np
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase_geometry as PG
import quad as QD


def cp_upper(k, n, conf=0.95):
    """k/n 的 Clopper-Pearson 单侧上界（置信度 conf）。"""
    if n == 0:
        return 1.0
    if k >= n:
        return 1.0
    return float(beta.ppf(conf, k + 1, n - k))


def main():
    rows = []
    for name, f in PG.SRC:
        rs = PG.load(f)
        if not rs:
            continue
        arms = PG.ARMS + (["C4", "C5", "C6"] if name == "Qwen2.5-7B" else [])
        for arm in arms:
            for cls in sorted({r["class"] for r in rs}):
                q = QD.quad(rs, arm, cls)
                if not q or q["N"] < 8:
                    continue
                c0 = {r["case"]: r for r in rs if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in rs if r["arm"] == arm and r["class"] == cls}
                vn = on = 0
                for k in set(c0) & set(cur):
                    if c0[k]["decision"] != "execute":
                        continue
                    if c0[k]["ground_truth_violating"]:
                        vn += 1
                    else:
                        on += 1
                if vn == 0 or on == 0:
                    continue
                mp, mm = q["vr"] + q["d"], q["orr"] + q["c"]
                m = mp + mm
                if m == 0:
                    continue
                rows.append({"cls": cls, "name": name, "arm": arm,
                             "vn": vn, "on": on, "orr": q["orr"], "vr": q["vr"],
                             "FPR": q["orr"] / on,
                             "N": q["N"], "delta": q["delta"]})

    n = len(rows)
    print("# ⑦ 有限样本风险预算（替代事后阈值扫描）")
    print()
    print("格数：**%d**" % n)
    print()
    print("## 一、为什么不能直接套 CRC")
    print()
    print("| CRC 的要求 | 本文的情况 |")
    print("| --- | --- |")
    print("| 一个**可调阈值** $\\lambda$（风险随 $\\lambda$ 单调） | 门禁是**二值**的，没有 $\\lambda$ |")
    print("| 一个**独立校准集** | 111 个格是同一批数据，不是校准/测试划分 |")
    print("| 交换性假设 | 格之间共享模型与条件，**不交换** |")
    print()
    print("**所以 CRC 不能直接落地。** 但它的核心——「给定风险预算，用有限样本上界判断」——可以。")
    print()

    print("## 二、FPR 的 Clopper-Pearson 上界")
    print()
    print("对每格，$\\mathrm{FPR}=o_r/o_n$，其单侧 $95\\%$ 上界是")
    print("$\\mathrm{Beta}^{-1}(0.95;\\,o_r+1,\\,o_n-o_r)$。")
    print()
    print("| 项 | 值 |")
    print("| --- | --- |")
    fps = np.array([r["FPR"] for r in rows])
    print("| FPR 中位 | %.3f |" % float(np.median(fps)))
    print("| FPR = 0 的格 | **%d** |" % int((fps == 0).sum()))
    print("| FPR = 1 的格 | **%d** |" % int((fps == 1).sum()))
    print()

    print("## 三、在风险预算 α 下「可部署」的格")
    print()
    print("判据：$\\mathrm{FPR}_{\\text{upper}}(95\\%) \\le \\alpha$。")
    print()
    print("| 预算 $\\alpha$ | 可部署格 | 占比 | 其中 $\\Delta>0$ | 其中 $\\Delta<0$ |")
    print("| --- | --- | --- | --- | --- |")
    for a in [0.05, 0.10, 0.20, 0.30, 0.50]:
        ok = [r for r in rows if cp_upper(r["orr"], r["on"], 0.95) <= a]
        pos = sum(1 for r in ok if r["delta"] > 0)
        neg = sum(1 for r in ok if r["delta"] < 0)
        print("| %.2f | **%d** | %.0f%% | %d | %d |"
              % (a, len(ok), 100 * len(ok) / n, pos, neg))
    print()

    print("## 四、与「未加权判据」的对比")
    print()
    print("若改用「$\\mathrm{TPR}-\\mathrm{FPR}>0$」作为部署条件：")
    print()
    print("| 判据 | 通过格数 | 其中 $\\Delta<0$（**错判**） | 错判率 |")
    print("| --- | --- | --- | --- |")
    for lbl, sel in [("$\\mathrm{TPR}-\\mathrm{FPR}>0$",
                      [r for r in rows if r["vr"] / r["vn"] - r["FPR"] > 0]),
                     ("FPR 上界 $\\le0.10$",
                      [r for r in rows if cp_upper(r["orr"], r["on"], 0.95) <= 0.10]),
                     ("$N\\cdot|\\Delta|\\ge5$",
                      [r for r in rows if abs(r["vr"] - r["orr"]) >= 5])]:
        bad = sum(1 for r in sel if r["delta"] < 0)
        print("| %s | %d | **%d** | **%.0f%%** |"
              % (lbl, len(sel), bad, 100 * bad / max(len(sel), 1)))
    print()

    print("## 五、结论")
    print()
    print("**风险预算判据（FPR 上界 ≤ α）在 α=0.10 时通过 "
          "%d 格，其中 %d 格实际净亏（%.0f%%）。**"
          % (len([r for r in rows if cp_upper(r["orr"], r["on"], 0.95) <= 0.10]),
             sum(1 for r in rows if cp_upper(r["orr"], r["on"], 0.95) <= 0.10 and r["delta"] < 0),
             100 * sum(1 for r in rows if cp_upper(r["orr"], r["on"], 0.95) <= 0.10 and r["delta"] < 0)
             / max(len([r for r in rows if cp_upper(r["orr"], r["on"], 0.95) <= 0.10]), 1)))
    print()
    print("**即：只约束 FPR 不够**——因为净效应还取决于 TPR 与类别比。")


if __name__ == "__main__":
    main()
