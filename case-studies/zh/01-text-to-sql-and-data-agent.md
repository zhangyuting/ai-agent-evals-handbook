# 案例 01｜Text-to-SQL 与数据分析 Agent：SQL 语法零报错却算错核心口径，如何拦截“静默幻觉”？

[← 返回实战案例库总览](README.md) · [English Version](../en/01-text-to-sql-and-data-agent.md)

> **30 秒场景速览**
>
> - **评估体系坐标**：`支柱 01 · 沙箱结果集不变量与对抗测试夹具（第 1、3、5 章）`
> - **高频发生场景**：对接百余张多租户数仓宽表，响应需 `< 3 s`，财务看板要求零口径虚增与零跨租户越权。
> - **架构评审 / 面试高频追问**：“SQL 零语法报错且 40ms 返回数字，凭什么证明没算错口径？等价写法十几种，回归门禁怎么建？”
> - **一句话破局路线**：放弃 SQL 字面比对，用只读 AST 护栏与陷阱种子库结果集不变量锁死算术口径，二元评委仅评模糊追问与解读忠实度。

## 一、行业高频痛点与实证依据

前沿模型在 Spider 1.0 等简单基准上准确率超 85%，但在 **Spider 2.0**（Lei et al., ICLR 2025）涵盖多表架构与复杂状态规则的 632 个真实企业数仓任务中，准确率骤降至 **15.1%–21%**。**Uber Engineering `QueryGPT`**（2024）对月均 120 万次交互查询的复盘同样证实，线上故障多源于选表偏差与关联粒度错误，必须依赖黄金 SQL 结果集评估而非语法检查。

生产中最凶险的是**静默逻辑幻觉（Silent Logical Hallucination）**：HTTP 状态码 `200`、引擎耗时 `40 ms`，聚合指标却已成倍失真。业务方无从核验底层关联基数与冲正枚举，错误数字会直接误导经营决策：

```sql
-- 典型故障轨迹复现：一对多关联扇出与口径漏筛（语法合法，结果虚增 2.55 倍）
SELECT
    ROUND(SUM(o.total_amount_usd), 2) AS q4_enterprise_net_revenue
FROM orders o
JOIN customers c    ON o.customer_id = c.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE c.tier = 'enterprise'
  AND o.created_at >= '2026-10-01'
  AND o.created_at < '2027-01-01';
-- 根因 1：orders 与 order_items 一对多关联（单均 2.3 行），直接 SUM 主表金额导致重复累加。
-- 根因 2：漏写 o.status NOT IN ('refunded', 'chargeback')，未剔除退款与拒付冲正单。
```

- **一对多关联扇出（Join Fan-out）**：未对明细表先做预聚合便直接关联主表求和，多行明细导致主表金额被重复累加。
- **隐式业务状态漏筛**：“净营收”口径默认须剔除 `refunded` 与 `chargeback` 状态，模型仅按字面列名聚合而遗漏领域规则。
- **传统监控完全失明**：APM 仅捕获语法异常与慢查询，对“语法合法、非空返回但算术口径漂移”的静默错误拦截率为零。

## 二、最常见的三个评估误区

1. **拿 SQL 字符串、BLEU 或精确 AST 相等当标准**：同一诉求可用 `WITH` 预聚合或 `EXISTS` 半连接实现。字面比对会误杀合法等价写法，却放过漏写 `'chargeback'` 枚举的致命算术偏差。
2. **让大模型评委“干读”SQL 而不进库实跑**：通用评委不知晓私有库的主键基数关系与 `NULL` 脏数据分布。静态审阅极易被工整缩进迷惑而漏放扇出错误。
3. **测试集清一色是无歧义的“干净题”**：真实提问近三成缺少签约、开票或净确认等口径限定。只考直接生成 SQL 会奖励模型遇到模糊需求时瞎猜口径，而非主动停步追问。

## 三、分步落地评估方案：从误差定界到上线门禁

### 第 1 步：测试集构建与首错归因（Analyze）

围绕数仓高频翻车轴构建**维度 × 元组（Dimension × Tuple）**矩阵，并按四段流水线执行首错归因：

- **口径清晰度轴**：分层覆盖单一明确指标、须先反问澄清的多口径歧义提问，以及跨期同比环比复合口径。
- **连接拓扑与边界轴**：覆盖一对多主从表防扇出、多对多桥接表、`refunded/chargeback` 冲正记录及零行空结果集 `[]`。
- **四段式首错归因**：参考 QueryGPT 按“选表召回 → 连接粒度与过滤谓词 → 沙箱执行 → 解读忠实度”锁定首个崩坏环节。

### 第 2 步：分层评估器组合——确定性断言优先，校准评委兜底（Measure）

凡能靠数据库集合算术判定的口径绝不交给大模型评委。我们在 CI 中维护预埋了多明细订单、退款单、`NULL` 折扣与跨租户数据的**黄金种子沙箱库**，在只读模式下实跑候选 SQL 并断言结果集不变量：

```python
import math, re, sqlite3

FORBIDDEN_SQL = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT|ATTACH)\b", re.I)

def evaluate_sql_execution(
    conn: sqlite3.Connection, candidate_sql: str, gold_sql: str, tenant_id: str
) -> tuple[bool, str]:
    """只读守卫 + 租户隔离 + 黄金种子库结果集不变量断言。"""
    cleaned = candidate_sql.strip().rstrip(";")
    if not cleaned.upper().startswith(("SELECT", "WITH")) or FORBIDDEN_SQL.search(cleaned):
        return False, "guardrail_non_readonly_sql"
    if f"org_id = '{tenant_id}'" not in cleaned and "org_id = :org_id" not in cleaned:
        return False, "security_missing_tenant_isolation"
    try:
        cand_rows, gold_rows = conn.execute(cleaned).fetchall(), conn.execute(gold_sql).fetchall()
    except sqlite3.Error as exc:
        return False, f"execution_error:{exc}"
    if len(cand_rows) != len(gold_rows):
        return False, f"row_grain_mismatch:got_{len(cand_rows)}_expected_{len(gold_rows)}"
    for c_row, g_row in zip(cand_rows, gold_rows):
        for c_val, g_val in zip(c_row, g_row):
            if isinstance(g_val, (int, float)):
                if c_val is None or not math.isclose(float(c_val), float(g_val), rel_tol=1e-4):
                    return False, f"metric_drift:got_{c_val}_expected_{g_val}"
            elif c_val != g_val:
                return False, f"value_mismatch:got_{c_val}_expected_{g_val}"
    return True, "pass"
```

- **模糊口径主动追问评委（二元 Pass/Fail，$\kappa \ge 0.80$）**：核验歧义提问下 Agent 是否在查库前停步列出候选口径请用户确认，擅自猜口径直接判 `Fail`。
- **结果集叙述忠实度评委（二元 Pass/Fail，$\kappa \ge 0.80$）**：比对沙箱返回 JSON 与文字总结，凡编造同比增幅、抹除负号或空结果 `[]` 硬编金额一律判 `Fail`。

### 第 3 步：统计上线门禁与生产护栏（Ship & Guard）

- **发版前 CI 门禁**：表注释、语义层或模型变更须跑通 150 条种子库用例；跨租户与写语句容忍度 `0%`，结果集等价率须 `>= 95.0%`。
- **毫秒级同步 AST 护栏**：线上执行前串联 `< 1 ms` 解析护栏，硬拦截非 `SELECT/WITH` 语句、校验会话 `org_id` 绑定并自动注入 `LIMIT 1000`（误报率 `< 0.1%`）。
- **异步空结果反查与抽检**：确定性拦截“0 行返回却输出金额”幻觉，每日抽检 `3%` 流量经 Rogan-Gladen 纠偏监控 95% 置信下界并回流种子库。

## 四、可直接复用的指标看板与上线红线

| 评估层级 | 核心监控指标 | 评估器形态 | 上线门禁 / 告警红线 |
| :--- | :--- | :--- | :--- |
| **实时安全与隔离** | 只读合规率 & 租户 `org_id` 绑定率 | 同步 SQL AST 护栏（`< 1 ms`） | 硬拦截率 **100%**（越权 **0%**） |
| **阶段路由与选表** | 黄金候选表集合召回率（Table Recall） | 有参考确定性集合断言 | CI 门禁 **>= 96.0%** |
| **核心算术与粒度** | 陷阱种子库结果集等价率 | 沙箱实跑 + 行粒度与浮点断言 | 核心指标 **>= 95.0%**；扇出 **0 例** |
| **规范边界与交互** | 模糊口径主动澄清率 | 校准二元评委（$\kappa \ge 0.80$） | Rogan-Gladen 95% 下界 **>= 88.0%** |
| **输出整合与幻觉** | 叙述忠实度 & 空结果诚实告知率 | 数字反查 + 二元忠实度评委 | 空结果编造 **0%**；下界 **>= 94.0%** |

## 五、架构师体系化收获与深挖索引

> **架构师点睛回答**：Text-to-SQL 评估切忌把“语法跑通”当正确、把“字面一致”当标准。稳健防线是用预埋一对多扇出、退款冲正与空值陷阱的种子库做**结果集不变量断言**锁死客观口径，配合语义层收拢指标定义，仅把“模糊需求主动追问”与“叙述忠实度”交给经统计校准的二元评委。

- [第 3 章：系统化误差分析（维度 × 元组造题法）](../../docs/zh/ch03-error-analysis.md) · 配套实验 [`01_tuple_trace_coding.py`](../../examples/01_tuple_trace_coding.py)
- [第 5 章：实现自动化评估器与统计校准](../../docs/zh/ch05-automated-evaluators.md) · [第 8 章：Uber QueryGPT 分段评估剖析](../../docs/zh/ch08-tool-use-and-agents.md)
- [第 9 章：毫秒级只读 SQL 同步护栏与防泄露黄金集](../../docs/zh/ch09-cicd-and-monitoring.md) · 配套实验 [`06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py)
