# Lesson 2：假设检验与 A/B 测试
# 运行： .venv\Scripts\python.exe 2.2_假设检验练习.py
#
# 数据：data/ab_triage.csv
#   分诊流程优化前后，200 个病人，5 个科室，每科室 40 人（新旧流程各 20）

import numpy as np
import pandas as pd
from scipy import stats
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA = BASE_DIR / "data" / "ab_triage.csv"

df = pd.read_csv(DATA, encoding="utf-8")

old = df[df["组别"] == "旧流程"]["等候时长"]
new = df[df["组别"] == "新流程"]["等候时长"]


# ==========================================================
# 1. 先看描述统计（Lesson 1 的东西）
# ==========================================================
print("=" * 60)
print("1. 两组的基本情况")
print("=" * 60)
print(df.groupby("组别")["等候时长"].agg(["count", "mean", "std"]).round(2))
print()

diff = new.mean() - old.mean()
pct = diff / old.mean() * 100
print(f"差值: {diff:+.2f} 分钟（{pct:+.1f}%）")
print(f"→ 问题：这 2.98 分钟，是流程带来的，还是抽样波动？")
print()


# ==========================================================
# 2. 手算 t 值，再和 scipy 对一下 —— 不把检验当黑箱
# ==========================================================
print("=" * 60)
print("2. t 值不是黑箱：手算 vs scipy")
print("=" * 60)

n_a, n_b = len(old), len(new)
var_a, var_b = old.var(ddof=1), new.var(ddof=1)

# Welch t = 均值差 / 标准误
se = np.sqrt(var_a / n_a + var_b / n_b)
t_manual = (old.mean() - new.mean()) / se

t_scipy, p_scipy = stats.ttest_ind(old, new, equal_var=False)

print(f"标准误 SE      = sqrt(σ₁²/n₁ + σ₂²/n₂)")
print(f"               = sqrt({var_a:.2f}/{n_a} + {var_b:.2f}/{n_b}) = {se:.4f}")
print(f"手算 t         = ({old.mean():.2f} - {new.mean():.2f}) / {se:.4f} = {t_manual:.4f}")
print(f"scipy t        = {t_scipy:.4f}")
print(f"两者一致吗？    {abs(t_manual - t_scipy) < 1e-6}")
print()
print("→ 公式只有一句话：t = 均值差 / 标准误")
print("  分子越大（差得多）→ t 越大；分母越大（波动大/样本少）→ t 越小")
print()


# ==========================================================
# 3. p 值到底是什么意思：用「打乱标签」来感受
# ==========================================================
print("=" * 60)
print("3. p 值 = 「如果没效果」，看到这么大差异的概率")
print("=" * 60)

# 假设 H0 为真：组别和等候时长无关 → 把组别标签随机打乱，差异应该只是噪声
rng = np.random.default_rng(42)
vals = df["等候时长"].to_numpy()
obs = abs(diff)

N_SIM = 2000
cnt = 0
for _ in range(N_SIM):
    perm = rng.permutation(vals)          # 打乱所有 200 个值
    d = perm[:100].mean() - perm[100:].mean()   # 假装前 100 是旧流程
    if abs(d) >= obs:
        cnt += 1

print(f"把 200 个病人随机分成两组，重复 {N_SIM} 次：")
print(f"其中 |均值差| >= {obs:.2f} 分钟 的次数：{cnt}")
print(f"比例 = {cnt / N_SIM:.4f}")
print()
print(f"scipy 算出的 p 值 = {p_scipy:.4f}")
print(f"→ 两个数字很接近。这就是 p 值的含义：")
print(f"   「假如流程根本没用，只有 {p_scipy*100:.1f}% 的概率看到这么大的差异」")
print(f"   因为 {p_scipy*100:.1f}% < 5%，所以认为「运气解释不了」，判为显著。")
print()


# ==========================================================
# 4. 置信区间：比 p 值更有信息量
# ==========================================================
print("=" * 60)
print("4. 95% 置信区间")
print("=" * 60)
ci_low = diff - 1.96 * se
ci_high = diff + 1.96 * se
print(f"差值 = {diff:+.2f} 分钟")
print(f"95% CI = [{ci_low:+.2f}, {ci_high:+.2f}]")
print()
if ci_low < 0 < ci_high:
    print("→ 区间包含 0：不显著")
else:
    print("→ 区间不包含 0：显著")
print(f"→ 但上界只有 {ci_high:+.2f}，离 0 很近。")
print("   最悲观的情况下，改善可能只有 0.14 分钟 —— 基本等于没有。")
print()


# ==========================================================
# 5. 分科室各测一次 —— 多重比较的陷阱
# ==========================================================
print("=" * 60)
print("5. 分科室看：5 次检验的坑")
print("=" * 60)

rows = []
for dept in ["儿科", "眼科", "骨科", "内科", "外科"]:
    d = df[df["科室"] == dept]
    a = d[d["组别"] == "旧流程"]["等候时长"]
    b = d[d["组别"] == "新流程"]["等候时长"]
    t, p = stats.ttest_ind(a, b, equal_var=False)
    rows.append({
        "科室": dept,
        "旧流程": round(a.mean(), 2),
        "新流程": round(b.mean(), 2),
        "差值": round(b.mean() - a.mean(), 2),
        "p值": round(p, 4),
        "显著": "✅" if p < 0.05 else "—",
    })
print(pd.DataFrame(rows).to_string(index=False))
print()
print("→ 5 个科室里有 2 个显著。但注意：")
print("   如果全部都没效果，每个科室仍有 5% 概率误报，")
print(f"   5 个科室至少 1 个误报的概率 = 1-(1-0.05)^5 = {1-(1-0.05)**5:.1%}")
print("   所以「2 个科室显著」完全可能只是噪声。")
print("→ 外科差值还是正的（变慢了），但 p=0.66，同样是噪声。")
print()
print("正确结论：整体有效；分科室样本只有 20 人，不足以判断单个科室。")
print()


# ==========================================================
# 6. 配对 t vs 独立 t：同一个数据，结论相反
# ==========================================================
print("=" * 60)
print("6. 配对 t 为什么更灵敏")
print("=" * 60)
print("场景：10 个科室，优化前 vs 优化后 的平均候诊时长")
print("（配对单位是「科室」，同一个科室自己和自己比）")

rng2 = np.random.default_rng(7)
base = np.array([40, 55, 30, 62, 38, 48, 70, 33, 45, 58], dtype=float)
before = np.round(base + 6 + rng2.normal(0, 2, 10), 1)
after = np.round(base + rng2.normal(0, 2, 10), 1)

t_pair, p_pair = stats.ttest_rel(before, after)
t_ind, p_ind = stats.ttest_ind(before, after, equal_var=False)

print()
print(pd.DataFrame({
    "科室": [f"科室{i+1}" for i in range(10)],
    "优化前": before,
    "优化后": after,
    "变化": np.round(after - before, 1),
}).to_string(index=False))
print()
print(f"均值：{before.mean():.2f} → {after.mean():.2f}，差 {(after-before).mean():+.2f} 分钟")
print()
print(f"{'做法':<12}{'t':>8}{'p':>10}   结论")
print(f"{'配对 t':<12}{t_pair:>8.2f}{p_pair:>10.5f}   {'显著 ✅' if p_pair<0.05 else '不显著'}")
print(f"{'独立样本 t':<10}{t_ind:>8.2f}{p_ind:>10.5f}   {'显著 ✅' if p_ind<0.05 else '不显著 ❌'}")
print()
print("→ 同一份数据、同一个差值，结论相反。")
print("   因为科室之间差异巨大（30~70 分钟），独立样本检验把这个噪声算进了分母，")
print("   把真实信号淹没了。配对检验只看「每个科室自己的变化」，噪声被消掉。")
print()


# ==========================================================
# 7. 辛普森悖论：总体结论和分层结论相反
# ==========================================================
print("=" * 60)
print("7. 辛普森悖论")
print("=" * 60)
print("构造：新流程主要用在重症患者身上，旧流程主要用在轻症患者身上。")
print()

# 分层数据：每格 = (人数, 平均候诊)
simpson = pd.DataFrame([
    {"分层": "轻症", "组别": "旧流程", "人数": 180, "均值": 20},
    {"分层": "轻症", "组别": "新流程", "人数": 20,  "均值": 15},
    {"分层": "重症", "组别": "旧流程", "人数": 20,  "均值": 60},
    {"分层": "重症", "组别": "新流程", "人数": 180, "均值": 55},
])
print(simpson.to_string(index=False))
print()

print("分层看：")
for layer in ["轻症", "重症"]:
    s = simpson[simpson["分层"] == layer].set_index("组别")
    print(f"  {layer}：旧 {s.loc['旧流程','均值']} → 新 {s.loc['新流程','均值']} 分钟"
          f"（新流程快 {s.loc['旧流程','均值'] - s.loc['新流程','均值']} 分钟）")
print("  → 两个分层里，新流程都更好 ✅")
print()

print("总体看（按人数加权平均）：")
tot = simpson.copy()
tot["总时长"] = tot["人数"] * tot["均值"]
overall = tot.groupby("组别")[["总时长", "人数"]].sum()
overall["平均候诊"] = (overall["总时长"] / overall["人数"]).round(1)
print(overall[["人数", "总时长", "平均候诊"]].to_string())
print()
print("→ 总体：旧流程 24.0 分钟，新流程 51.0 分钟，旧流程好一倍多 ✅")
print()
print("矛盾的原因：新流程那组 90% 是重症（本来候诊就长），")
print("旧流程那组 90% 是轻症。两组的「构成」根本不可比。")
print()
print("教训：对比两组前，先检查两组的构成是否可比。不可比就分层看。")
print()


# ==========================================================
# 8. 收口：报数模板
# ==========================================================
print("=" * 60)
print("8. 汇报模板")
print("=" * 60)
print(f"""
「优化后平均候诊从 {old.mean():.1f} 分钟降到 {new.mean():.1f} 分钟，降幅 {abs(pct):.1f}%。
  统计检验 p={p_scipy:.3f}，差异显著；
  但 95% 置信区间是 [{ci_low:.1f}, {ci_high:.1f}] 分钟，改善幅度可能很小。
  分科室看，儿科和眼科改善明显（约 6 分钟），但每科室只有 20 人，样本不足。
  建议：全院推广，同时扩大样本量到每科室 100 人以上，再做一次评估。」
""")
print("结构 = 结论 + 数字 + 局限 + 建议")
