# 案例 01：Text-to-SQL 与数据分析 Agent —— 当语法零报错但算错业务口径时怎么测？

[← 返回案例目录](README.md) · [English Version](../en/01-text-to-sql-and-data-agent.md)

在企业日常运营中，数据分析 Agent 让财务、运营和业务负责人直接用自然语言提问，自动生成 SQL 查询数据仓库并输出结论。早期演示时面对单表查询往往对答如流，可一旦接入上百张真实业务宽表，就会频繁出现“SQL 语法完全合法、几十毫秒返回数字，算出来的金额却偏离业务口径好几倍”的隐蔽事故。当同一句提问有十几种等价 SQL 写法、常规监控又抓不到任何报错时，我们该如何建立可靠的自动化评估防线？

> **核心破局思路**：不要去比对 SQL 字符串长得像不像，而是准备一个预埋了脏数据与多表关联陷阱的只读测试数据库，直接对比候选 SQL 与标准 SQL 跑出来的结果集是否一致。客观算术与权限边界全部交给代码核对，只把“遇到模糊提问会不会主动追问”和“文字总结是否忠实还原数字”交给简单的二元评委。

## 一、问题是怎么发生的：真实业务场景下的故障拆解

不少团队容易被公开榜单的高分误导。前沿模型在简单学术基准上准确率超过 85%，但在涵盖复杂多表结构与业务规则的 Spider 2.0 真实企业数仓评测中，632 个任务的通过率骤降至 `15.1%–21%`。Uber 数据团队复盘每月承载 120 万次查询的内部工具 QueryGPT 时也证实，线上坏案极少是语法错误，绝大多数源于选错了表、搞错了主从表关联粒度，或漏掉了默认状态过滤条件。

我们来看一个财务查询的真实复现。业务负责人提问：“帮我查一下 2026 年第四季度企业级客户的净营收总额”，底层数仓包含客户表 `customers`、订单主表 `orders`（含整单金额与订单状态）以及平均每单有 2.3 行商品记录的明细表 `order_items`：

```sql
-- 故障 SQL 示例：语法合法且 40ms 返回，但净营收被虚增了 2.55 倍
SELECT
    ROUND(SUM(o.total_amount_usd), 2) AS q4_enterprise_net_revenue
FROM orders o
JOIN customers c    ON o.customer_id = c.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE c.tier = 'enterprise'
  AND o.created_at >= '2026-10-01'
  AND o.created_at < '2027-01-01';
-- 错误 1：未做预聚合就直接 JOIN 一对多明细表 order_items，整单金额被重复累加。
-- 错误 2：漏写了 o.status NOT IN ('refunded', 'chargeback')，未剔除退款与拒付订单。
```

这段查询踩中了两个典型陷阱：一是订单主表与明细表一对多连接时未先聚合，一笔含三件商品的订单把整单金额重复加了三次；二是公司财务定义的“净营收”必须剔除已退款（`refunded`）和拒付（`chargeback`）订单，模型却只按字面列名简单相加。

然而在数据库和应用性能监控（APM）看来，这次请求语法合规、耗时仅 40 毫秒，接口顺利返回 HTTP `200 OK`。业务方看到精确到分位的数字很难察觉底层关联翻倍，失真的数据就这样悄然流进了经营周报。

## 二、为什么常见的评估测法拦不住这类问题？

发现问题后，很多团队第一反应会尝试下面几种直观的评估方式，但往往很快就会碰壁：

1. **拿生成的 SQL 文本或语法树和标准答案做字面比对**。同一需求既可用 `WITH` 预聚合，也可用 `EXISTS` 子查询，字面差异虽大却完全等价；反过来，漏写 `'chargeback'` 只差十几个字母，文本相似度高达 95%，算出的金额却是错的。
2. **不进数据库实跑，让大模型评委“静态阅读”SQL 打分**。通用模型并不了解企业私有库的主外键一对多关系和 `NULL` 脏数据分布。只要 SQL 缩进工整、列名合理，静态审阅很容易被表面形式迷惑，漏放重复累加漏洞。
3. **测试集里清一色放没有歧义的“标准题”**。现实中近三成提问并未指明要看“签约额”“开票额”还是“净确认营收”。只考核直接写 SQL，等于变相鼓励模型遇到模糊需求时瞎猜口径，而不是先停下来向用户确认。

## 三、落地评估方案：分三步搭起可靠防线

要把这类隐患真正管住，核心原则是**凡能用代码算准的客观事实绝不交给大模型猜，主观沟通体验再拆成简单的通过/不通过二元判断**，分三步落地：

### 第一步：构造覆盖边界情况的测试集

围绕真实故障场景精选 150 道黄金测试用例：提问侧既覆盖口径明确的常规统计与同比环比计算，也放入两成口径含糊的提问考核主动追问；沙箱数据库侧则刻意预埋一单多品明细、退款冲正单、`NULL` 折扣、多租户记录以及返回零行 `[]` 的边界数据。

排查失败用例时，将链路拆为“选表 → 连接与过滤条件 → 沙箱执行 → 文字总结”四步并执行**首错归因**，只记录流水线里第一个出错的环节。若第一步就选错了表，便直接归因于选表层，不再重复计入下游报错，避免优化方向失焦。

### 第二步：确定性代码校验打头阵，二元评委兜底主观项

算术口径完全交给 Python 代码与只读陷阱种子库裁决。下面的评估函数依次完成四项检查：拦截非只读高危语句、校验 `org_id` 租户隔离条件、在沙箱库实跑候选 SQL 与标准 SQL，最后比对返回行数（聚合粒度）与数值列是否在万分之一容差内一致：

```python
import math, re, sqlite3
FORBIDDEN_SQL = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT|ATTACH)\b", re.I)

def evaluate_sql_execution(conn: sqlite3.Connection, candidate_sql: str, gold_sql: str, tenant_id: str) -> tuple[bool, str]:
    """校验只读安全与租户隔离，并在陷阱种子库上比对候选 SQL 与标准 SQL 的结果集。"""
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

剩下的两项主观体验交给两个“通过/不通过（`Pass/Fail`）”二元大模型评委，并事先与人工盲标对齐至一致性 $\kappa \ge 0.80$：**模糊口径追问评委**检查遇到歧义提问时是否在查库前主动请用户确认口径；**解读忠实度评委**核对文字回复与返回 JSON，严禁编造同比增幅或对着空集 `[]` 硬编金额。

由于大模型评委自身也有误判率，直接看原始通过率容易高估系统质量。我们先用人工校准集测出评委的灵敏度与特异度，再通过 Rogan-Gladen 公式做偏差校准并计算 95% 置信下界，只有置信下界达标才允许发版。

### 第三步：线上同步安全拦截与低成本抽检

线上实时链路只跑 `< 1 ms` 的确定性检查：通过 SQL 语法树硬拦截非 `SELECT/WITH` 语句、校验会话 `org_id` 绑定并自动补齐 `LIMIT 1000`（误拦率 `< 0.1%`）；若数据库返回 0 行而草稿回复却出现金额数字，当场拦截并提示“当前条件下暂无数据”。

后台每天异步抽取 `3%` 的线上问答交由二元评委审计，持续监控 Rogan-Gladen 置信下界。一旦新业务表或新问法触发指标波动，当天即可将脱敏坏案回流至 150 条黄金测试集完成回归加固。

## 四、核心评估指标与架构师小结

| 评估层级 | 监控指标 | 评估方式 | 参考准入基线 |
| :--- | :--- | :--- | :--- |
| **实时安全与隔离** | 只读合规率与租户 `org_id` 绑定率 | 同步 SQL 语法树检查（`< 1 ms`） | 违规拦截率 **100%**（越权 **0 例**） |
| **选表路由准确性** | 标准候选表集合召回率 | 确定性表名集合比对 | CI 发版门禁 **>= 96.0%** |
| **算术口径与粒度** | 陷阱种子库结果集等价率 | 沙箱实跑 + 行数与浮点断言 | 核心口径 **>= 95.0%**（关联膨胀 **0 例**） |
| **模糊需求交互** | 歧义提问主动追问澄清率 | 校准二元评委（$\kappa \ge 0.80$） | Rogan-Gladen 95% 下界 **>= 88.0%** |
| **文字解读可靠性** | 数字忠实度与空集诚实告知率 | 空集数字反查 + 二元忠实度评委 | 空集编造 **0 例**；置信下界 **>= 94.0%** |

> **架构师小结**：做扎实 Text-to-SQL 评估最大的收获，往往不是写出更复杂的提示词，而是看清哪些逻辑根本不该让大模型每次现场重拼。当测试集反复暴露某几张主从表容易发生一对多关联膨胀，或“净营收”总漏筛冲正状态时，治本之策是把预聚合逻辑与状态口径下沉到数仓语义层或标准视图（View）中。用语义层收拢复杂口径，再用陷阱种子库守住结果集回归，数据分析 Agent 才能真正让业务团队放心依赖。

**延伸阅读与配套实验**：
- [第 3 章：系统化误差分析与测试集构建](../../docs/zh/ch03-error-analysis.md) · 配套实验 [`01_tuple_trace_coding.py`](../../examples/01_tuple_trace_coding.py)
- [第 5 章：自动化评估器与统计校准](../../docs/zh/ch05-automated-evaluators.md) · [第 8 章：工具调用与 QueryGPT 分段评估](../../docs/zh/ch08-tool-use-and-agents.md)
- [第 9 章：线上同步护栏与生产监控闭环](../../docs/zh/ch09-cicd-and-monitoring.md) · 配套实验 [`06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py)
