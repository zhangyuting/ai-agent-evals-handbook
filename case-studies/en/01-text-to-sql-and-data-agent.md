# Case 01 | Text-to-SQL & Data Analyst Agents: Catching Silent Business-Logic Bugs When Every Query Executes Cleanly

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/01-text-to-sql-and-data-agent.md)

> **30-Second Executive Snapshot**
>
> - **Evaluation Pillar**: `Pillar 01 · Sandboxed Result-Set Invariants & Adversarial Fixture Seeding (Ch 1, Ch 3, Ch 5)`
> - **Where It Breaks in Production**: Multi-tenant B2B warehouses (80+ tables, strict `org_id` isolation, `< 3s` SLA) where valid SQL returns silently inflated KPIs.
> - **Architecture Review / Interview Prompt**: *"Our Text-to-SQL agent hits 98% PostgreSQL execution success, yet revenue figures drift by 20% to 130%. How do you evaluate business logic and metric ambiguity without SQL string matching?"*
> - **Core Architectural Blueprint**: Execute candidate SQL against adversarially seeded fixtures to verify result-set invariants, enforce `< 0.8 ms` AST tenant guardrails, and reserve binary judges for ambiguity and narrative grounding.

## 1. Documented Industry Failure Mode & Empirical Evidence

Syntactic execution rate is a deceptive vanity metric for data agents. On **Spider 2.0** (Lei et al., ICLR 2025), frontier models exceeding 85% on Spider 1.0 drop to **15.1%–21.0%** across 632 real warehouse workflows with multi-table schemas and domain exclusions. Databases execute logically wrong `SELECT` queries in milliseconds, keeping operational dashboards green while KPIs drift.

**Uber Engineering's `QueryGPT`** postmortem (2024, across 1.2M monthly queries) documented pervasive table-selection and join-grain hallucinations, proving golden SQL result evaluation is mandatory beyond syntax execution. The `Canonical Diagnostic Trace` below executes in 38 ms yet overstates net revenue by `+130.0%`:

```sql
-- Canonical Diagnostic Trace [sql-9042] | Org: org_8841 | 38 ms | Status: OK
SELECT ROUND(SUM(o.total_amount_usd), 2) AS q3_enterprise_net_revenue
FROM orders AS o
JOIN customers AS c ON o.customer_id = c.customer_id
JOIN order_items AS oi ON o.order_id = oi.order_id
WHERE o.org_id = 'org_8841'
  AND c.segment = 'Enterprise' AND c.region = 'NA'
  AND o.created_at >= '2026-07-01' AND o.created_at < '2026-10-01';

-- Executed Result:  3412800.00 ($3.41M reported)
-- Warehouse Truth:  1483826.09 (+130.0% silent error!)
```

- **One-to-many join fan-out**: `orders.total_amount_usd` lives at the order-header grain, so joining `order_items` (`2.3` items/order) before `SUM()` multiplies multi-item orders.
- **Omitted status exclusions**: Net revenue excludes `o.status IN ('refunded', 'chargeback', 'void')` and deducts `o.discount_amount_usd`, whereas the query sums gross volume.
- **Undisclosed temporal ambiguity**: The query filters booked date `o.created_at` instead of recognized date `o.recognized_at` without stating its assumption.

## 2. Three Common Evaluation Anti-Patterns

1. **Exact SQL String or AST Matching**: Equivalent SQL uses CTEs, `EXISTS` semi-joins, or window filters. Token matching penalizes valid queries by 25%–40% while scoring 0.90+ on SQL missing `o.status != 'refunded'`.
2. **Un-Executed LLM Judge Inspection**: Without row distributions, judges read `JOIN order_items` as idiomatic SQL. They miss header-grain fan-out and nullable `NOT IN` queries returning zero rows.
3. **Unambiguous Single-Table Prompts Only**: Simplified benchmarks assume every prompt maps 1:1 to SQL. Omitting overloaded terms (*"net revenue"*, *"active users"*) rewards silent guessing over asking clarifying questions.

## 3. Step-by-Step Evaluation Blueprint: From Triage to Launch Gate

### Step 1: Test Set Construction & First-Failure Attribution (Analyze)

Build a 36-tuple **Dimension × Tuple** matrix ([Chapter 3](../../docs/en/ch03-error-analysis.md)) across 120 analyst traces:

- **Scenario axes**: Cross `Metric Clarity` (canonical, overloaded, out-of-schema) with `Join Topology` (single-table, 1-to-N fan-out, M-to-N bridge) and `Temporal/NULL Traps` (fiscal quarters, nullable `NOT EXISTS`, empty cohorts).
- **Adversarial fixture seeding**: Seed a 500-row read-only fixture where multi-item orders, refunds, `NULL` keys, and `org_9999` decoys yield unique numeric error fingerprints.
- **First-failure attribution**: Tag failures at the earliest break in `AmbiguityGate -> SchemaLinking -> JoinGrain -> FilterPredicate -> NarrativeSynthesis` to prevent double-counting.

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Judges Second (Measure)

Grade result-set invariants deterministically first ([Chapter 5](../../docs/en/ch05-automated-evaluators.md)). Execute candidate and gold SQL against the seeded fixture to verify tenant predicates, row grain, arity, and numeric tolerances before calling LLM judges:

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

- **Ambiguity Protocol Judge ($\kappa \ge 0.80$)**: Binary (`Pass`/`Fail`) judge checking whether overloaded metric prompts trigger clarification or formula disclosure ([Chapter 4](../../docs/en/ch04-collaborative-evaluation.md)).
- **Narrative Faithfulness Judge ($\kappa \ge 0.80$)**: Binary judge verifying every prose figure matches the dataframe across an inverted `15% / 42.5% / 42.5%` split.

### Step 3: Statistical Launch Gate & Runtime Guardrails (Ship & Guard)

- **Rogan-Gladen 95% CI gate**: Require `100.0%` tenant safety, `>= 92.0%` seeded result match, and 95% CI lower bounds `>= 88.0%` (ambiguity) and `>= 95.0%` (faithfulness).
- **SQL AST guardrail (`< 0.8 ms`)**: Enforce single-statement `SELECT` ASTs, block catalog scans, verify parameterized `org_id` predicates, and cap `statement_timeout = '2500ms'` ([Chapter 9](../../docs/en/ch09-cicd-and-monitoring.md)).
- **Live fan-out & outlier triage**: Audit multi-join queries where `COUNT(*) / COUNT(DISTINCT primary_id) > 1.0`, 45s user retries, and outliers above Tukey's $Q_3 + 1.5 \times \text{IQR}$ fence ([Chapter 11](../../docs/en/ch11-trace-data-analysis.md)).

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Tenant Safety** | Cross-`org_id`, catalog, or DML block rate | SQL AST Guardrail (`< 0.8 ms`) | **`100.0%`** block (`0` leaks) |
| **Result Accuracy** | Grain & numeric match on seeded DB | Sandbox Execution Harness | **`>= 92.0%`** across 150 tuples |
| **Metric Ambiguity** | Clarification or formula disclosure | Binary Judge ($\kappa \ge 0.80$) + RG | 95% CI lower **`>= 88.0%`** |
| **Faithfulness** | Zero ungrounded figures or trends | Binary Judge ($\kappa \ge 0.80$) + Diff | 95% CI lower **`>= 95.0%`** |
| **Production Drift** | Fan-out ratio & 45s user re-queries | Async Telemetry & Daily Audit | Page if fan-out **`> 2.5%`** |

## 5. Architect's Systematic Takeaway & Deep-Dive Links

> **Staff-Level Clincher**: Skip fine-tuning when result-set evals expose 75% warehouse accuracy. Most `JoinGrain` and `FilterPredicate` errors stem from a **Specification Gulf** in raw DDL schemas rather than reasoning deficits. Once attribution proves fan-out joins and refund exclusions drive 60% of bugs, offload metric rules into governed SQL views (`enterprise_net_revenue_v1`), collapsing four fragile joins into one verified `SELECT`.

- [Chapter 1: Offloading Deterministic Logic](../../docs/en/ch01-introduction.md) · [Chapter 3: Tuple Synthesis](../../docs/en/ch03-error-analysis.md) · [`01_tuple_trace_coding.py`](../../examples/01_tuple_trace_coding.py).
- [Chapter 5: Rogan-Gladen 95% CI Gates](../../docs/en/ch05-automated-evaluators.md) · [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) · [Live CI Gate Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1).
- [Chapter 9: Sub-Millisecond Guardrails](../../docs/en/ch09-cicd-and-monitoring.md) · [Chapter 11: Tukey IQR Fences](../../docs/en/ch11-trace-data-analysis.md) · [`06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py).
