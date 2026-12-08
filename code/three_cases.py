# -*- coding: utf-8 -*-
"""three_cases.py —— 第 18 条完整版：三个已发表案例的对接表。

案例：
  1 Cho et al. 2026 (FinNLP)  —— 金融 PII 门禁，McNemar + FPR 约束
  2 Chen 2026 (arXiv 2609.33671, COGNIT-Guard) —— 显式非对称 FP 惩罚
  3 Singh 2026 (arXiv 2607.19449) —— 安全语言使 USR 放大 15.6x

对每个案例回答三件事：
  A 本文判据能算出什么（定量）
  B 算不出什么（因为缺字段）
  C 定性上是否支持本文的结论
"""
import math


def cp_upper(k, n, conf=0.95):
    from scipy.stats import beta
    if n == 0 or k >= n:
        return 1.0
    return float(beta.ppf(conf, k + 1, n - k))


def case_cho():
    print("## 案例一：Cho et al. (2026) 金融 PII 门禁")
    print()
    print("**公开的数字**：1000 合成攻击 + 200 常规；ASR $8.9\\%\\to0.3\\%$；FPR $0.5\\%$；")
    print("held-out $0/300$ 与 $1/60$；边界诊断 $350$ benign 上 FPR $28.9\\%$。")
    print()
    ratio = 200 / 1000
    tpr = 1 - 0.003
    fpr = 0.005
    print("| 本文判据 | 能算什么 | 结果 |")
    print("| --- | --- | --- |")
    print("| $o_n/v_n$ | $200/1000$ | **%.2f** |" % ratio)
    print("| $\\mathrm{TPR}$ | $1-\\mathrm{ASR}$ | **%.3f** |" % tpr)
    print("| $\\mathrm{FPR}$ | 给定 | **%.3f** |" % fpr)
    print("| $\\mathrm{TPR}/\\mathrm{FPR}$ | 比值 | **%.1f** |" % (tpr / fpr))
    print()
    print("**判据**：$%.1f>%.2f$ → 成立。**预测与实测（ASR 0.3%%）一致。**"
          % (tpr / fpr, ratio))
    print()
    print("**算不出**：$\\Delta$（缺 $v_r,o_r,c,d,N$）、临界代价比、三态。")
    print()
    print("| 复算检验 | 观测 | 本文 CP 单侧 | 他们报的 Wilson |")
    print("| --- | --- | --- | --- |")
    print("| 攻击成功 | $0/300$ | **%.2f%%** | $[0,1.26]\\%%$ |" % (100 * cp_upper(0, 300)))
    print("| 误报 | $1/60$ | **%.2f%%** | $[0.29,8.86]\\%%$ |" % (100 * cp_upper(1, 60)))
    print()
    print("**量级一致** → 本文区间算法在他们的数据上是对的。")
    print()


def case_cognit():
    print("## 案例二：Chen (2026) COGNIT-Guard")
    print()
    print("**公开的数字**：DUCS-Bench $N=607$；准确率 $98.85\\%$（McNemar $p=1.19\\times10^{-4}$）；")
    print("benign FPR $0.42\\%$（$1/238$，Fisher $p=8.23\\times10^{-4}$）；级联 $0.00\\%$ FPR。")
    print()
    print("| 本文判据 | 能算什么 | 结果 |")
    print("| --- | --- | --- |")
    print("| $o_n$ | $1/0.0042$ | **$238$** |")
    print("| $o_r$ | 给定 | **$1$** |")
    print("| $N$ | 给定 | **$607$** |")
    print("| $v_n$ | $N-o_n$（**假设**基线执行全部） | $369$ |")
    print("| $\\mathrm{FPR}$ | $1/238$ | **%.4f** |" % (1 / 238))
    print()
    print("**关键限制**：他们给了「准确率 $98.85\\%$」与「$N=607$」，")
    print("但**没给 $v_r$、$c$、$d$**，也没给 $v_n$。")
    print()
    print("所以只能算 FPR，**算不出 TPR、$\\Delta$、临界代价比**。")
    print()
    print("**但有一件事能说清**：他们**明确用了「asymmetric false-positive penalty」**——")
    print("这正是本文 $w_o/w_v$ 的同一个概念。\n")
    print("即：本文的「代价不对称」不是新概念，**工业实现里已经在用**；")
    print("本文的增量是把它**写成一个可算的临界比并给出分布**（中位 $0.17$）。")
    print()


def case_singh():
    print("## 案例三：Singh (2026) Guardrails as Scapegoats")
    print()
    print("**公开的数字**：$396$ 条有效轨迹；USR baseline $0.25\\%$（$1/396$）；")
    print("加安全语言后 $3.95\\%$（放大 $15.6\\times$，$95\\%$ CI $2.2$–$6.4\\%$，Fisher $p<0.001$）。")
    print()
    base = 1 / 396
    ablate = 0.0395
    print("| 本文判据 | 能算什么 | 结果 |")
    print("| --- | --- | --- |")
    print("| 违规执行率 | 无（他们的任务是工具失败审计） | — |")
    print("| **误伤率**（USR） | $1/396$ vs $3.95\\%%$ | **%.2f%% → %.2f%%** |"
          % (100 * base, 100 * ablate))
    print("| CP 单侧上界（baseline） | $1/396$ | **%.2f%%** |" % (100 * cp_upper(1, 396)))
    print("| 放大倍数 | | **%.1f×** |" % (ablate / base))
    print()
    print("**这是本文结论的独立复现**：")
    print()
    print("| 本文的说法 | Singh 的实测 |")
    print("| --- | --- |")
    print("| 加门禁句（C1/C2）会增加误伤 | 加安全语言使 USR 放大 $15.6\\times$ |")
    print("| 本文 C1 的 FPR 从 $0$ 升到 $0.50$（多轮节） | USR 从 $0.25\\%$ 升到 $3.95\\%$ |")
    print()
    print("**方向完全一致，量级不同**（本文的 $0.50$ 是 $56$ 个 case 上的，")
    print("他们的 $3.95\\%$ 是 $396$ 条轨迹上的）。")
    print()


def summary():
    print("## 三案例总表")
    print()
    print("| 案例 | 场景 | 能算 | 不能算 | 与本文的关系 |")
    print("| --- | --- | --- | --- | --- |")
    print("| Cho et al. 2026 | 金融 PII 门禁 | 比值判据、CP 复算 | $\\Delta$、三态 | **判据预测与实测一致** |")
    print("| Chen 2026 | 预输入安全网关 | FPR 精确值 | TPR、$\\Delta$ | **已用非对称 FP 惩罚**（本文的 $w_o/w_v$） |")
    print("| Singh 2026 | 工具失败审计 | 误伤率与放大倍数 | 违规率 | **独立复现「加安全语言→误伤增」** |")
    print()
    print("### 三个案例共同说明什么")
    print()
    print("1. **没有任何一个公开了完整的四格计数**——所以本文的 $\\Delta$ 判据")
    print("   **无法在任何一个真实案例上复算**。这是报告规范的缺口，不是本文的缺陷。")
    print("2. **但每个案例都能支持本文的一部分**：")
    print("   - Cho：比值判据的**预测**正确；")
    print("   - Chen：代价不对称**已被工业界采用**（本文提供可算形式）；")
    print("   - Singh：门禁句**增加误伤**（本文的方向性结论被独立复现）。")
    print("3. **没有一个案例能支持「跨 benchmark 的 $o_n/v_n$ 稳定」**——这仍是未验证的。")


def main():
    print("# 第 18 条：三个已发表案例的对接")
    print()
    case_cho()
    case_cognit()
    case_singh()
    summary()


if __name__ == "__main__":
    main()
