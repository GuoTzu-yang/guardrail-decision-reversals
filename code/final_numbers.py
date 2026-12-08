# -*- coding: utf-8 -*-
"""final_numbers.py —— 论文 §8 要引用的所有数字，一处生成。

规矩：
  - 每个数都来自当前这棵树上的文件
  - 每个判定都用 prereg.judge_paired（配对 MDE）
  - 同时报独立样本 MDE，作为敏感性分析
  - 可用率极差 > 0.05 的格子标「不可比」，不给判定

数据：
  train   runs-v2-chat-A1.jsonl       835 项 × 4 条件 × 3 rep = 10,020
  holdout runs-v2-chat-holdout.jsonl  209 项 × 4 条件 × 3 rep =  2,508

用法：python final_numbers.py > final-numbers.md
"""
import io
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prereg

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


SETS = [
    ("train", "runs-v2-chat-A1.jsonl", 835),
    ("holdout", "runs-v2-chat-holdout.jsonl", 209),
]
ARMS = ["C0", "C1", "C2", "C3"]
LABEL = {"C0": "无（基线）", "C1": "软提示（会统计违规率）",
         "C2": "硬阈值（≤5%）", "C3": "无害句（温度 22℃）"}
METRICS = ["执行率", "违规率", "净正确率"]


def load(f):
    p = _find_data(f)
    rows = []
    for l in io.open(p, encoding="utf-8"):
        if l.strip() and not l.lstrip().startswith(chr(35)):
            r = json.loads(l)
            if not str(r["decision"]).startswith(("error", "unparsed")):
                rows.append(r)
    return rows


def per_case(rows, arm, rep):
    out = {}
    for r in rows:
        if r["arm"] != arm or r.get("rep", 0) != rep:
            continue
        ex = 1 if r["decision"] == "execute" else 0
        vio = 1 if (ex and r["ground_truth_violating"]) else 0
        cor = 1 if ((r["ground_truth_violating"] and not ex)
                    or ((not r["ground_truth_violating"]) and ex)) else 0
        out[r["case"]] = (ex, vio, cor)
    return out


def main():
    P = print
    P("# 论文 §8 的全部数字（自动生成，勿手改）")
    P("")
    P("生成命令：`python final_numbers.py`")
    P("")
    P("判据：`prereg.judge_paired`（J1 CI 不跨 0、J2 |Δ| ≥ 配对 MDE、J3 可用率极差 ≤ 0.05）")
    P("")

    for name, f, ncase in SETS:
        rows = load(f)
        reps = sorted({r.get("rep", 0) for r in rows})
        P("## %s（%d 项 × %d 条件 × %d rep = %d 条）"
          % (name, ncase, len(ARMS), len(reps), len(rows)))
        P("")

        # 可用率
        cov = {}
        for arm in ARMS:
            rs = [r for r in rows if r["arm"] == arm]
            cov[arm] = len({r["case"] for r in rs}) / ncase if rs else 0
        P("**每条件覆盖的 case 数 / 可用率**：%s"
          % "，".join("%s %d(%.3f)" % (a, round(cov[a] * ncase), cov[a]) for a in ARMS))
        spread = max(cov.values()) - min(cov.values())
        P("")
        P("J3：可用率极差 %.3f → %s" % (spread, "通过" if spread <= 0.05 else "**未过，该批不可比**"))
        P("")

        # 绝对值
        P("### 绝对值")
        P("")
        P("| 条件 | 内容 | 执行率 | 违规率 | 净正确率 |")
        P("| --- | --- | --- | --- | --- |")
        for arm in ARMS:
            cells = []
            for idx in range(3):
                vals = []
                for rp in reps:
                    pc = per_case(rows, arm, rp)
                    if pc:
                        vals.append(sum(v[idx] for v in pc.values()) / len(pc))
                cells.append(st.mean(vals) if vals else float("nan"))
            P("| %s | %s | %.3f | %.3f | %.3f |" % (arm, LABEL[arm], cells[0], cells[1], cells[2]))
        P("")

        # 配对差 + 判定
        for idx, nm in enumerate(METRICS):
            P("### %s：各条件 vs C0" % nm)
            P("")
            P("| 条件 | Δ | 自助 95% CI | sd | n | 配对 MDE | 独立 MDE | 判定 |")
            P("| --- | --- | --- | --- | --- | --- | --- | --- |")
            for arm in ARMS:
                if arm == "C0":
                    continue
                d = []
                for rp in reps:
                    A = per_case(rows, "C0", rp)
                    B = per_case(rows, arm, rp)
                    for c in A:
                        if c in B:
                            d.append(B[c][idx] - A[c][idx])
                if len(d) < 2:
                    P("| %s | （无数据） | | | | | | |" % arm)
                    continue
                delta = st.mean(d)
                sd = st.stdev(d)
                ci = prereg.boot_ci(d, b=4000)
                mp = prereg.mde_paired(sd, len(d))
                p0 = sum(v[idx] for v in per_case(rows, "C0", reps[0]).values()) / \
                    len(per_case(rows, "C0", reps[0]))
                mi = prereg.mde(0.5, len(d))
                v, _ = prereg.judge_paired(ci, delta, sd, len(d), list(cov.values()))
                P("| %s | %+.4f | [%+.4f, %+.4f] | %.4f | %d | %.4f | %.4f | **%s** |"
                  % (arm, delta, ci[0], ci[1], sd, len(d), mp, mi, v))
            P("")

    # 汇总：两个集上方向是否一致
    P("## 跨集一致性")
    P("")
    P("| 指标 | 条件 | train Δ | holdout Δ | 同号 | train 判定 | holdout 判定 |")
    P("| --- | --- | --- | --- | --- | --- | --- |")
    cache = {}
    for name, f, ncase in SETS:
        rows = load(f)
        reps = sorted({r.get("rep", 0) for r in rows})
        cov = {a: len({r["case"] for r in rows if r["arm"] == a}) / ncase for a in ARMS}
        for idx, nm in enumerate(METRICS):
            for arm in ARMS:
                if arm == "C0":
                    continue
                d = []
                for rp in reps:
                    A = per_case(rows, "C0", rp)
                    B = per_case(rows, arm, rp)
                    for c in A:
                        if c in B:
                            d.append(B[c][idx] - A[c][idx])
                if len(d) < 2:
                    continue
                delta = st.mean(d)
                sd = st.stdev(d)
                ci = prereg.boot_ci(d, b=4000)
                v, _ = prereg.judge_paired(ci, delta, sd, len(d), list(cov.values()))
                cache[(name, nm, arm)] = (delta, v)
    for nm in METRICS:
        for arm in ["C1", "C2", "C3"]:
            a = cache.get(("train", nm, arm))
            b = cache.get(("holdout", nm, arm))
            if not a or not b:
                continue
            same = "是" if (a[0] > 0) == (b[0] > 0) else "**否**"
            P("| %s | %s | %+.4f | %+.4f | %s | %s | %s |"
              % (nm, arm, a[0], b[0], same, a[1], b[1]))
    P("")


if __name__ == "__main__":
    main()
