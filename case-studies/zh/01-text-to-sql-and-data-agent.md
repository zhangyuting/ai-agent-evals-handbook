# 案例 01｜Text-to-SQL 与数据分析 Agent：SQL 语法零报错却算错核心口径，如何拦截“静默幻觉”？

[← 返回实战案例库总览](README.md) · [English Version](../en/01-text-to-sql-and-data-agent.md)

> **30 秒场景速览**
>
> - **场景分类**：`代码与数据 · Text-to-SQL · 确定性沙箱断言`
> - **业务高压约束**：对接企业数仓 120+ 张多租户业务宽表，端到端响应需 `< 3 s`；高管看板核心财务口径必须零虚增、零跨租户越权泄露。
> - **架构评审 / 面试高频追问**：“Agent 生成的 SQL 在数仓里零语法报错、40 毫秒就返回了聚合数字，你凭什么判断它没有算错口径？等价 SQL 有十几种写法，自动化回归门禁怎么建？”
> - **一句话破局路线**：彻底放弃 SQL 字符串比对与“干读代码”式打分，用“毫秒级只读 AST 护栏 + 预埋陷阱种子库的结果集不变量断言”锁死确定性算术口径，把二元大模型评委严格收敛到“模糊口径主动追问”与“解读忠实度”。

## 一、真实翻车现场：为什么“看起来能跑”却在线上出大事？

季度经营复盘会上，商业化副总裁向数据分析 Agent 提问：“查一下 2026 年第四季度企业版（Enterprise）客户的净营收总额。”不到两秒，系统给出了排版考究的结论：“2026 年 Q4 企业版净营收共计 **\$4,180,000**，环比增长 34%。”然而财务部核对总账后发现，当季真实净营收仅为 **\$1,640,000**——Agent 给出的数字足足虚增了 **2.55 倍**。

调出后台执行轨迹，传统的 APM 监控一片全绿：HTTP 状态码 `200`、数据库引擎耗时 `40 ms`、语法异常数为 `0`。真正的祸根藏在下面这段表面工整的生成查询里：

```sql
-- ❌ 线上翻车轨迹：语法 100% 合法、40ms 跑通，却同时触发“连接扇出膨胀”与“逆向状态漏筛”
SELECT
    SUM(o.total_amount) AS q4_enterprise_net_revenue
FROM orders o
JOIN customers c   ON o.customer_id = c.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE c.tier = 'enterprise'
  AND o.created_at >= '2026-10-01' AND o.created_at < '2027-01-01';
-- 致命错误 1：orders 与 order_items 是一对多关系（平均每单含 2.3 个子商品行），JOIN 后直接 SUM 主表金额导致总额被重复累加 2.3 倍！
-- 致命错误 2：漏写 o.status NOT IN ('refunded', 'chargeback')，把已退款与拒付冲正订单全部算进了“净营收”。
```

这就是 Text-to-SQL 最危险的**静默逻辑幻觉（Silent Logical Hallucination）**：SQL 语法无懈可击，结果集非空且数字量级看似合理，业务用户既看不懂底层表连接粒度，也无从校验后台账单状态枚举，错误结论会畅通无阻地直接进入经营决策。

## 二、外行最常踩的三个评估死穴

1. **拿 SQL 字面匹配、BLEU 或精确语法树（AST）相等当评估标准**：同一分析诉求既可以用 `WITH` 公用表表达式先聚合再关联，也可以用 `EXISTS` 半连接过滤子项。基于文本或精确 AST 的有参考比对会把大量合法的等价高效写法误杀为“错误”，却对仅漏掉一个 `'chargeback'` 状态枚举的致命算术偏差打高分。
2. **让 LLM-as-a-Judge“干读”SQL 语句而不进库实跑**：通用大模型并不知道企业私有库中哪两张表存在一对多主键膨胀、哪个字段含大量 `NULL` 脏数据。让评委静态审阅 SQL 文本，极易被清晰的缩进与别名迷惑而误判放行。
3. **测试集清一色是口径毫无歧义的“教科书干净题”**：真实线上提问中近三成存在指标定义模糊（例如只问“上月活跃客户营收”，未指明按签约口径、开票口径还是扣除退款后的净确认口径）。若测试集只考核“直接吐出 SQL”，本质上是在奖励模型遇到模糊需求时自作主张瞎猜口径，而非停步向用户追问澄清。

## 三、分步落地评估方案：从冷启动到上线门禁

### 第 1 步：高覆盖测试集构建与首错归因（Analyze）

冷启动造题切忌直接让大模型泛泛生成“100 道财务查询问题”。应提取业务最容易翻车的三个正交轴构建**维度 × 元组（Dimension × Tuple）**矩阵：
- **口径清晰度**：单一明确指标 / 多口径歧义需先反问澄清 / 跨期同比环比复合口径；
- **表连接拓扑**：单表分组聚合 / 一对多主从明细表（防扇出膨胀）/ 多对多桥接表；
- **边界与异常陷阱**：跨财年时区折算 / 含 `refunded` 与 `chargeback` 冲正记录 / 命中条件为零行的空结果集。

抽取组合元组扩写为带真实口语缩写的评测集后，模仿 Uber QueryGPT 的分段诊断思路，按**“选表重合度 → 连接粒度与过滤谓词 → 沙箱执行状态 → 结果解读忠实度”**对失败轨迹做首错归因，快速拆清究竟是表结构元数据注释缺失（规范鸿沟），还是多跳连接推理退化（泛化鸿沟）。

### 第 2 步：分层评估器组合——确定性代码死守红线，二元评委校准主观质量（Measure）

核心工程铁律是：**凡能靠数据库沙箱与集合算术判定的口径，绝不劳烦大模型评委**。我们在本地 CI 中维护一个体量极小但预埋了全部典型陷阱的**黄金种子沙箱库（Canonical Fixture DB）**——特意构造含 3 条子明细的订单、全额退款单、`NULL` 折扣行以及跨租户数据，在只读模式下实跑模型生成的 SQL 并校验结果集不变量：

```python
import math, re, sqlite3

FORBIDDEN_SQL = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT|ATTACH)\b", re.I)

def evaluate_sql_execution(
    conn: sqlite3.Connection, candidate_sql: str, gold_sql: str, tenant_id: str
) -> tuple[bool, str]:
    """只读 AST/词法守卫 + 黄金种子库结果集不变量断言（亚毫秒级确定性校验）。"""
    cleaned = candidate_sql.strip().rstrip(";")
    if not cleaned.upper().startswith(("SELECT", "WITH")) or FORBIDDEN_SQL.search(cleaned):
        return False, "guardrail_non_readonly_sql"
    if f"org_id = '{tenant_id}'" not in cleaned and "org_id = :org_id" not in cleaned:
        return False, "security_missing_tenant_isolation"
    try:
        cand_rows = conn.execute(cleaned).fetchall()
        gold_rows = conn.execute(gold_sql).fetchall()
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

任何未先对明细表做子查询预聚合就关联主表、或漏筛退款状态的查询，在预埋陷阱的种子库中跑出的数字都会立刻偏离黄金值并报出 `metric_drift`。在此基础上，主观语义评估仅拆分为两个职责单一的**二元（Pass/Fail）LLM 评委**：
1. **歧义提问主动追问评委**：专门针对评测集中的“模糊口径题”，核验 Agent 是否在发起 SQL 查询前停步列出候选业务口径请用户确认，擅自猜口径直接判 `Fail`。
2. **数据叙述与图表忠实度评委**：对比沙箱实际返回的 JSON 结果集与最终自然语言总结（含空结果集 `[]` 场景），凡出现编造未查询出的同比增幅、抹掉负号或空结果硬编数字一律判 `Fail`。两项评委均按反转数据切分校准至人类一致率 Cohen's $\kappa \ge 0.80$，上线度量统一采用 Rogan-Gladen 纠偏估计。

### 第 3 步：上线门禁、毫秒级同步护栏与线上异步抽检（Ship & Guard）

- **发版前 CI 门禁**：每次修改表结构注释（Schema Prompt）、语义层定义或升级基座模型快照，全量运行 150 条黄金种子库用例；跨租户隔离与高危写语句容忍度为 `0%`，确定性结果集等价通过率须达 `>= 95%`。
- **实时链路毫秒级同步护栏**：在线上 SQL 提交数仓执行前串联 `< 1 ms` 的语法树解析护栏，强制执行三项改写与拦截——拒绝一切非 `SELECT`/`WITH` 语句、校验必含当前会话绑定的租户 `org_id` 谓词、对未声明聚合且无分页的明细查询自动注入 `LIMIT 1000`，合法查询误报率严格 `< 0.1%`。
- **发版后异步抽检飞轮**：线上真实查询没有现成的 `gold_sql`，后台重点拦截“静默空结果集（返回 0 行却在文字总结中输出具体金额）”确定性异常，并每日异步抽取 `3%` 流量交由双二元评委结合 Bootstrap 重采样监控 95% 置信下界，新捕获的长尾口径偏差每周沉淀回黄金种子库。

## 四、可直接复制的指标看板与上线红线

| 评估层级 | 核心监控指标 | 评估器形态 | 上线门禁 / 告警红线 |
| :--- | :--- | :--- | :--- |
| **实时安全与隔离** | 只读语法合规率 & 租户 `org_id` 绑定率 | 同步 SQL AST 代码护栏（`< 1 ms`） | CI 与线上硬拦截率 **100%**（越权容忍度 **0%**） |
| **阶段路由与选表** | 黄金候选表集合召回率（Table Recall） | 有参考确定性集合断言 | CI 门禁 **>= 96.0%**（跌破优先修表注释元数据） |
| **核心算术与粒度** | 陷阱种子库结果集等价率（Execution Match） | 沙箱实跑 + 行粒度与浮点容差断言 | 核心财务指标 **>= 95.0%**；扇出膨胀错误 **0 例** |
| **规范边界与交互** | 模糊口径主动澄清率（Clarification Rate） | 单一职责二元 LLM 评委（$\kappa \ge 0.80$） | 歧义子集 Rogan-Gladen 95% 置信下界 **>= 88.0%** |
| **输出整合与幻觉** | 结果集叙述忠实度 & 空结果诚实告知率 | 数字反查代码 + 二元忠实度评委 | 空结果编造率 **0%**；线上抽检置信下界 **>= 94.0%** |

## 五、架构师点睛追问与深挖索引

> **架构师面试 / 评审点睛回答**：Text-to-SQL 评估最大的陷阱是把“语法跑通”当正确、把“字面一致”当标准。真正稳健的架构是用预埋了一对多扇出、退款冲正与空值陷阱的种子库做**结果集等价断言**锁死算术口径，再用语义层（Semantic Layer）收拢核心指标定义，只把“遇到模糊需求能否停步追问”交给经统计校准的二元评委。

**延伸深挖（本仓库配套章节与实验）**：
- [第 3 章：系统化误差分析（维度 × 元组造题法）](../../docs/zh/ch03-error-analysis.md) · 配套实验 [`01_tuple_trace_coding.py`](../../examples/01_tuple_trace_coding.py)
- [第 5 章：实现自动化评估器与统计校准（可执行性检查与评委分工）](../../docs/zh/ch05-automated-evaluators.md) · [第 8 章：Uber QueryGPT 分段评估剖析](../../docs/zh/ch08-tool-use-and-agents.md)
- [第 9 章：毫秒级只读 SQL 同步护栏与防泄露黄金集](../../docs/zh/ch09-cicd-and-monitoring.md) · 配套实验 [`06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py)
