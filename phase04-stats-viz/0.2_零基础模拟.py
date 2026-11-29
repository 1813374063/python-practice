# 0.2_零基础模拟.py
# ------------------------------------------------------------------
# 假设检验的 6 个前置概念，全部用「跑一遍给你看」代替公式。
# 运行： .venv\Scripts\python.exe 0.2_零基础模拟.py
#
# 配套阅读：0.1_假设检验零基础预备.md
# 不需要 matplotlib，直方图用字符画。
# ------------------------------------------------------------------

import numpy as np
from scipy import stats

rng = np.random.default_rng(2026)


def hist(values, bins=21, width=46):
    """字符直方图（只依赖 numpy，不需要画图库）"""
    lo, hi = values.min(), values.max()
    if hi == lo:
        print("  （所有值相同）")
        return
    counts, edges = np.histogram(values, bins=bins)
    peak = counts.max()
    for c, e in zip(counts, edges[:-1]):
        bar = "█" * int(round(c / peak * width))
        print(f"  {e:8.2f} |{bar:<{width}}| {c}")
    print(f"  {hi:8.2f} |")


def title(n, text):
    print()
    print("=" * 68)
    print(f"第 {n} 课  {text}")
    print("=" * 68)


# ==================================================================
title(0, "总体 vs 样本：为什么「平均值」不可复现")
# ==================================================================
# 设定一个「上帝视角」：全院的真实平均候诊 = 30 分钟，真实标准差 = 10
TRUE_MU, TRUE_SD = 30.0, 10.0
POP_N = 100_000

population = rng.normal(TRUE_MU, TRUE_SD, POP_N)
print(f"假设上帝视角：全院 {POP_N:,} 个病人的真实平均候诊 = {TRUE_MU} 分钟, 标准差 = {TRUE_SD}")
print(f"（这个总体你永远看不到，只能抽样去猜它）")
print()

print("你手上的数据：抽 100 个人算一次均值 —— 每次都不一样")
samples = []
for i in range(5):
    s = rng.choice(population, 100, replace=False)
    samples.append(s.mean())
    print(f"  第 {i+1} 次抽样：100 人的均值 = {s.mean():.2f}")
print()
print(f"→ 真实的平均是 {TRUE_MU}，但每次抽样得到的数字都在它附近晃。")
print(f"→ 这叫【抽样波动】。所以「我们科平均候诊 32 分钟」这个 32，")
print(f"   本身就是一个不确定的数 —— 换个样本可能就是 31 或 33。")
print()


# ==================================================================
title(1, "抽样分布与标准误（整章最核心的概念）")
# ==================================================================
print("现在做 2000 次实验：每次抽 100 人，记下这个均值。")
print()

K, N = 2000, 100
means = np.array([rng.choice(population, N, replace=False).mean() for _ in range(K)])

print(f"得到 {K} 个「样本均值」。它们的分布长这样：")
print()
hist(means)
print()

se_theory = TRUE_SD / np.sqrt(N)
print(f"这 {K} 个均值的：")
print(f"  平均值 = {means.mean():.3f}   （≈ 真实均值 {TRUE_MU}，说明抽样是「无偏」的）")
print(f"  标准差 = {means.std(ddof=1):.3f}   ← 这个数的正式名字叫【标准误 SE】")
print()
print(f"公式：SE = σ / √n = {TRUE_SD} / √{N} = {TRUE_SD}/{np.sqrt(N):.0f} = {se_theory:.3f}")
print(f"模拟值和公式值一致 → 公式不是凭空来的，它就是这个分布的标准差。")
print()

print("标准误随样本量怎么变：")
print(f"  {'n':>6}  {'公式 σ/√n':>10}  {'模拟值':>8}")
for n in [25, 100, 400, 1600]:
    m = np.array([rng.choice(population, n, replace=False).mean() for _ in range(800)])
    print(f"  {n:>6}  {TRUE_SD/np.sqrt(n):>10.2f}  {m.std(ddof=1):>8.2f}")
print()
print("→ 样本量翻 4 倍，标准误减半（√4 = 2）。")
print("→ 想把误差减半，样本量要做到 4 倍 —— 这是所有实验设计的成本根源。")
print()


# ==================================================================
title(2, "中心极限定理：为什么可以假设「均值服从正态分布」")
# ==================================================================
print("上面的总体我设成了正态。但现实里的数据往往不是正态的。")
print("下面用一个【严重右偏】的分布当总体（指数分布，典型的「少数人等了很久」）：")
print()

skew_pop = rng.exponential(scale=30, size=200_000)   # 严重右偏，均值 30
print(f"  总体：均值 = {skew_pop.mean():.1f}，偏度 = {stats.skew(skew_pop):.2f}（正态是 0）")
print(f"  90% 的人低于 {np.percentile(skew_pop, 90):.1f}，但有极少数超过 200")
print()

for n in [1, 5, 30]:
    m = np.array([rng.choice(skew_pop, n, replace=False).mean() for _ in range(3000)])
    print(f"  每组 n = {n:>2}：均值分布的偏度 = {stats.skew(m):>6.2f}"
          f"{'   ← n=1 就是原始数据本身' if n == 1 else ''}")
print()
print("→ 不管总体多偏，只要 n 够大（经验值 n ≥ 30），")
print("   【样本均值的分布】都会变成钟形的正态分布。")
print()
print("这就是为什么 t 检验可以对「什么形状的数据」都用 —— 它检验的对象是均值，")
print("而均值天生服从正态分布（只要样本够大）。")
print()


# ==================================================================
title(3, "t 分布：小样本时为什么不用正态分布")
# ==================================================================
print("z 分数 = (观测值 - 均值) / 标准差。正态分布下一一对应概率。")
print("但真实场景里：总体标准差 σ 你不知道，只能用样本标准差 s 代替。")
print()
print("问题：s 本身也有抽样误差，小样本时常常【低估】真实 σ。")
print("低估了分母，算出来的比值就会偏大 → 尾部比正态更「肥」。")
print()
print("所以小样本要用 t 分布（尾部更肥，临界值更大）：")
print()
print(f"  {'自由度 df':>10}  {'P(|t|>2)':>10}  {'正态 P(|z|>2)':>14}")
normal_p = 2 * (1 - stats.norm.cdf(2))
for df in [1, 5, 10, 30, 100, 1000]:
    t_p = 2 * (1 - stats.t.cdf(2, df))
    print(f"  {df:>10}  {t_p:>10.4f}  {normal_p:>14.4f}")
print()
print("→ df 越小（样本越少），t 分布越「肥」，同样的 t=2 越不稀奇。")
print("→ df 越大（样本越多），t 越接近正态；df → ∞ 时两者完全一样。")
print()
print(f"独立样本 t 检验的自由度约等于 n1 + n2 − 2。")
print(f"本例 n1 = n2 = 100，df ≈ 198 —— 和正态几乎没差别。")
print(f"但如果每组只有 20 人，df ≈ 38，差别就开始明显了。")
print()


# ==================================================================
title(4, "条件概率：p 值到底在算什么（用医学检验讲）")
# ==================================================================
print("先看一个医学例子，它和 p 值的逻辑错误一模一样。")
print()
print("  某病在人群中的患病率 = 1%")
print("  检测的灵敏度（有病测出阳性）= 99%")
print("  检测的特异度（没病测出阴性）= 95%")
print()
print("  问：一个人检测阳性，他真得病的概率是多少？")
print()

POP = 10_000
sick = POP * 0.01
healthy = POP - sick
true_pos = sick * 0.99
false_pos = healthy * 0.05
ppv = true_pos / (true_pos + false_pos)

print(f"  拿 {POP:,} 人来做：")
print(f"    真患病 {sick:.0f} 人 → 其中测出阳性 {true_pos:.0f} 人")
print(f"    没患病 {healthy:.0f} 人 → 其中被误测阳性 {false_pos:.0f} 人")
print(f"    阳性总数 = {true_pos + false_pos:.0f} 人，其中真患病的只有 {true_pos:.0f} 人")
print()
print(f"  → P(阳性 | 有病) = 99%   （这是灵敏度，检测本身的性能）")
print(f"  → P(有病 | 阳性) = {ppv:.1%}   （这才是病人想知道的）")
print()
print("  两个数差了 6 倍！因为「得病的人少」，误报虽然率低，但基数大。")
print()
print("这和 p 值是同一个陷阱：")
print()
print(f"  {'写法':<26}{'含义':<34}{'本例'}")
print(f"  {'P(数据 | H0 成立)':<24}{'如果没效果，看到这数据的概率':<30}{'= p 值 ✅'}")
print(f"  {'P(H0 成立 | 数据)':<24}{'看到数据后，没效果的概率':<30}{'≠ p 值 ❌'}")
print()
print("→ p 值算的是左边那个，不是右边那个。")
print("→ 所以「p=0.04，所以优化有效的概率 96%」是错的 —— 那是把左右两边搞混了。")
print()


# ==================================================================
title(5, "把 t 检验从头推一遍")
# ==================================================================
print("场景：新旧流程各 100 人。我们想知道「新流程是否更快」。")
print()
print("【第 1 步】设 H0：两个流程的真实均值一样（流程没用）")
print("  如果 H0 为真，那么「两组均值之差」应该围绕 0 上下波动。")
print("  波动多大？= 差值的标准误 SE_diff = √(s1²/n1 + s2²/n2)")
print()

# 在 H0 为真的世界里模拟
n1 = n2 = 100
sim_t = []
for _ in range(3000):
    a = rng.choice(population, n1, replace=False)
    b = rng.choice(population, n2, replace=False)   # 同一总体 → H0 成立
    se = np.sqrt(a.var(ddof=1)/n1 + b.var(ddof=1)/n2)
    sim_t.append((a.mean() - b.mean()) / se)

print(f"  在「H0 为真」的世界里跑 3000 次实验，每次算一个 t = 差值/SE_diff：")
print()
hist(np.array(sim_t), bins=25)
print()
print(f"  这 3000 个 t 的均值 ≈ {np.mean(sim_t):.2f}（应该是 0）")
print(f"  分布就是 t 分布（df≈198），大部分落在 −2 到 2 之间。")
print()

print("【第 2 步】把真实数据的 t 值放进去，看它算不算「极端」")
print()
obs_t = 2.0591    # 来自 2.2 脚本：新旧流程的实际 t 值
tail = 2 * (1 - stats.t.cdf(abs(obs_t), 198))
print(f"  真实数据算出 t = {obs_t:.4f}")
print(f"  在 H0 的分布里，|t| ≥ {obs_t:.4f} 的比例 = {tail:.4f}")
print()
print(f"  → 这就是 p 值：{tail:.4f}")
print(f"  → 含义：假如流程真的没用，只有 {tail:.1%} 的机会看到这么大的差异。")
print(f"  → 这个概率太小，不像运气 → 拒绝 H0 → 判定「有效果」。")
print()
print("整个过程只有三步：")
print("  ① 假设没效果 → ② 算出「出现这结果」的概率 → ③ 概率太小就推翻假设")
print()


# ==================================================================
print("=" * 68)
print("总结：整章只需要记住 5 句话")
print("=" * 68)
print("""
1. 样本均值会变，因为它有【抽样分布】。
   这个分布的标准差叫【标准误】= σ/√n。

2. 不管原始数据什么形状，【均值的分布】都趋向正态（中心极限定理）。
   所以 t 检验对什么形状的数据都能用。

3. 总体的 σ 不知道，只能用样本的 s 代替 → 小样本要用【t 分布】（尾部更肥）。

4. p 值 = P(数据 | H0 成立)，不是 P(H0 成立 | 数据)。
   这两个差很远，就像「灵敏度」和「阳性预测值」。

5. t 检验 = 用「观测到的差值」除以「H0 下差值的正常波动」，
   看这个比值是不是大得不正常。
""")
