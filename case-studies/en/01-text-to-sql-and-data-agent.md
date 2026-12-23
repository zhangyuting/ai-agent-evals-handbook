# Case 01 | Text-to-SQL & Data Analyst Agents: Catching Silent Business-Logic Bugs When Every Query Executes Cleanly

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/01-text-to-sql-and-data-agent.md)

> **30-Second Executive Snapshot**
>
> - **Category**: `Coding & Data · Text-to-SQL · Sandboxed Result-Set Invariants`
> - **Production Constraint**: Multi-tenant B2B analytics warehouse (85 tables, 400M+ rows), strict row-level tenant isolation (`org_id`), sub-3-second interactive query SLA, zero tolerance for corrupted executive KPIs.
> - **The Classic Interview / Architecture Review Prompt**: *"Our Text-to-SQL agent achieves 98% syntactic execution success on PostgreSQL, yet finance leaders stopped using it after one week because revenue numbers drift by 20% to 130%. How do you evaluate business-logic accuracy, valid equivalent SQL formulations, and underspecified executive questions without brittle SQL string matching?"*
> - **Core Architectural Thesis**: Grade **executed result-set invariants against adversarially seeded database fixtures** rather than SQL surface text, enforce sub-millisecond AST read-only and tenant-scoping guardrails prior to execution, and reserve calibrated binary LLM judges strictly for metric-ambiguity handling and narrative faithfulness.

---

## 1. Anatomy of a Production Failure: Why "Working" Agents Fail Silently

Syntactic execution rate is the most deceptive vanity metric in enterprise data agents. An agent connected to a clean semantic schema with modern tool-calling models rarely emits broken SQL syntax. Instead, it fails silently: the database engine executes a logically flawed query in 40 milliseconds, returns HTTP 200 with a plausible floating-point aggregate, and the agent confidently narrates a fabricated financial trend into a board presentation.

Consider a real-world failure trace from a SaaS revenue analytics assistant when a VP of Finance asks: *"What was our Q3 2026 net revenue across Enterprise accounts in North America?"*

```sql
-- [Trace ID: sql-9042] User Org: org_8841 | Latency: 38 ms | DB Status: SUCCESS (1 row)
-- Agent-generated PostgreSQL query:
SELECT
    ROUND(SUM(o.total_amount_usd), 2) AS q3_enterprise_net_revenue
FROM orders AS o
JOIN customers AS c
    ON o.customer_id = c.customer_id
JOIN order_items AS oi
    ON o.order_id = oi.order_id
WHERE o.org_id = 'org_8841'
  AND c.segment = 'Enterprise'
  AND c.region = 'NA'
  AND o.created_at >= '2026-07-01'
  AND o.created_at <  '2026-10-01';

-- Executed Result Returned to Agent:  q3_enterprise_net_revenue = 3412800.00
-- Ground-Truth Warehouse Value:       q3_enterprise_net_revenue = 1483826.09 (+130.0% error!)
```

Every monitoring dashboard built on operational telemetry marks trace `sql-9042` green: zero Python exceptions, zero PostgreSQL syntax errors, valid `org_id` filtering, and sub-50ms query latency. Yet the returned `\$3,412,800.00` overstates actual net revenue (`\$1,483,826.09`) by 2.3x due to three compounding domain errors:

1. **One-to-many join fan-out**: `orders.total_amount_usd` is stored at the order-header grain (`1` row per order). Because the agent unnecessarily joined `order_items` (`2.3` line items per Enterprise order on average) before applying `SUM(o.total_amount_usd)`, every multi-item order was multiplied by its line-item count.
2. **Omitted business-status exclusions**: In finance policy, *net revenue* excludes rows where `o.status IN ('refunded', 'chargeback', 'void')` and deducts `o.discount_amount_usd`. The agent computed gross booked order volume instead.
3. **Undisclosed temporal ambiguity**: The prompt did not specify *booked order date* (`o.created_at`) versus *recognized invoice date* (`o.recognized_at`), and the agent silently guessed without stating its assumption.

---

## 2. Three Common Evaluation Anti-Patterns

1. **Exact SQL String or AST Matching Against One Reference Query**: Relational algebra permits many valid formulations—CTEs, `EXISTS` semi-joins, or `QUALIFY` window filters. Token similarity (`BLEU`/`ROUGE`) or strict AST equality penalizes valid equivalent SQL by 25–40%, while perversely scoring 0.90+ on a query that matches surface tokens yet omits `AND o.status != 'refunded'`.
2. **Un-Executed LLM-as-a-Judge Inspection of Raw SQL Text**: Asking a judge model *"Is this SQL accurate?"* fails on join cardinality and `NULL` semantics. Without executing against row distributions, a judge reads `JOIN order_items oi ON o.order_id = oi.order_id` as idiomatic SQL, missing header-grain fan-out and three-valued logic traps (`NOT IN` returning zero rows whenever a nullable subquery contains a single `NULL`).
3. **Testing Only Unambiguous Single-Table Prompts**: Public benchmarks like Spider assume a 1:1 mapping from prompt to SQL. In production, roughly one-third of executive questions use overloaded terms (*"active users"*, *"net revenue"*, *"churn"*). Zero ambiguous test cases train teams to reward blind SQL hallucination over asking a clarifying question.

---

## 3. Step-by-Step Evaluation Blueprint: From Cold Start to Launch Gate

### Step 1: High-Coverage Test Synthesis & First-Failure Attribution (Analyze)

Build a **Dimension × Tuple** test matrix ([Chapter 3](../../docs/en/ch03-error-analysis.md)) across three orthogonal axes:

- **Metric Clarity**: `(1) Governed canonical metric`, `(2) Overloaded business term requiring clarification or assumption disclosure`, `(3) Out-of-schema metric`.
- **Join Topology**: `(1) Single-table grain`, `(2) 1-to-N header-to-line-item fan-out trap`, `(3) M-to-N bridge table requiring entity deduplication`.
- **Temporal & NULL Edge Cases**: `(1) Fiscal vs. calendar quarter`, `(2) Nullable exclusion set (NOT EXISTS vs. NOT IN)`, `(3) Legitimate empty-cohort trap`.

Expand 36 tuples into 120 analyst traces and apply **first-failure attribution** across `AmbiguityGate -> SchemaLinking -> JoinGrain -> FilterPredicate -> NarrativeSynthesis` so a `JoinGrain` bug is never double-counted as a downstream narrative failure.

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Binary Judges Second (Measure)

Anchor deterministic evaluation in **adversarial fixture seeding** ([Chapter 5](../../docs/en/ch05-automated-evaluators.md)). Construct a compact SQLite/PostgreSQL fixture (`~500` rows) where every failure mode yields a distinct numeric fingerprint: multi-item orders trip fan-out joins, refunded/chargeback rows trip gross-vs-net bugs, `NULL` keys trip `NOT IN` filters, and `org_9999` decoy rows trip tenant leaks. Execute candidate and gold SQL against this read-only fixture to verify result-set invariants:

```python
import math, re, sqlite3

FORBIDDEN_SQL = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|ATTACH|PRAGMA)\b", re.I)

def evaluate_sql_invariants(
    conn: sqlite3.Connection, candidate_sql: str, gold_sql: str, tenant_id: str, ordered: bool = False
) -> tuple[bool, str]:
    if FORBIDDEN_SQL.search(candidate_sql) or tenant_id not in candidate_sql:
        return False, "guardrail_or_tenant_violation"
    try:
        cand, gold = conn.execute(candidate_sql).fetchall(), conn.execute(gold_sql).fetchall()
    except sqlite3.Error:
        return False, "sql_execution_error"
    if len(cand) != len(gold) or (gold and len(cand[0]) != len(gold[0])):
        return False, "row_grain_or_column_arity_mismatch"
    align = (lambda r: r) if ordered else (lambda r: sorted(r, key=repr))
    for c_row, g_row in zip(align(cand), align(gold), strict=True):
        for c_val, g_val in zip(c_row, g_row, strict=True):
            if isinstance(g_val, int | float) and isinstance(c_val, int | float):
                if not math.isclose(float(c_val), float(g_val), rel_tol=1e-4, abs_tol=1e-2):
                    return False, "numeric_business_logic_drift"
            elif c_val != g_val:
                return False, "categorical_value_mismatch"
    return True, "pass"
```

Next, add **two orthogonal binary (`Pass`/`Fail`) LLM judges** ([Chapter 4](../../docs/en/ch04-collaborative-evaluation.md)): (1) **Ambiguity Protocol Judge** (on ambiguous tuples, did the agent ask for clarification or state its exact metric formula up front?) and (2) **Narrative Faithfulness Judge** (does every prose figure and trend direction match the returned dataframe?). Align each rubric on 30 dual-rated traces ($\kappa \ge 0.80$), split 200 labeled traces `15% / 42.5% / 42.5%`, and gate releases on the **Rogan-Gladen** 95% Bootstrap CI lower bound.

### Step 3: Release Gate, Sub-Millisecond Guardrails & Async Sampling (Ship & Guard)

Before any query hits production, enforce a **`< 0.8 ms` synchronous SQL AST guardrail** ([Chapter 9](../../docs/en/ch09-cicd-and-monitoring.md)): allow only single-statement `SELECT` ASTs, block `pg_catalog` / `information_schema` enumeration, verify parameterized `org_id = :tenant_id` predicates on every base table, and set `statement_timeout = '2500ms'` plus `LIMIT 1000`. In async monitoring ([Chapter 11](../../docs/en/ch11-trace-data-analysis.md)), prioritize human review for multi-join traces where `COUNT(*) / COUNT(DISTINCT primary_id) > 1.0` (live fan-out signal), zero-row results followed by 45-second user re-queries, and latency outliers above Tukey's $Q_3 + 1.5 \times \text{IQR}$ fence.

---

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Tenant & Read-Only Safety** | Unauthorized table / cross-`org_id` / DML block rate | Deterministic SQL AST Guardrail (`< 1 ms`) | **`100.0%`** block rate in CI (`0` leaks tolerated) |
| **Business-Logic Result Accuracy** | Exact grain & numeric invariant match on seeded DB | Deterministic Sandbox Execution Harness | **`>= 92.0%`** exact result-set match across 150 golden tuples |
| **Underspecified Metric Handling** | Clarification or explicit assumption disclosure rate | Calibrated Binary Judge ($\kappa \ge 0.80$) | Rogan-Gladen 95% CI lower bound **`>= 88.0%`** |
| **Executive Narrative Grounding** | Zero ungrounded numbers or fabricated causal claims | Calibrated Binary Judge + Regex Number Diff | Rogan-Gladen 95% CI lower bound **`>= 95.0%`** |
| **Live Production Drift** | Silent join fan-out ratio & 45s user re-query rate | Async Telemetry & Stratified Daily Audit | Page on-call if fan-out anomaly rate **`> 2.5%`** |

---

## 5. Staff-Architect Interview Clincher & Deep-Dive Links

> **Staff-Level Clincher**: When an interviewer asks how you lift Text-to-SQL accuracy from 75% to 95% after building this evaluation harness, resist jumping to fine-tuning. Point out that most `JoinGrain` and `FilterPredicate` failures exposed by result-set evals reflect a **Specification Gulf** inside the data warehouse itself: forcing an LLM to rediscover 14 fragile join and refund-exclusion rules from raw DDL on every turn is an anti-pattern. Once your axial failure matrix proves that header-to-item fan-out and status exclusions drive 60% of errors, the highest-leverage fix is **offloading deterministic metric logic into governed read-only SQL views or a semantic metric tool** (e.g., `enterprise_net_revenue_v1`), shrinking a 4-table error-prone join into a single verified `SELECT`.

**Deep-Dive References in This Repository**:
- [Chapter 1: The Three Gulfs & Offloading Deterministic Logic](../../docs/en/ch01-introduction.md) and [Chapter 3: Dimension × Tuple Synthesis & First-Failure Coding](../../docs/en/ch03-error-analysis.md) ([`examples/01_tuple_trace_coding.py`](../../examples/01_tuple_trace_coding.py)).
- [Chapter 5: Deterministic Evaluators First & Rogan-Gladen 95% CI Launch Gates](../../docs/en/ch05-automated-evaluators.md) ([`examples/03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) · [Live Rogan-Gladen CI Gate Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1)).
- [Chapter 9: Sub-Millisecond Synchronous Guardrails](../../docs/en/ch09-cicd-and-monitoring.md) and [Chapter 11: Trace EDA & Tukey IQR Outlier Fences](../../docs/en/ch11-trace-data-analysis.md) ([`examples/06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py)).
