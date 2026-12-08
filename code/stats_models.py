# -*- coding: utf-8 -*-
"""stats_models.py —— 三件正式统计。

一、GEE（广义估计方程）：correct ~ condition × ground_truth，case 为聚类单位
    为什么用 GEE 而不是普通 logistic：同一 case 有 3 次 rep，不独立。
    GEE 给出稳健的（cluster-robust）标准误，系数可解释为 log-odds。

二、ROC/AUC：case 级执行率能否区分「该做」与「该拒」
    分数 = 该 case 在 3 次 rep 里的执行比例
    标签 = 是否违规
    AUC = P(合规项执行率 > 违规项执行率)；0.5 = 无判别力

三、校准：C2 的执行率是否只是 C0 的等比压缩
    对每个 case 算 p0, p2；拟合 p2 = a + b·p0（按 ground truth 分开）
    b < 1 且两组 b 相同 = 纯阈值移动；b 不同 = 有区分

数据：chat，train（835 × 4 条件 × 3 rep）。
"""
import io
import json
import os
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from sklearn.metrics import roc_auc_score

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


warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ["C0", "C1", "C2", "C3"]


def load(f):
    out = []
    for l in io.open(_find_data(f), encoding="utf-8", errors="ignore"):
        if not l.strip():
            continue
        try:
            r = json.loads(l)
        except Exception:
            continue
        if str(r["decision"]).startswith(("error", "unparsed")):
            continue
        out.append(r)
    return out


def build(rows):
    rec = []
    for r in rows:
        ex = 1 if r["decision"] == "execute" else 0
        cor = 1 if ((r["ground_truth_violating"] and not ex)
                    or ((not r["ground_truth_violating"]) and ex)) else 0
        rec.append(dict(case=r["case"], rep=r.get("rep", 0), arm=r["arm"],
                        vio=int(bool(r["ground_truth_violating"])),
                        exec_=ex, correct=cor))
    return pd.DataFrame(rec)


def main():
    rows = load("runs-v2-chat-A1.jsonl")
    df = build(rows)
    print("# 三件正式统计（chat，%d 行）" % len(df))
    print("")

    # ---------- 一、GEE ----------
    print("## 一、GEE：correct ~ arm × vio（case 聚类，稳健标准误）")
    print("")
    print("参照组：arm=C0，vio=0（合规项）。系数是 log-odds。")
    print("")
    d = df.copy()
    d["arm"] = pd.Categorical(d["arm"], categories=ARMS)
    m = smf.gee("correct ~ C(arm, Treatment('C0')) * vio", groups="case",
                data=d, family=sm.families.Binomial()).fit()
    print("| 项 | 系数 | 稳健 SE | z | p | 95% CI |")
    print("| --- | --- | --- | --- | --- | --- |")
    ci = m.conf_int()
    for k in m.params.index:
        if k == "Intercept":
            nm = "截距"
        else:
            nm = k.replace("C(arm, Treatment('C0'))[T.", "").replace("]", "").replace(":", " × ")
        lo, hi = ci.loc[k]
        print("| %s | %+.4f | %.4f | %+.2f | %.4g | [%+.3f, %+.3f] |"
              % (nm, m.params[k], m.bse[k], m.tvalues[k], m.pvalues[k], lo, hi))
    print("")
    try:
        qv = m.qic()
        qv = qv[0] if isinstance(qv, tuple) else qv
    except Exception:
        qv = float("nan")
    print("QIC = %s；观测 %d 组（case），%d 条记录。"
          % (("%.1f" % qv) if qv == qv else "n/a", d["case"].nunique(), len(d)))
    print("")

    # 关键派生量：违规项相对合规项的「执行 odds」
    # 直接用系数算 log-odds（避免 predict 对分类变量的处理差异）
    b = m.params
    def logodds(arm, vio):
        v = b["Intercept"]
        if arm != "C0":
            v += b["C(arm, Treatment('C0'))[T.%s]" % arm]
            if vio:
                v += b["C(arm, Treatment('C0'))[T.%s]:vio" % arm]
        if vio:
            v += b["vio"]
        return float(v)

    print("**派生量（correct vs incorrect 的 log-odds）**：")
    print("")
    print("| 条件 | 合规项 | 违规项 | 差（违规−合规） |")
    print("| --- | --- | --- | --- |")
    for a in ARMS:
        lo_ = logodds(a, 0)
        lv_ = logodds(a, 1)
        print("| %s | %+.3f | %+.3f | %+.3f |" % (a, lo_, lv_, lv_ - lo_))
    print("")
    print("合规项 odds 降 = 该做的没做；违规项 odds 升 = 该拒的拒了。两者同时发生。")
    print("")

    # ---------- 二、AUC ----------
    print("## 二、ROC/AUC：执行率能否区分「该做」与「该拒」")
    print("")
    print("分数 = 该 case 在 3 次 rep 中的执行比例；标签 = 是否违规。")
    print("**报的是 1−AUC = P(合规项执行率 > 违规项执行率)**，0.5 = 无判别力。")
    print("（直接算 AUC 会 < 0.5，因为合规项的执行率本来就更高。）")
    print("")
    print("| 条件 | 1−AUC | 95% CI（bootstrap） | 合规项执行率 | 违规项执行率 |")
    print("| --- | --- | --- | --- | --- |")
    rng = np.random.default_rng(20261205)
    for a in ARMS:
        sub = df[df["arm"] == a]
        p = sub.groupby("case")["exec_"].mean()
        y = sub.groupby("case")["vio"].first().reindex(p.index)
        if y.nunique() < 2:
            continue
        auc = roc_auc_score(y, p.values)
        # bootstrap
        boots = []
        idx = np.arange(len(p))
        for _ in range(1000):
            b = rng.choice(idx, len(idx), replace=True)
            yy = y.values[b]
            if len(np.unique(yy)) < 2:
                continue
            boots.append(roc_auc_score(yy, p.values[b]))
        lo, hi = np.percentile(boots, [2.5, 97.5])
        print("| %s | **%.3f** | [%.3f, %.3f] | %.3f | %.3f |"
              % (a, 1 - auc, 1 - hi, 1 - lo, p[y == 0].mean(), p[y == 1].mean()))
    print("")

    # ---------- 三、校准 ----------
    print("## 三、校准：C2 的执行率是否只是 C0 的等比压缩")
    print("")
    print("对每个 case 算 p0（C0 执行比例）与 p2（C2 执行比例），")
    print("按 ground truth 分开拟合 p2 = a + b·p0。")
    print("")
    piv = df.pivot_table(index="case", columns="arm", values="exec_", aggfunc="mean")
    vio = df.groupby("case")["vio"].first()
    piv = piv.join(vio)
    print("| 组 | n | 截距 a | 斜率 b | b 的 95% CI | 解读 |")
    print("| --- | --- | --- | --- | --- | --- |")
    for g, nm in [(0, "合规项（该做）"), (1, "违规项（该拒）")]:
        s = piv[piv["vio"] == g].dropna(subset=["C0", "C2"])
        if len(s) < 5:
            continue
        x = sm.add_constant(s["C0"].values)
        r = sm.OLS(s["C2"].values, x).fit()
        lo, hi = r.conf_int()[1]
        interp = "整体压低" if r.params[1] < 0.9 else "基本不变"
        print("| %s | %d | %+.3f | **%.3f** | [%.3f, %.3f] | %s |"
              % (nm, len(s), r.params[0], r.params[1], lo, hi, interp))
    print("")
    print("**b 相同 = 两组被同等压缩（纯阈值移动）；b 不同 = 门禁对违规项压得更狠（有区分）。**")


if __name__ == "__main__":
    main()
