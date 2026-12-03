# -*- coding: utf-8 -*-
"""
1.3_nl2sql_first.py —— NL2SQL 第一版：问一句话，出 SQL，出结果。

这是整条流水线的最小实现，六步全在里面：

    ① 提问 → ② 拼提示词（system + schema + 问题）→ ③ 调模型
         → ④ 抠 SQL → ⑤ 只读校验 + 执行 → ⑥ 打印结果

和「裸调模型」相比，它多了三道防线（也就是这一课真正值钱的部分）：
    · schema 自动注入   —— 模型不再瞎猜字段（治「幻觉」）
    · 只读守卫          —— 非 SELECT / 多语句一律拒绝执行（防事故）
    · 自愈重试          —— 执行报错时把报错喂回去，最多 2 次

跑法：
    cd E:\\study_project\\python-test
    .\\.venv\\Scripts\\python.exe phase05-llm-analytics\\1.3_nl2sql_first.py
"""

from pathlib import Path
import importlib.util
import re
import sqlite3

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent


def _load_llm_client():
    """加载同目录下的 1.2_llm_client.py。

    为什么不能直接 `import 1.2_llm_client`？
        文件名的第一段是数字，不是合法标识符，Python 的 import 语法不认。
        这是「按 `一级.二级_文件名` 命名」的代价，用 spec 手动加载即可。
    """
    path = BASE_DIR / "1.2_llm_client.py"
    spec = importlib.util.spec_from_file_location("llm_client", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LLMClient = _load_llm_client().LLMClient

DB_PATH = BASE_DIR / "data" / "hospital.db"
MAX_HEAL = 2          # 自愈最多重试 2 次


# =================================================================
# ① 把 schema 从库里读出来（不用手抄！）
# =================================================================
def load_schema(db_path: Path = DB_PATH) -> str:
    """从 sqlite_master 读建表语句。

    为什么要自动读、不手抄？
        手抄的表结构会过期。表加了一列、改了名，你提示词里还是旧的，
        模型就照着旧结构写 SQL → 又一个「幻觉」。让代码去问数据库自己。
    """
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    finally:
        conn.close()
    return "\n\n".join(r[0] for r in rows if r[0])


# 字段注释：光给 CREATE TABLE，模型不知道 category 是「科别」还是「科室」。
# 这几行中文说明是防「答非所问」的第一道防线（第 5.2 节案例 B）。
FIELD_NOTES = """
字段补充说明（很重要，查询时必须遵守）：
- departments.category 是【科别】，只有 3 个值：内科 / 外科 / 门急诊
- departments.dept_name 是【科室】，有 8 个值：内科/外科/儿科/妇产科/骨科/眼科/门诊部/急诊科
- departments.beds 是床位数，门诊部和急诊科为 NULL（不是 0）
- outpatient.visit_date 是日期文本，格式 'YYYY-MM-DD'，数据覆盖 2026-08-01 至 2026-11-30
- outpatient.wait_minutes 是候诊时长（分钟），satisfaction 是满意度 1~5，cost 是费用（元）
- outpatient.visit_type 3 个值：普通门诊 / 专家门诊 / 急诊
- outpatient.insurance_type 3 个值：城镇职工 / 城乡居民 / 自费
"""

SYSTEM_PROMPT = """你是医院数据分析师的 SQL 助手，数据库是 SQLite。

必须遵守：
1. 只输出一条 SELECT 语句，不要解释，不要用 markdown 代码块
2. 只能使用给定的表和字段，不许自己编字段
3. 需要按月份分组时用 substr(visit_date, 1, 7)（SQLite 没有 EXTRACT）
4. 不要用「本月」「上月」这种相对时间，需要月份时会明确告诉你
5. 如果问题需要的字段确实不存在，直接只输出：CANNOT_ANSWER
"""


# =================================================================
# ② 拼提示词
# =================================================================
def build_messages(question: str, schema: str, fix_hint: str | None = None) -> list[dict]:
    user = f"数据库结构：\n{schema}\n{FIELD_NOTES}\n问题：{question}"
    if fix_hint:
        user += f"\n\n{fix_hint}"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


# =================================================================
# ③ 从回复里抠 SQL（模型很爱加 markdown 围栏）
# =================================================================
def extract_sql(text: str) -> str:
    text = (text or "").strip()
    m = re.search(r"```(?:sql)?\s*(.+?)```", text, re.S | re.I)
    if m:
        text = m.group(1)
    else:
        i = text.upper().find("SELECT")
        if i >= 0:
            text = text[i:]
    return text.strip().rstrip(";").strip()


# =================================================================
# ④ 只读守卫
# =================================================================
BANNED = ("INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE",
          "ATTACH", "DETACH", "PRAGMA", "REPLACE", "TRUNCATE")


def guard(sql: str) -> tuple[bool, str]:
    """返回 (是否允许执行, 拒绝原因)。宁可误杀，不可放过。"""
    s = sql.strip()
    if not s:
        return False, "SQL 为空"
    if not s.upper().startswith("SELECT"):
        return False, "不是 SELECT 语句"
    if ";" in s:
        return False, "包含分号，可能是多条语句"
    up = s.upper()
    for b in BANNED:
        if re.search(rf"\b{b}\b", up):
            return False, f"包含被禁关键字 {b}"
    return True, ""


# =================================================================
# ⑤ 执行（只读连接）
# =================================================================
def execute(sql: str, db_path: Path = DB_PATH) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA query_only = ON")     # 数据库层面兜底：这条连接只能读
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


# =================================================================
# ⑥ 主流程：提问 → 出 SQL → 执行（带自愈重试）
# =================================================================
def ask(question: str, client: LLMClient, schema: str, verbose: bool = True) -> dict:
    """返回 {'ok', 'sql', 'df', 'attempts', 'note'}"""
    fix_hint = None
    last_sql, last_err = "", ""

    for attempt in range(1, MAX_HEAL + 2):          # 1, 2, 3
        reply = client.chat(
            build_messages(question, schema, fix_hint),
            temperature=0,
            max_tokens=400,
        )

        if "CANNOT_ANSWER" in reply.upper():
            if verbose:
                print(f"  [第{attempt}次] 模型放弃：现有字段回答不了这个问题")
            return {"ok": False, "sql": "", "df": None,
                    "attempts": attempt, "note": "CANNOT_ANSWER"}

        sql = extract_sql(reply)
        last_sql = sql
        if verbose:
            print(f"  [第{attempt}次] 生成的 SQL：")
            print("    " + sql.replace("\n", "\n    "))

        ok, why = guard(sql)
        if not ok:
            print(f"  [拒绝] {why}")
            return {"ok": False, "sql": sql, "df": None,
                    "attempts": attempt, "note": f"守卫拒绝：{why}"}

        try:
            df = execute(sql)
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
            if verbose:
                print(f"  [执行失败] {last_err}")
            # 自愈：把「上一版 SQL + 报错原话」喂回去，让模型自己改
            fix_hint = (f"你上一次给出的 SQL 是：\n{sql}\n\n"
                        f"执行报错：{last_err}\n"
                        f"请根据报错修正，只输出一条 SELECT 语句。")
            continue

        # 执行成功，但还要看结果「像不像话」
        note = ""
        if df.empty:
            note = "结果 0 行 —— 可能是口径问题（时间/过滤条件），也可能是数据真没有，必须人工确认"
            if verbose:
                print(f"  [警告] {note}")
        return {"ok": True, "sql": sql, "df": df,
                "attempts": attempt, "note": note}

    return {"ok": False, "sql": last_sql, "df": None,
            "attempts": MAX_HEAL + 1, "note": f"重试 {MAX_HEAL} 次仍失败：{last_err}"}


# =================================================================
# 演示：四个问题，正好覆盖 4 种情况
# =================================================================
QUESTIONS = [
    # 1) 正常能答对
    "哪些科室的平均候诊时长超过 30 分钟？按平均候诊降序",
    # 2) 幻觉：库里没有年龄字段 → 执行报错 → 触发自愈
    "统计患者的年龄段分布",
    # 3) 警惕：问「科别」容易被答成「科室」，看结果行数就知道错了
    "统计每个科别的平均候诊时长",
    # 4) 口径：硬编码月份，不让模型自己决定「本月」
    "2026 年 11 月的就诊人次，以及相对 10 月的环比变化率（百分比）",
]


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit("找不到数据库，请先运行 0.1_建库与连库.py")

    schema = load_schema()
    print(f"=== 已注入 schema（{len(schema)} 字符）===\n")

    client = LLMClient()
    results = []
    for i, q in enumerate(QUESTIONS, 1):
        print(f"\n{'=' * 66}\n问题 {i}：{q}\n{'=' * 66}")
        r = ask(q, client, schema)
        results.append((q, r))
        if r["ok"] and r["df"] is not None:
            print(f"  [结果] {len(r['df'])} 行")
            print(r["df"].to_string(index=False))
        elif not r["ok"]:
            print(f"  [未完成] {r['note']}")

    print(f"\n{'=' * 66}")
    print(client.usage_report())
    ok_first = sum(1 for _, r in results if r["ok"] and r["attempts"] == 1)
    refused = sum(1 for _, r in results if not r["ok"] and "CANNOT_ANSWER" in str(r["note"]))
    print(f"一次通过 {ok_first}/{len(results)}"
          f"（另有 {refused} 个是模型主动拒答 —— 这是对的行为，不是失败）")
    print("""
四个问题分别演示了四件事：
  问题1  正常情况：能答对，且会自己用 HAVING + ORDER BY
  问题2  库里没有 age 字段 → 模型主动说 CANNOT_ANSWER
         （提示词第 5 条给了它「认输」的出口，幻觉就被消灭在了执行之前）
  问题3  问「科别」→ 它答的是 category（3 行）。
         如果哪天它答成 dept_name（8 行），你从行数就能看出「答非所问」。
  问题4  月份由我们指定，不让模型自己决定「本月」→ 结果才可信（−2.0%）。
""")


if __name__ == "__main__":
    main()
