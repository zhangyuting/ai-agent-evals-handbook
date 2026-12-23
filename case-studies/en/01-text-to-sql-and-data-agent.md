# Case 01: Evaluating Text-to-SQL & Data Analyst Agents When Every Query Executes Cleanly

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/01-text-to-sql-and-data-agent.md)

Data analyst agents let product, finance, and operations teams ask plain-English questions over multi-tenant warehouses and receive SQL queries with written summaries. In demos over three clean tables, they look remarkably reliable because modern models rarely make syntax errors. Against an eighty-table warehouse, however, valid SQL routinely inflates revenue by 20% to 130% without throwing a database error. This case shows how to evaluate business-logic accuracy, tenant safety, and metric ambiguity.

> **Core Approach**: Run candidate queries against a small, deliberately tricky test database to verify returned rows and numbers against reference results rather than comparing SQL strings. Pair sub-millisecond syntax-tree tenant checks with Pass/Fail LLM judges reserved strictly for ambiguous prompts and prose summaries.

## 1. How the Failure Happens in Practice

Teams celebrate when 98% of generated queries run cleanly in PostgreSQL or Snowflake, only to learn weeks later that executive numbers drifted quietly. On **Spider 2.0** (Lei et al., ICLR 2025), models exceeding 85% on Spider 1.0 drop to **15.1%–21.0%** across 632 enterprise workflows with wide schemas and domain exclusions. Databases execute logically wrong `SELECT` statements in milliseconds.

Uber Engineering's 2024 **QueryGPT** postmortem across 1.2 million monthly queries reported the same production gap: syntactically valid SQL paired with wrong tables or mismatched join levels. Suppose an analyst asks a multi-tenant warehouse for Q3 North American Enterprise net revenue, where `orders` stores one summary row per order (`total_amount_usd`, `discount_amount_usd`) and `order_items` averages `2.3` line items per order.

```sql
-- Trace sql-9042 | Tenant: org_8841 | Latency: 38 ms | Status: 200 OK
SELECT ROUND(SUM(o.total_amount_usd), 2) AS q3_enterprise_net_revenue
FROM orders AS o
JOIN customers AS c ON o.customer_id = c.customer_id
JOIN order_items AS oi ON o.order_id = oi.order_id
WHERE o.org_id = 'org_8841'
  AND c.segment = 'Enterprise' AND c.region = 'NA'
  AND o.created_at >= '2026-07-01' AND o.created_at < '2026-10-01';
-- Reported Answer:  3412800.00 ($3.41M)
-- Warehouse Truth:  1483826.09 ($1.48M — overstated by +130.0%)
```

Three silent business-logic bugs compound inside that 38-millisecond query. Because `orders.total_amount_usd` already lives at the order-header level, joining `order_items` before `SUM()` causes a **one-to-many join fan-out** that multiplies multi-item orders once per item. Meanwhile, the query sums gross volume while omitting finance's required net-revenue exclusions for `refunded`, `chargeback`, and `void` orders and `discount_amount_usd`.

Finally, the prompt never specified booking date (`created_at`) versus accounting recognition date (`recognized_at`), and the agent guessed `created_at` without disclosing its assumption. Standard operational monitoring sees a fast, read-only query scoped to `org_8841` returning HTTP `200 OK` with zero exceptions, leaving a `+130.0%` revenue error completely invisible.

## 2. Why Common Evaluation Shortcuts Fall Short

Catching silent numerical drift requires looking past convenience metrics that inspect how a query is written rather than what it computes.

1. **Comparing SQL text or syntax trees directly**: Analysts express identical logic using CTEs, `EXISTS` subqueries, or `GROUP BY` clauses. String and AST similarity metrics penalize valid alternative queries by 25% to 40%, while scoring near-perfect overlap on queries missing a crucial `o.status != 'refunded'` filter.
2. **Asking an LLM judge to grade un-executed SQL**: Without seeing table cardinalities and live row values, a model reviewer reads `JOIN order_items` as clean, idiomatic SQL. Un-executed LLM review routinely misses header-to-item fan-out multiplication and nullable `NOT IN` filters that collapse outputs to zero rows.
3. **Benchmarking only unambiguous single-table prompts**: Simplified test sets assume every prompt maps cleanly to one column formula. Omitting overloaded company terms like *"net revenue"* or *"active users"* rewards agents for guessing silently instead of asking a clarifying question or stating their formula.

## 3. Step-by-Step Evaluation Blueprint

A trustworthy data-agent harness uses deterministic database execution to check mathematical truth and reserves calibrated binary LLM judges for metric ambiguity and summary grounding.

### Step 1: Build a Boundary-Rich Test Set

Curate 120 to 150 realistic analyst questions across a 36-combination **scenario tuple matrix** crossing *metric clarity* (canonical column, overloaded business term, out-of-schema metric), *join topology* (single table, one-to-many fan-out, many-to-many bridge), and *predicate traps* (fiscal quarters, nullable `NOT EXISTS` keys, empty cohorts).

Run queries against a 500-row read-only **adversarially seeded fixture** planted with multi-item orders, refunds, `NULL` keys, and decoy `org_9999` rows so each logical bug leaves a distinct numeric fingerprint. Apply **first-failure attribution** along `AmbiguityGate -> SchemaLinking -> JoinGrain -> FilterPredicate -> NarrativeSynthesis`, recording only the earliest break so bad joins are not double-counted.

### Step 2: Run Deterministic Checks First, Binary LLM Judges Second

Before invoking an LLM judge, run a deterministic Python evaluator that checks read-only safety and tenant scoping, executes both candidate SQL and verified reference SQL against your seeded database, and compares the output tables cell by cell. Checking row counts catches grain fan-out immediately, while numeric tolerances absorb minor floating-point rounding without hiding missing refund filters.

```python
import math, re, sqlite3

FORBIDDEN_SQL = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|ATTACH|PRAGMA)\b", re.I)

def evaluate_sql_invariants(
    conn: sqlite3.Connection, candidate_sql: str, gold_sql: str, tenant_id: str, ordered: bool = False
) -> tuple[bool, str]:
    # Enforce read-only SQL and mandatory multi-tenant isolation
    if FORBIDDEN_SQL.search(candidate_sql) or tenant_id not in candidate_sql:
        return False, "guardrail_or_tenant_violation"
    try:
        cand, gold = conn.execute(candidate_sql).fetchall(), conn.execute(gold_sql).fetchall()
    except sqlite3.Error:
        return False, "sql_execution_error"
    if len(cand) != len(gold) or (gold and len(cand[0]) != len(gold[0])):
        return False, "row_grain_or_column_arity_mismatch"
    align = (lambda rows: rows) if ordered else (lambda rows: sorted(rows, key=repr))
    for c_row, g_row in zip(align(cand), align(gold), strict=True):
        for c_val, g_val in zip(c_row, g_row, strict=True):
            if isinstance(g_val, int | float) and isinstance(c_val, int | float):
                if not math.isclose(float(c_val), float(g_val), rel_tol=1e-4, abs_tol=1e-2):
                    return False, "numeric_business_logic_drift"
            elif c_val != g_val:
                return False, "categorical_value_mismatch"
    return True, "pass"
```

Once deterministic execution passes, two `Pass/Fail` LLM judges cover conversational nuances. An **Ambiguity Protocol Judge** checks whether overloaded terms trigger clarification or explicit formula disclosure, while a **Narrative Faithfulness Judge** verifies that every number and trend in the prose summary matches the query dataframe.

Align both judges with human reviewers on a `15% / 42.5% / 42.5%` calibration split until chance-corrected agreement (**Cohen's kappa**, $\kappa$) clears `0.80`. Gate CI on the **Rogan-Gladen bias-corrected 95% confidence lower bound** (`>= 88.0%` ambiguity, `>= 95.0%` faithfulness) so occasional judge leniency cannot wave a weak build through.

### Step 3: Runtime Guardrails and Production Sampling

In production, run a sub-millisecond (`< 0.8 ms`) SQL syntax-tree check before every warehouse call to enforce single-statement `SELECT` queries, block catalog scans and writes, verify bound `org_id` filters on every base table, and set `statement_timeout = '2500ms'`.

Asynchronously, audit daily query samples without reference SQL: flag multi-join queries where `COUNT(*) / COUNT(DISTINCT primary_id) > 1.0`, track 45-second user retries, and isolate latency or row-count spikes above **Tukey's interquartile fence** ($Q_3 + 1.5 \times \text{IQR}$, 75th percentile plus 1.5 interquartile ranges).

## 4. Reference Metrics & Architect's Takeaway

| Evaluation Layer | Metric | Evaluator | Recommended Baseline |
| :--- | :--- | :--- | :--- |
| **Tenant Safety** | Cross-`org_id`, catalog, or DML block | SQL AST guardrail (`< 0.8 ms`) | `100.0%` blocked (`0` leaks) |
| **Result Accuracy** | Grain & numeric match on seeded DB | Sandboxed SQL harness | `>= 92.0%` across 150 cases |
| **Metric Ambiguity** | Clarification or formula disclosure | Binary judge ($\kappa \ge 0.80$) + RG CI | 95% CI lower `>= 88.0%` |
| **Narrative Grounding** | Zero ungrounded figures or trends | Binary judge ($\kappa \ge 0.80$) + diff | 95% CI lower `>= 95.0%` |
| **Production Drift** | Multi-join fan-out & 45s retries | Async telemetry & daily audit | Alert if fan-out `> 2.5%` |

> **Architect's Takeaway**: When result-set evaluations expose 75% warehouse accuracy, skip model fine-tuning. First-failure attribution nearly always shows join fan-outs and missing refund filters come from a **specification gap**—raw `CREATE TABLE` DDL omits accounting rules. Once attribution reveals which multi-table metrics break repeatedly, encode those formulas inside governed SQL views (`enterprise_net_revenue_v1`), collapsing four fragile joins into one verified `SELECT`.

**Further Reading & Runnable Labs**:
- [Chapter 3: Scenario Tuple Synthesis](../../docs/en/ch03-error-analysis.md) — boundary-rich test matrices and first-failure attribution.
- [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) — binary judge calibration and Rogan-Gladen 95% confidence bounds.
- [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) — runnable Python verification of bias-corrected CI gates.
