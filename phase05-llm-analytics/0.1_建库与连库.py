# -*- coding: utf-8 -*-
"""
阶段 5 · Lesson 1 的准备工作：把 CSV 变成一个能查的数据库。

为什么要有这一步？
    阶段 5 要做的事是：**说一句话 → 模型写出 SQL → 我们执行 → 把结果变成结论**。
    模型写出来的 SQL 总得有个地方执行，所以先得有一个库。

为什么用 SQLite 而不是 PostgreSQL？
    1. SQLite 是 Python 自带的（import sqlite3 就行），不用装驱动、不用配密码；
    2. 它是一个**单文件数据库**，一个 .db 文件 = 一个库，方便随项目一起带走；
    3. 语法和 PostgreSQL 有 90% 一样，你阶段 2 学的那套基本能直接用。
    医院里生产环境当然还是 PostgreSQL/MySQL，切过去只改「连接那两行」（见文件末尾注释）。

跑法：
    cd E:\\study_project\\python-test
    .\\.venv\\Scripts\\python.exe phase05-llm-analytics\\0.1_建库与连库.py

产出：
    phase05-llm-analytics/data/hospital.db
"""

from pathlib import Path
import sqlite3

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CSV_PATH = DATA_DIR / "门诊明细.csv"
DB_PATH = DATA_DIR / "hospital.db"


# ============================================================
# 第 1 步：科室表（小表，手写进去）
# ============================================================
# 这张表是「维度表」：一个科室一行，描述科室的属性。
# beds 用 None 表示「没有这个口径」——门诊部和急诊科没有住院床位。
# 注意：None 存进数据库就是 NULL，它不等于 0。
DEPARTMENTS = [
    # (dept_id, dept_name, category, head_name, beds)
    (1, "内科",   "内科",   "王振华", 120),
    (2, "外科",   "外科",   "赵德明", 150),
    (3, "儿科",   "内科",   "孙丽萍", 80),
    (4, "妇产科", "外科",   "冯秀兰", 90),
    (5, "骨科",   "外科",   "吴建华", 100),
    (6, "眼科",   "外科",   "周志远", 40),
    (7, "门诊部", "门急诊", "李国强", None),
    (8, "急诊科", "门急诊", "郑海涛", None),
]

# 科室名 → dept_id，用来给明细表补外键
DEPT_ID = {name: i for i, name, *_ in DEPARTMENTS}


# ============================================================
# 第 2 步：建表语句（DDL）
# ============================================================
# 这几行 CREATE TABLE **非常重要**，不只是建库用：
#   阶段 5 的 NL2SQL 要把它整段塞进提示词，模型才知道「有哪些表、哪些字段、什么类型」。
#   不告诉它，它就只能瞎编字段名（这就是我们要学的第 1 类典型错误：幻觉）。
DDL = """
DROP TABLE IF EXISTS outpatient;
DROP TABLE IF EXISTS departments;

CREATE TABLE departments (
    dept_id    INTEGER PRIMARY KEY,   -- 科室编号
    dept_name  TEXT    NOT NULL,      -- 科室名称
    category   TEXT,                  -- 科别：内科 / 外科 / 门急诊
    head_name  TEXT,                  -- 科主任
    beds       INTEGER                -- 床位数；门诊部/急诊科为 NULL
);

CREATE TABLE outpatient (
    visit_no       TEXT    PRIMARY KEY,  -- 就诊流水号，如 MZ000001
    visit_date     TEXT    NOT NULL,     -- 就诊日期 'YYYY-MM-DD'
    dept_id        INTEGER NOT NULL,     -- 科室编号，关联 departments.dept_id
    doctor         TEXT,                 -- 医生
    visit_type     TEXT,                 -- 普通门诊 / 专家门诊 / 急诊
    insurance_type TEXT,                 -- 城镇职工 / 城乡居民 / 自费
    wait_minutes   INTEGER,              -- 候诊时长（分钟）
    satisfaction   REAL,                 -- 满意度评分 1~5
    cost           REAL,                 -- 本次费用（元）
    FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
);
"""


def build() -> None:
    """建库：删旧表 → 建表 → 灌数据 → 建索引。"""

    df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
    print(f"读取明细：{len(df)} 行，{len(df.columns)} 列")

    # 把中文列名换成英文列名 —— 为什么？
    #   SQL 里写中文列名必须加双引号（"科室"），模型很容易漏写引号导致语法错误。
    #   英文小写下划线是数据库界的通用习惯，也少一个出错来源。
    df = df.rename(columns={
        "就诊流水号": "visit_no",
        "就诊日期": "visit_date",
        "科室": "dept_id",
        "医生": "doctor",
        "门诊类型": "visit_type",
        "医保类型": "insurance_type",
        "候诊时长_分钟": "wait_minutes",
        "满意度评分": "satisfaction",
        "费用_元": "cost",
    })
    df["dept_id"] = df["dept_id"].map(DEPT_ID)

    # 库里 800 行，一行都没匹配上就说明科室名对不上，早点报错比后面查不出数好
    if df["dept_id"].isna().any():
        bad = df.loc[df["dept_id"].isna(), "visit_no"].tolist()[:5]
        raise ValueError(f"有科室名没匹配上 dept_id，示例流水号：{bad}")
    df["dept_id"] = df["dept_id"].astype(int)
    df["visit_date"] = df["visit_date"].astype(str)
    df["wait_minutes"] = df["wait_minutes"].astype(int)
    df["satisfaction"] = df["satisfaction"].astype(float)
    df["cost"] = df["cost"].astype(float)

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(DDL)

        conn.executemany(
            "INSERT INTO departments VALUES (?, ?, ?, ?, ?)", DEPARTMENTS
        )

        # executemany：一条语句 + 一批数据，比循环 800 次 INSERT 快得多
        conn.executemany(
            "INSERT INTO outpatient VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            df[[
                "visit_no", "visit_date", "dept_id", "doctor", "visit_type",
                "insurance_type", "wait_minutes", "satisfaction", "cost",
            ]].itertuples(index=False, name=None),
        )

        # 索引：按日期、按科室查是最常见的两种过滤，建好索引查得更快
        conn.execute("CREATE INDEX idx_outpatient_date ON outpatient(visit_date)")
        conn.execute("CREATE INDEX idx_outpatient_dept ON outpatient(dept_id)")

        conn.commit()
    finally:
        conn.close()

    print(f"建库完成 -> {DB_PATH}")


# ============================================================
# 第 3 步：连上去查一查（这就是后面 NL2SQL 要反复做的事）
# ============================================================
def sanity_check() -> None:
    """建完库先自检：行数对不对、关联通不通、日期范围对不对。"""

    conn = sqlite3.connect(DB_PATH)
    try:
        # 3.1 两张表各有多少行
        n_dept = conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0]
        n_out = conn.execute("SELECT COUNT(*) FROM outpatient").fetchone()[0]
        print(f"\n[自检1] departments {n_dept} 行 / outpatient {n_out} 行")

        # 3.2 用 pandas 读 SQL 结果 —— 后面所有查询都用这个姿势，图省事
        sql = """
            SELECT d.dept_name          AS 科室,
                   COUNT(*)             AS 人次,
                   ROUND(AVG(o.wait_minutes), 2) AS 平均候诊
            FROM outpatient o
            JOIN departments d ON d.dept_id = o.dept_id
            GROUP BY d.dept_name
            ORDER BY 人次 DESC
        """
        print("\n[自检2] 各科室人次")
        print(pd.read_sql_query(sql, conn).to_string(index=False))

        # 3.3 日期范围（后面要按月分组，先确认日期格式没歪）
        lo, hi = conn.execute(
            "SELECT MIN(visit_date), MAX(visit_date) FROM outpatient"
        ).fetchone()
        print(f"\n[自检3] 日期范围 {lo} ~ {hi}")

        # 3.4 NULL 到底怎么表现
        print("\n[自检4] 床位数里 NULL 的科室")
        print(pd.read_sql_query(
            "SELECT dept_name, beds FROM departments WHERE beds IS NULL", conn
        ).to_string(index=False))
    finally:
        conn.close()


if __name__ == "__main__":
    build()
    sanity_check()
    print("""
------------------------------------------------------------
想换成 PostgreSQL 的话，只改两处：
    import psycopg2
    conn = psycopg2.connect(host="localhost", port=5432, dbname="hospital_practice",
                            user="readonly", password="***")
其余代码（SQL、pandas.read_sql_query）一个字都不用改。
------------------------------------------------------------""")
