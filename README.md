# AI + 数据分析 学习记录

> **目标**：拿到「AI + 数据分析」方向岗位，工作地点：苏州 / 杭州 / 常州 / 无锡。
> **当前计划**：以 [`学习计划总纲.md`](学习计划总纲.md) 为准（2026-11-23 版），其余计划文件均已归档。

---

## 我在哪（截至 2026-12-04）

| 阶段 | 内容 | 状态 |
|---|---|---|
| 0 | 环境：PostgreSQL + venv + pandas/matplotlib/jupyter | ✅ 已完成 |
| 1 | SQL 进阶：JOIN / 子查询 / 窗口函数 / CTE / 口径 | ✅ 已完成 |
| 2 | pandas：清洗 / groupby / merge / pivot / 月度报表 | ✅ 已完成 |
| 3 | 指标体系：《医院运营指标体系》15 个指标 | ✅ 已完成 |
| 4 | 统计 + 可视化 + BI | 🟡 约 90%：3 张图 + 结论已完成；剩透视表验收与看板 |
| 5 | LLM 数据分析落地（NL2SQL / 自动日报） | 🟡 约 15%：Lesson 1 已跑通 |
| 6 | 作品集 + 简历 + 投递 | ⬜ 未开始（L1 简历骨架已起草） |

---

## 目录

| 路径 | 说明 |
|---|---|
| `学习计划总纲.md` | 唯一主计划：六阶段路线、里程碑、风险 |
| `四城求职与复习计划.md` | 四城岗位地图、投递节奏、复习方法与八周安排 |
| `复习闪卡-30张.md` | 30 张自测闪卡（SQL/pandas/指标/统计/可视化/NL2SQL） |
| `requirements.txt` | 固定版本依赖 |
| `phase02-data-analysis/` | 阶段 1–2：`w1-sql-postgresql`、`w2-pandas` |
| `phase03-metrics/` | 阶段 3：指标体系知识、15 指标文档、练习与答案 |
| `phase04-stats-viz/` | 阶段 4：描述统计、假设检验/AB、可视化、BI 与透视表 |
| `phase05-llm-analytics/` | 阶段 5：NL2SQL（建库、LLM client、首版、练习） |
| `求职/` | 简历与求职材料（L1 骨架，待填实） |
| `history_file/` | 历史归档：phase01 Python/Git、lesson01–05 LLM 课、旧版计划 |
| `set-api-key.ps1` | 把 DeepSeek 密钥写入用户环境变量 `DEEPSEEK_API_KEY`（输入不回显、不落盘） |

---

## 本地环境

```bash
python -m venv .venv
# Windows 激活
.venv\Scripts\activate
pip install -r requirements.txt
```

## 数据库

阶段 1–3 使用 PostgreSQL 练习库 `hospital_practice`：

```text
1. 首次建库：执行 phase02-data-analysis/w1-sql-postgresql/1.1_create_db.sql
2. 只想重置数据：执行 1.2_init_db.sql
```

阶段 5 使用 SQLite 练习库 `hospital.db`：

```bash
.venv\Scripts\python.exe phase05-llm-analytics\0.1_建库与连库.py
```

---

## 每周固定动作（延续原有习惯）

```text
工作日 2–3 天 × 1–1.5h：读一个概念 + 写一段代码
周六 3–4h：做本周产出（能跑、能给别人看）
周日 1h：更新知识汇总 → 更新打卡 → git commit → 写「最大收获 / 没搞懂」
```

**红线**：连续 2 周零提交 = 计划失效，回来重排，不自责。

---

## 密钥配置（环境变量）

代码从环境变量读密钥，优先级：`DEEPSEEK_API_KEY`（官方约定名）→ `LLM_API_KEY`（兼容旧写法）→ 根目录 `key.txt`（老方式，仅兼容）。

**当前状态：已配好** —— 用户级 `DEEPSEEK_API_KEY` 就是实际在用的那把（已验证真实调用），新终端里 `1.2_llm_client.py` 可直接跑。

更换 / 重设 key，在项目根目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\set-api-key.ps1          # 输入不回显，写入用户级变量，不落盘
powershell -ExecutionPolicy Bypass -File .\set-api-key.ps1 -Test    # 顺带跑一次冒烟调用，验证 key 可用
```

> 带上 `-ExecutionPolicy Bypass` 是因为本机可能禁止直接运行未签名脚本；如果 `.\set-api-key.ps1` 能直接跑就不用加。

要点：

- 写入的是**用户级**变量（注册表 `HKCU\Environment`），**新开的终端**才生效；VS Code 要重启。
- 只想在当前窗口临时用：`$env:DEEPSEEK_API_KEY = "sk-..."`
- 删除：`powershell -ExecutionPolicy Bypass -File .\set-api-key.ps1 -Remove`
- 不再需要 `key.txt`。真要放也不要提交 —— `.gitignore` 已忽略 `key.txt`、`.env`、`*.key`。
