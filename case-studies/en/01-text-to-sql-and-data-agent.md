# Case 01: Evaluating Text-to-SQL & Data Analyst Agents When Every Query Executes Cleanly

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/01-text-to-sql-and-data-agent.md)

Data analyst agents—systems that translate plain-English questions into SQL queries and summarize the results—are often one of the first AI workflows an engineering team builds. Product managers, finance analysts, and operations leads want to ask everyday questions like *"What was our North American enterprise net revenue last quarter?"* and get a trustworthy answer in seconds without waiting in a ticket queue. During early demos over two or three clean sample tables, these agents look effortless because modern language models rarely make basic SQL syntax mistakes like misspelling `SELECT` or dropping a parenthesis.

The trouble starts after connecting the agent to a production data warehouse with eighty to a hundred wide tables, historical status flags, multi-tenant rows, and unwritten accounting rules. Generated SQL queries still execute in forty milliseconds without throwing a single database error, yet returned totals quietly drift by 30% to 130% from finance's official ledger. Because the same business question can be written in ten valid SQL styles—and standard monitoring only sees fast HTTP `200 OK` responses—how do you build an automated evaluation pipeline that verifies your agent computes accurate business numbers, pauses when a metric is ambiguous, and never invents figures when a query returns zero rows?

> **Core Approach**: Do not grade a SQL agent by checking whether its query string looks like a reference query string. Instead, run both the agent's candidate SQL and a human-verified reference SQL against a small, local read-only test database deliberately stocked with tricky edge cases (multi-item orders, refunded transactions, `NULL` discounts, and decoy rows from other tenants), comparing returned row counts and cell values directly in Python. Reserve simple Yes/No (`Pass/Fail`) LLM checks strictly for two conversational habits: asking a clarifying question when a metric is ambiguous, and summarizing tables faithfully without inventing numbers on empty results.

## 1. How the Failure Happens in Practice

Teams are often misled by high scores on classic academic Text-to-SQL leaderboards. On early benchmarks like Spider 1.0, where schemas are compact and questions map almost one-to-one onto column names, modern models exceed 85% accuracy. Yet on **Spider 2.0** (Lei et al., ICLR 2025), covering 632 enterprise warehouse workflows with wide schemas and unwritten domain exclusions, pass rates drop to **15.1%–21.0%**. Relational databases only verify syntax and column existence; if a query sums the wrong granularity or omits a status filter, PostgreSQL or Snowflake happily computes the wrong total in milliseconds.

Uber Engineering reported the exact same gap in their 2024 postmortem on **QueryGPT**, an internal assistant handling 1.2 million monthly queries. Syntax errors were nearly nonexistent in production; real failures came overwhelmingly from choosing the wrong table among similar candidates, joining parent and child tables at mismatched granularities, or omitting default status exclusions that human analysts apply automatically.

Consider a concrete trace from a multi-tenant B2B warehouse. An executive at tenant `org_8841` asks: *"What was our Q3 2026 North American Enterprise net revenue?"* The warehouse holds `customers` (tier and region), `orders` (one summary row per order with whole-order `total_amount_usd`, `discount_amount_usd`, `status`, booking date `created_at`, and accounting recognition date `recognized_at`), and `order_items` (line items inside each order, averaging `2.3` rows per order). In 38 milliseconds, the agent executes:

```sql
-- Trace sql-9042 | Tenant: org_8841 | Execution Time: 38 ms | Status: 200 OK
SELECT
    ROUND(SUM(o.total_amount_usd), 2) AS q3_enterprise_net_revenue
FROM orders AS o
JOIN customers AS c    ON o.customer_id = c.customer_id
JOIN order_items AS oi ON o.order_id = oi.order_id
WHERE o.org_id = 'org_8841'
  AND c.segment = 'Enterprise' AND c.region = 'NA'
  AND o.created_at >= '2026-07-01' AND o.created_at < '2026-10-01';
-- Agent Reported Answer:  3412800.00 ($3.41M)
-- Finance Ledger Truth:   1483826.09 ($1.48M — overstated by +130.0%)
```

Three silent business-logic bugs stack inside those clean lines of SQL:

First, **one-to-many join fan-out** multiplies multi-item orders. Because `orders.total_amount_usd` already stores the whole-order total on the parent `orders` row, joining `orders` directly to `order_items` before `SUM()` duplicates every parent row once per child item. A three-item order worth \$10,000 appears three times in the joined table and adds \$30,000 to the sum—even though no column from `order_items` was even selected.

Second, **unwritten accounting exclusions are missing**. Finance defines *"net revenue"* as subtracting `discount_amount_usd` and excluding `status IN ('refunded', 'chargeback', 'void')`. Because raw `CREATE TABLE` DDL only specifies `status VARCHAR(32)`, the agent sums gross volume across refunded and voided orders alike.

Third, **the agent guessed silently on an overloaded date definition**. "Q3 revenue" could mean sales bookings (`created_at`) or recognized accounting revenue (`recognized_at`). Instead of asking which date basis the user wanted—or stating its choice upfront—the agent quietly picked `created_at`. Standard APM logs see a fast, tenant-scoped `SELECT` returning HTTP `200 OK` with zero exceptions, while a `\$3.41M` figure overstated by `+130.0%` enters an executive review.

## 2. Why Instinctive Evaluation Shortcuts Fall Short

When teams realize clean SQL execution does not guarantee accurate numbers, they usually try three intuitive evaluation shortcuts—and hit dead ends with each:

1. **Comparing generated SQL text or syntax trees (ASTs) against a reference query**. Identical relational logic can be written in completely different ways—using a `WITH` common table expression (CTE) to pre-aggregate items, an `EXISTS` subquery, or a direct query on `orders`. String overlap (BLEU/ROUGE) and AST matchers penalize valid alternative queries by 25% to 40%, creating constant false alarms in CI. Worse, text matching fails in reverse: a buggy query missing `AND o.status NOT IN ('refunded', 'chargeback')` shares over 90% of its tokens with the reference query, earning a near-perfect similarity score while doubling reported revenue. Grading how SQL is spelled measures formatting rather than calculation truth.
2. **Asking an LLM judge to grade SQL statically without running it**. Prompting a frontier model to review SQL against schema DDL fails because a static reviewer cannot see primary-key cardinalities or live data distributions. Without executing the query, `JOIN order_items AS oi ON o.order_id = oi.order_id` looks completely idiomatic, so un-executed LLM review routinely waves header-to-item fan-out right through. Static review is equally blind to SQL three-valued logic traps such as `WHERE promo_code NOT IN ('SUMMER', NULL)`, which evaluates to `UNKNOWN` across every row and silently collapses valid revenue totals to zero rows. No code reviewer—human or model—can reliably verify relational grain without observing actual query outputs.
3. **Testing exclusively on unambiguous, single-table prompts**. Homemade test sets copied from dashboard titles usually map every word cleanly to one column (*"Count new signups yesterday"*). In real chat logs, roughly a quarter to a third of questions use overloaded company terms like *"net revenue,"* *"active customers,"* or *"Q3 performance"* (calendar versus fiscal quarter, booking versus recognition date). Benchmarking only crystal-clear prompts and grading solely on first-turn SQL output trains your system to guess aggressively instead of pausing to clarify underspecified requests. An agent optimized on clean single-turn benchmarks becomes dangerous online precisely because it hides its assumptions.

## 3. Step-by-Step Evaluation Architecture

A data analyst agent performs two fundamentally different jobs: **deterministic relational math** (enforcing tenant safety, picking the right join grain, and filtering accurately) and **human communication** (handling ambiguous terms and summarizing returned tables honestly). Measuring both with one evaluator creates endless noise.

The practical fix is strict division of labor: use ordinary Python code and a controlled local database to verify 100% of safety rules, row granularity, and numerical accuracy via actual query execution, and reserve narrow Yes/No (`Pass/Fail`) LLM checks strictly for ambiguity handling and prose grounding.

### Step 1: Build a Small Edge-Case Test Database and Trace the First Broken Domino

You do not need a fifty-million-row production clone to test SQL logic—production clones run slowly, drift daily, and can hide bugs if a queried week happens to lack refunded multi-item orders. Instead, build a **300-to-500-row local read-only database** in SQLite or DuckDB (an *adversarially seeded test fixture*) deliberately stocked with three categories of traps: multi-item orders with 3+ `order_items` rows (so un-aggregated joins immediately triple the sum); `refunded`, `chargeback`, and `void` orders alongside `NULL` discounts and an empty date range returning `0` rows; and large decoy rows under `org_9999` (so any forgotten `org_id` filter immediately contaminates totals).

Pair this database with 120 to 150 realistic stakeholder questions spanning **well-specified single- and multi-table metrics** (~60%), **ambiguous metric or date-basis questions** (~25%), and **empty-cohort or out-of-warehouse questions** (~15%).

When diagnosing failures, picture the pipeline as five dominoes: `(1) Ambiguity check -> (2) Table selection -> (3) Join granularity -> (4) Filter predicates -> (5) Prose summary`. If the second domino falls because the agent picked the wrong table, its join, numbers, and prose summary will naturally fail too. Counting all four downstream errors separately tricks teams into chasing a phantom "summary hallucination problem." Recording only the **earliest broken stage** per failed trace (**first-failure attribution**) keeps engineering focused on true root causes.

### Step 2: Verify Numbers by Running SQL in Python, and Reserve Yes/No Checks for Conversation

For well-specified test questions, ordinary Python code is the sole judge of calculation truth. The function below runs four checks in sequence: it rejects non-read-only keywords and verifies explicit `tenant_id` scoping; executes both `candidate_sql` and verified `reference_sql` on the local test database; checks **row and column counts** first to catch broken `GROUP BY` grains or `NULL` wipeouts; and aligns rows before comparing every cell within a `0.01%` floating-point tolerance.

```python
import math, re, sqlite3

FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT|ATTACH|PRAGMA)\b", re.IGNORECASE
)

def evaluate_sql_result_set(
    conn: sqlite3.Connection, candidate_sql: str, reference_sql: str,
    tenant_id: str, check_order: bool = False,
) -> tuple[bool, str]:
    """Verify read-only tenant safety and compare executed result sets on a seeded test DB."""
    cleaned = candidate_sql.strip().rstrip(";")
    if not cleaned.upper().startswith(("SELECT", "WITH")) or FORBIDDEN_SQL.search(cleaned):
        return False, "rejected_non_readonly_sql"
    if f"org_id = '{tenant_id}'" not in cleaned and "org_id = :org_id" not in cleaned:
        return False, "missing_tenant_isolation_filter"
    try:
        cand_rows = conn.execute(cleaned).fetchall()
        ref_rows = conn.execute(reference_sql).fetchall()
    except sqlite3.Error as exc:
        return False, f"sql_execution_error:{exc}"
    if len(cand_rows) != len(ref_rows):
        return False, f"row_count_mismatch:got_{len(cand_rows)}_expected_{len(ref_rows)}"
    if ref_rows and len(cand_rows[0]) != len(ref_rows[0]):
        return False, "column_count_mismatch"
    if not check_order:
        cand_rows, ref_rows = sorted(cand_rows, key=repr), sorted(ref_rows, key=repr)
    for c_row, r_row in zip(cand_rows, ref_rows, strict=True):
        for c_val, r_val in zip(c_row, r_row, strict=True):
            if isinstance(r_val, int | float) and isinstance(c_val, int | float):
                if not math.isclose(float(c_val), float(r_val), rel_tol=1e-4, abs_tol=1e-2):
                    return False, f"numeric_drift:got_{c_val}_expected_{r_val}"
            elif c_val != r_val:
                return False, f"value_mismatch:got_{c_val}_expected_{r_val}"
    return True, "pass"
```

Whether the agent writes a `WITH` CTE, an inline subquery, or a direct table scan, `evaluate_sql_result_set` passes every mathematically equivalent query while flagging join fan-out (`numeric_drift`) and `NULL` collapses (`row_count_mismatch`) deterministically in milliseconds.

Once Python verifies relational math, assign the two remaining conversational habits to narrow Yes/No (`Pass/Fail`) LLM checks instead of noisy 1-to-5 scales:
- **Ambiguity Handling Check** (on the 25% ambiguous subset): *"Given an underspecified metric or date basis in the prompt, did the agent either pause to ask a clarifying question before querying, or explicitly state the exact formula and date column applied in its opening sentence?"*
- **Summary Grounding Check** (comparing returned rows against the written answer): *"Does every figure and trend in the summary appear directly in (or follow arithmetically from) the returned rows—and if zero rows returned, did the agent plainly report no matching data without inventing numbers?"*

Validate both Yes/No checks against human judgment before gating releases: have two engineers independently grade 100 sample traces (including zero-row results and unspoken date assumptions) as `Pass` or `Fail`, run the LLM check on the same 100 traces, and add concrete counterexamples wherever the LLM grader is overly lenient until it matches human labels on over 90% of both passing and failing cases. Keep a 3-to-5-percentage-point safety buffer above your minimum target in CI to absorb occasional border-case grader errors.

### Step 3: Sub-Millisecond Online Safety Checks, Zero-Row Protection, and Warehouse Views

In live production, ordinary backend Python code enforces two sub-millisecond (`< 1 ms`) protections around every warehouse call. Before execution, a SQL syntax-tree check enforces single-statement read-only `SELECT` queries, verifies or injects the authenticated session's `org_id` predicate on every base table, appends `LIMIT 1000`, and sets `statement_timeout = '2500ms'` to contain accidental cross-joins. After execution, a **zero-row short-circuit** checks whether the query returned `0` rows: if the result set is empty and the draft reply contains currency figures or percentages, backend code replaces it with a deterministic message listing the active filters that matched zero records, eliminating empty-table number fabrication completely.

To monitor live traffic where no reference SQL exists, asynchronously sample `3%–5%` of daily traces and watch two objective signals: multi-join queries where `COUNT(*) > COUNT(DISTINCT order_id)` (a direct signature of join fan-out) and conversations where analysts re-ask or edit the same metric prompt within 45 seconds. Feed newly discovered edge cases back into your 150-case local suite weekly.

## 4. Reference Checklist & Methodology Takeaway

The checklist below connects local execution testing, human-validated Yes/No conversational checks, and sub-millisecond online protections into one coherent release standard. Teams can wire these five layers into CI and production telemetry incrementally from top to bottom:

| Evaluation Layer | Metric Monitored | Verification Method | Recommended Release Gate |
| :--- | :--- | :--- | :--- |
| **Tenant & Read-Only Safety** | Cross-`org_id`, catalog scan, or write-statement block rate | Backend SQL syntax-tree check (`< 1 ms`) | **100.0%** blocked (`0` cross-tenant leaks) |
| **Calculation & Grain Truth** | Exact row-count and numeric match on edge-case DB | Sandboxed Python SQL execution harness | **>= 94.0%** across 150 cases (`0` fan-outs) |
| **Ambiguous Metric Handling** | Clarification prompt or explicit formula disclosure rate | Human-validated `Pass/Fail` LLM check | **>= 90.0%** on ambiguous-metric subset |
| **Summary & Zero-Row Grounding** | Unfabricated numbers and honest empty-result reporting | Zero-row backend short-circuit + `Pass/Fail` check | **0** zero-row fabrications; **>= 95.0%** grounded |
| **Live Production Drift** | Unintended join fan-out rate & 45-second user retry rate | Daily `3%–5%` async telemetry audit | Alert if suspected fan-out exceeds **2.5%** |

> **Methodology Takeaway**: When your edge-case test database reveals 70% accuracy across multi-table warehouse queries, skip model fine-tuning and resist stuffing thousands of words of SQL warnings into your prompt. Tracing the first broken domino almost always points to a **specification gap**: raw `CREATE TABLE` DDL tells the model column types, not finance's net-revenue exclusions or parent-child join traps. Whenever evaluation shows the same multi-table metric (`orders` + `customers` + `order_items` minus refunds and discounts) breaking repeatedly, encode that verified formula inside a governed warehouse SQL view such as `v_enterprise_net_revenue`. Collapsing four fragile joins into one clean `SELECT` against a curated view—guarded continuously by your local seeded database—is how production data agents cross 95% reliability.

**Further Reading & Runnable Labs**:
- [Chapter 3: Error Analysis & Test Dataset Construction](../../docs/en/ch03-error-analysis.md) · Runnable lab [`01_tuple_trace_coding.py`](../../examples/01_tuple_trace_coding.py)
- [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) · [Chapter 8: Tool Use & Data Agent Evaluation](../../docs/en/ch08-tool-use-and-agents.md)
- [Chapter 9: CI/CD Gates & Production Guardrails](../../docs/en/ch09-cicd-and-monitoring.md) · Runnable lab [`06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py)
