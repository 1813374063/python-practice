# -*- coding: utf-8 -*-
"""
3.2_可视化练习.py  ——  阶段4 Lesson 3：把数据画成图

跑法：
    .venv\\Scripts\\python.exe phase04-stats-viz\\3.2_可视化练习.py

产出（都在 phase04-stats-viz/charts/ 下）：
    fig1_trend.png     月度就诊量趋势      —— 折线图
    fig2_compare.png   各科室平均候诊对比   —— 条形图
    fig3_dist.png      各科室候诊时长分布   —— 箱线图
    conclusion.md      5 行图表结论

三张图对应三种最常画的场景：
    看趋势 → 折线图
    看比较 → 条形图
    看分布 → 箱线图

先跑一遍看效果，再回头读 3.1_可视化知识.md 里的讲解。
"""

import os
from pathlib import Path

# ---------- 第 0 步：环境准备（必须放在 import matplotlib 之前）----------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUT_DIR = BASE_DIR / "charts"
OUT_DIR.mkdir(exist_ok=True)

# matplotlib 默认把字体缓存写到 C:\Users\...\AppData\Local\matplotlib，
# 沙箱里写不进去会报 WinError 5，所以改到项目目录下。
os.environ.setdefault("MPLCONFIGDIR", str(BASE_DIR / ".mplconfig"))

import matplotlib

matplotlib.use("Agg")  # 不弹窗口，直接存文件（服务器/沙箱里必须）
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# 中文显示：默认字体没有汉字，会画成一堆方块
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False  # 否则负号的「−」也是方块
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.bbox"] = "tight"  # 存图时自动裁掉多余留白


def tidy(ax, grid_axis="y"):
    """统一的「去噪」：去掉上边框和右边框，只留浅色网格。"""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)  # 让网格线画在图形下面，不盖住数据


# =====================================================================
# 图 1：月度就诊量趋势 —— 折线图
# =====================================================================
def chart_trend():
    df = pd.read_csv(DATA_DIR / "visits_monthly.csv", encoding="utf-8")
    total = df.groupby("月份")["就诊量"].sum()

    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.plot(
        total.index,
        total.values,
        marker="o",  # 每个点画个圆点
        markersize=8,
        linewidth=2.5,
        color="#2F6DB5",
        label="全院合计",
    )

    # 在每个点上标数字
    for x, y in zip(total.index, total.values):
        ax.annotate(
            f"{y:,}",
            xy=(x, y),
            xytext=(0, 10),
            textcoords="offset points",
            ha="center",
            fontsize=9,
            color="#333333",
        )

    # 把最后一个月的下滑标出来（一张图只强调一件事）
    ax.plot(total.index[-1], total.values[-1], marker="o", markersize=11,
            markerfacecolor="none", markeredgecolor="crimson", markeredgewidth=2)
    mom = (total.iloc[-1] / total.iloc[-2] - 1) * 100
    ax.annotate(
        f"环比 {mom:.2f}%",
        xy=(total.index[-1], total.values[-1]),
        xytext=(-90, -45),
        textcoords="offset points",
        fontsize=10,
        color="crimson",
        arrowprops=dict(arrowstyle="->", color="crimson", lw=1.4),
    )

    ax.set_ylim(9000, 11000)
    ax.set_title("全院月度就诊量趋势（2026-08 ~ 2026-11）", fontsize=13, pad=12)
    ax.set_xlabel("月份")
    ax.set_ylabel("就诊量（人次）")
    tidy(ax)

    path = OUT_DIR / "fig1_trend.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"[图1] 折线图已保存 -> {path}")
    return total, mom


# =====================================================================
# 图 2：各科室平均候诊时长对比 —— 条形图
# =====================================================================
def chart_compare():
    df = pd.read_csv(DATA_DIR / "wait_times.csv", encoding="utf-8")
    # 脏值「暂无」会变成 NaN；to_numeric 之后才是真正的数字
    df["等候时长"] = pd.to_numeric(df["等候时长"], errors="coerce")

    stat = (
        df.groupby("科室")["等候时长"]
        .agg(均值="mean", 中位数="median", 人数="count")
        .sort_values("均值")  # 条形图必须排序，否则读者无法比较
    )

    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    colors = ["#E8A33D" if v > stat["均值"].mean() else "#7FB2D9"
              for v in stat["均值"]]
    bars = ax.barh(stat.index, stat["均值"], color=colors, height=0.62)

    # 每根条右边标数字
    for bar, v in zip(bars, stat["均值"]):
        ax.text(v + 0.6, bar.get_y() + bar.get_height() / 2,
                f"{v:.1f}", va="center", fontsize=9, color="#333333")

    # 全院均值参考线：没有它，读者不知道「多少算高」
    overall = df["等候时长"].mean()
    ax.axvline(overall, color="crimson", linestyle="--", linewidth=1.2)
    ax.text(overall + 0.5, len(stat) - 0.42, f"全院均值 {overall:.2f}",
            color="crimson", fontsize=9, va="bottom")

    ax.set_ylim(-0.6, len(stat) + 0.05)
    ax.set_xlim(0, stat["均值"].max() * 1.18)
    ax.set_title("各科室平均候诊时长（橙色 = 高于全院均值）", fontsize=13, pad=12)
    ax.set_xlabel("平均等候时长（分钟）")
    ax.set_ylabel("")
    tidy(ax, grid_axis="x")

    path = OUT_DIR / "fig2_compare.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"[图2] 条形图已保存 -> {path}")
    return stat, overall


# =====================================================================
# 图 3：各科室候诊时长分布 —— 箱线图
# =====================================================================
def chart_box():
    df = pd.read_csv(DATA_DIR / "wait_times.csv", encoding="utf-8")
    df["等候时长"] = pd.to_numeric(df["等候时长"], errors="coerce")

    # 按中位数排序，箱线图才好看
    order = (
        df.groupby("科室")["等候时长"].median().sort_values().index.tolist()
    )
    data = [df.loc[df["科室"] == d, "等候时长"].dropna().values for d in order]
    means = [np.mean(x) for x in data]

    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    bp = ax.boxplot(
        data,
        tick_labels=order,
        patch_artist=True,  # 让箱子可以填色
        widths=0.55,
        medianprops=dict(color="crimson", linewidth=2),
        flierprops=dict(marker="o", markersize=6, markerfacecolor="none",
                        markeredgecolor="#C0504D"),
        boxprops=dict(linewidth=1.1),
    )
    for patch in bp["boxes"]:
        patch.set_facecolor("#DCE9F5")

    # 用菱形标出「均值」，和中位线对比，一眼看出偏态
    ax.plot(range(1, len(data) + 1), means, "D", markersize=6,
            color="#E8A33D", label="均值")
    ax.plot([], [], color="crimson", linewidth=2, label="中位数")
    ax.plot([], [], "o", markerfacecolor="none", markeredgecolor="#C0504D",
            label="异常值（超出 1.5×IQR）")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12),
              ncol=3, fontsize=9, frameon=False)

    ax.set_title("各科室候诊时长分布（箱线图）", fontsize=13, pad=12)
    ax.set_ylabel("等候时长（分钟）")
    ax.set_xlabel("")
    tidy(ax)

    path = OUT_DIR / "fig3_dist.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"[图3] 箱线图已保存 -> {path}")
    return order, data, means


# =====================================================================
# 图 3 的补充：把箱线图的「五数概括」打印出来，对照图形看
# =====================================================================
def explain_box(df_dept):
    s = df_dept.dropna()
    q1, q2, q3 = s.quantile([0.25, 0.5, 0.75])
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    print("\n--- 箱线图五数概括（以「儿科」为例）---")
    print(f"下须(非异常最小值) = {s[s >= lo].min():.2f}")
    print(f"Q1  = {q1:.2f}   <- 箱子底边")
    print(f"中位数 = {q2:.2f}   <- 箱子里的红线")
    print(f"Q3  = {q3:.2f}   <- 箱子顶边")
    print(f"上须(非异常最大值) = {s[s <= hi].max():.2f}")
    print(f"IQR = Q3-Q1 = {iqr:.2f}")
    print(f"正常范围 = [{lo:.2f}, {hi:.2f}]   <- 须子延伸到这里为止")
    print(f"落在范围外的 = {sorted(s[(s < lo) | (s > hi)].tolist())}  <- 那些圆圈")


# =====================================================================
# 主流程
# =====================================================================
if __name__ == "__main__":
    print("=" * 62)
    print("阶段4 Lesson 3：可视化")
    print("=" * 62)

    total, mom = chart_trend()
    stat, overall = chart_compare()
    order, data, means = chart_box()

    df_wait = pd.read_csv(DATA_DIR / "wait_times.csv", encoding="utf-8")
    df_wait["等候时长"] = pd.to_numeric(df_wait["等候时长"], errors="coerce")
    explain_box(df_wait.loc[df_wait["科室"] == "儿科", "等候时长"])

    # ---------- 5 行图表结论（这是交付物的重点，不是图）----------
    top = stat.index[-1]
    low = stat.index[0]
    spread = stat["均值"].max() - stat["均值"].min()
    # 按各科室自己的 IQR 上下界数异常值
    n_out = 0
    for d in data:
        q1, q3 = np.quantile(d, .25), np.quantile(d, .75)
        n_out += int(((d < q1 - 1.5 * (q3 - q1)) | (d > q3 + 1.5 * (q3 - q1))).sum())

    lines = [
        f"1. 全院就诊量 8~10 月缓慢上升（10140 → 10480），11 月掉到 9860，环比 {mom:.2f}%，需排查是否与排班或季节有关。",
        f"2. {top} 平均候诊 {stat['均值'].max():.1f} 分钟，比全院均值 {overall:.2f} 高 {stat['均值'].max() - overall:.1f} 分钟，是候诊体验最差的科室。",
        f"3. {low} 平均 {stat['均值'].min():.1f} 分钟，与 {top} 相差 {spread:.1f} 分钟，科室间差异接近 2 倍。",
        f"4. 各科室均值都高于中位数（偏右），说明每个科室都被少数长等候病人拉高了平均值，看中位数更能代表「典型病人」。",
        f"5. 箱线图共看到 {n_out} 个超出 1.5×IQR 的异常值（最长 222 分钟），这部分人是投诉的高风险人群，应单独拉清单复盘。",
    ]

    print("\n" + "=" * 62)
    print("图表结论（5 行）")
    print("=" * 62)
    for line in lines:
        print(line)

    (OUT_DIR / "conclusion.md").write_text(
        "# 图表结论\n\n" + "\n".join(lines) + "\n", encoding="utf-8"
    )
    print(f"\n结论已写入 -> {OUT_DIR / 'conclusion.md'}")
