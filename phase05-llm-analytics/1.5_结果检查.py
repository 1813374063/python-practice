"""1.5 结果形状检查 —— Lesson1 D1 练习

把 C 组里「人肉眼判断」的三件事写成程序：
    1. 结果为空
    2. 行数不符（期望行数 / 关键词反推）
    3. 列名张冠李戴（这里用「关键词反推行数」这个更便宜的信号替代）

接在 ask() 执行成功之后用：
    ok, msg = check_shape(question, df)
    if not ok:
        print(f"  [形状检查未通过] {msg}")
"""

import sys

# Windows 控制台默认用 GBK，打印中文会乱码；强制 stdout 走 UTF-8
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SCHEMA_HINTS = {
    "科室": 8, "科别": 3, "类别": 3, "月份": 4, "类型": 3, "医保": 3,
}


def check_shape(question: str, df, expected_rows=None):
    """执行后的合理性检查。返回 (ok, msg) 二元组。"""

    # 检查 1：结果为空
    if df is None:
        return False, "没有结果"
    if df.empty:
        return False, "结果 0 行：可能是时间/过滤条件不对，也可能是数据真的没有"

    # 检查 2：调用方给了期望行数时，对不上就拦
    if expected_rows is not None and len(df) != expected_rows:
        return False, f"期望 {expected_rows} 行，实际 {len(df)} 行 —— 有点像答非所问"

    # 检查 3：用问题里的关键词反推期望行数（粗糙但有效）
    for kw, n in SCHEMA_HINTS.items():
        if kw in question and len(df) != n:
            return False, f"问题问的是「{kw}」（应 {n} 行），结果却是 {len(df)} 行"

    # 总人次类问题应当只有 1 行
    if ("总人次" in question or "总量" in question) and len(df) != 1:
        return False, f"问总量应该只有 1 行，实际 {len(df)} 行"

    return True, "形状看起来合理"


if __name__ == "__main__":
    # 一个最小的自测：不 import pandas 也能跑通「结果为空」这一支
    print(check_shape("各科别平均候诊时长", None))
