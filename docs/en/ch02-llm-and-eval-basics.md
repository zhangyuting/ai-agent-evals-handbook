# Chapter 2  LLM Components, Prompting, and Evaluation Modes

Understanding the Three Gulfs from Chapter 1 gives us a diagnostic vocabulary, but before we can evaluate an agent in practice, we need to open the black box and inspect its moving parts. Every architectural component added to an LLM system expands what the product can accomplish—and simultaneously introduces a distinct class of failure modes.

Imagine building an internal inbox assistant for a customer-support team to extract the sender's name and summarize core requests from incoming emails. Day one might require nothing more than a single model call. As requirements grow, you may want the assistant to handle multi-turn follow-up questions, look up prior support tickets, normalize messy phone numbers into a standard database format, and eventually decide on its own which internal systems to query before drafting a response. Walking step by step along that progression reveals the five core building blocks of modern LLM agents and introduces **OpsPilot**, the enterprise case study running through the rest of this book.

> **Where This Chapter Fits**
>
> - **Position in the Book**: Part I, Chapter 2 — dissects the five foundational agent components, introduces the OpsPilot case study, and establishes an absolute-evaluation-first strategy.
> - **Problem It Solves**: Teams prematurely over-engineer open-ended multi-agent loops and vector databases, or rely on pairwise "Model A sounds nicer than Model B" comparisons before verifying whether either candidate is safe to ship.
> - **Minimum Viable Start vs. Scale-Up**: Start with modular, version-controlled prompts, a transparent BM25 retrieval baseline, hard loop step limits, and reference-free checks; curate a 50–100 example reference-based golden set as multi-step workflows mature.

## 2.1 The Five Foundational Components of an LLM Agent

In Chapter 1, we defined an LLM agent broadly as any component that takes input, invokes a language model one or more times, optionally retrieves context or executes external tools, and produces an output. Before wiring components together, one architectural decision shapes everything downstream: **how much autonomy to grant the agent**. At the low-autonomy end of the spectrum, deterministic application code fixes the exact sequence of steps and uses the LLM strictly to fill structured slots. At the high-autonomy end, the model decides dynamically at every step which tool to invoke and when to stop. Greater autonomy buys flexibility on open-ended problems, but it rapidly expands the space of possible execution trajectories.

> **Architect's Field Notes: Autonomy Is a Credit Line Paid Back in Testing Interest**
>
> Engineers often gravitate toward fully autonomous open loops because fixed pipelines feel unglamorous. In production, however, every notch you dial autonomy to the right multiplies the branching paths your system can take—and doubles the guardrail and evaluation tax required to keep it safe. Follow a disciplined rule of thumb: **never make an LLM guess an execution order that deterministic code can wire explicitly**. Reserve agentic discretion strictly for the one or two steps that genuinely require interpreting unstructured intent.

At the API boundary, commercial and open-weights models share a standard chat-completion interface driven by a `messages` list of dictionaries (our code examples use the unified Python client `LiteLLM`). Each message specifies a `role` and `content` across four standard roles: `system` establishes global identity and behavioral constraints; `user` supplies the end user's or upstream caller's task; `assistant` records prior model replies to maintain history; and `tool` returns external function outputs back into context. Whenever a multi-turn pipeline behaves erratically, check first that `user` and `assistant` turns alternate cleanly—out-of-order message roles are a remarkably common source of subtle bugs.

Starting from a single LLM call and layering on conversation history, retrieval, tool execution, and iterative control yields the five-stage component staircase of modern agent engineering (Figure 2-1 illustrates this progression).

![Figure 2-1  Evolution from a single LLM call to a multi-step agent loop](assets/fig-02-01-agent-components.svg)

### Single LLM Calls and Multi-Turn Conversations

The simplest architecture is a **single LLM call**: one prompt goes in, one completion comes out, with no retrieval, external tools, or looping. **Multi-turn conversations** require no special model machinery beyond appending each `assistant` response and subsequent `user` follow-up to the `messages` list and passing the accumulated transcript on the next call. The snippet below demonstrates both an initial email summary and a second-turn follow-up:

```python
from litellm import completion

messages = [
    {"role": "system", "content": "You summarize support emails and answer follow-up questions."},
    {"role": "user", "content": "Summarize this customer email:\n\n" + email_text},
]
resp1 = completion(model="gpt-4o-2024-08-06", messages=messages, temperature=0.0)
first_reply = resp1["choices"][0]["message"]["content"]

messages.append({"role": "assistant", "content": first_reply})
messages.append({"role": "user", "content": "Did the sender mention a preferred callback method?"})
resp2 = completion(model="gpt-4o-2024-08-06", messages=messages, temperature=0.0)
```

Two details in those twelve lines directly safeguard evaluation integrity. First, most provider APIs default to a sampling `temperature` greater than zero, meaning two runs on identical input can produce different phrasings. During evaluation, either set `temperature=0.0` to maximize reproducibility or sample multiple runs per input and compute confidence intervals (covered in Chapter 5). Second, the call pins an immutable dated snapshot `"gpt-4o-2024-08-06"` rather than a floating alias so silent upstream provider updates cannot shift your evaluation baseline overnight. Once conversations grow beyond a handful of turns, teams must also manage context-window truncation and early-constraint forgetting—challenges we tackle systematically in Chapter 6.

### Retrieval

Sometimes the immediate input lacks the background needed to act sensibly. If a customer sends a one-line email saying, "I still cannot log in," the assistant cannot tell whether the issue involves password reset or multi-factor authentication without checking the customer's recent support tickets. **Retrieval-Augmented Generation (RAG)** bridges this gap in two stages: first retrieve the most relevant records from an external corpus, then inject those records alongside the user's query into the prompt.

Retrieval strategies generally fall into two families. **Keyword-based retrieval** (exemplified by BM25) ranks documents by weighted lexical overlap; it runs with minimal latency and makes matches immediately transparent, though it can miss synonyms ("sign-in failure" versus "unable to access console"). **Embedding-based retrieval** maps queries and documents into dense vector spaces and ranks by cosine similarity, capturing semantic paraphrases well while occasionally blurring exact error codes or version numbers. Once retrieval enters the architecture, output quality depends jointly on *whether the retriever surfaced the right evidence* and *whether the generator stayed faithful to that evidence*—a decoupling we formalize in Chapter 7.

### Tool Calling and the Agent Loop

Whenever a workflow requires exact arithmetic, live database queries, or strict format normalization, deterministic code functions—exposed to the model as **tools**—are vastly more dependable than probabilistic token prediction. If an email contains a casually typed callback number such as (415) 555-9021 with an extension, while the CRM requires strict E.164 formatting, stuffing dozens of country-code rules into a prompt invites needless errors; exposing a ten-line `normalize_phone` function lets deterministic code guarantee formatting. Under standard tool-calling APIs, you advertise each function's name, purpose, and JSON Schema parameters; the model emits structured `tool_calls` requests when needed; your host application validates and executes the function; and the return payload is appended as a `tool` message.

Combining tool execution with an iterative loop—where the model inspects each tool observation and decides autonomously whether to call another tool or return a final answer—creates the **agent loop**, often called the **ReAct** (Reason + Act) pattern. Strip away the abstractions of any agent framework and its core reduces to a bounded `for` loop:

```python
import json

MAX_STEPS = 8  # Hard step ceiling prevents runaway retry loops
for _ in range(MAX_STEPS):
    resp = completion(model="gpt-4o-2024-08-06", messages=messages, tools=tools, temperature=0.0)
    msg = resp["choices"][0]["message"]
    if not msg.get("tool_calls"):
        final_answer = msg.get("content", "")
        break
    messages.append(msg)
    for call in msg["tool_calls"]:
        result = execute_validated_tool(call["function"]["name"], json.loads(call["function"]["arguments"]))
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
```

Two non-negotiable engineering safeguards govern production agent loops. First, enforce an explicit step ceiling (such as `MAX_STEPS = 8`) and wall-clock request timeout so repeated tool errors cannot spin indefinitely and drain API budgets. Second, treat every state-mutating tool—modifying databases, issuing refunds, or sending external notifications—as untrusted user input at the host boundary, validating arguments and authorization before execution. When an architecture further coordinates multiple specialized sub-agents, evaluation must inspect not only each agent's final output, but also whether context and intermediate state survive inter-agent handoffs intact.

Across the industry, teams increasingly adopt the **Model Context Protocol (MCP)** to connect agents to external tool servers through a standardized discovery interface rather than writing bespoke integration wrappers. While convenient, MCP introduces two evaluation hazards absent from locally hardcoded functions: first, remote tool servers can silently rename parameters or alter return payloads (**schema drift**), breaking yesterday's working agent; second, an enterprise MCP server often exposes forty or fifty cross-departmental tools at once, requiring strict verification that the agent remains confined to its authorized least-privilege allowlist (explored in depth in Chapter 8).

## 2.2 Meet the Running Case Study: OpsPilot

To ground every error-analysis table, statistical calibration formula, and production guardrail across this book in one coherent, reproducible system, we built **OpsPilot** (implemented in `examples/opspilot_core.py`). OpsPilot assists an enterprise cloud provider's site-reliability and financial-operations teams with **cloud incident triage** and **Service Level Agreement (SLA) billing credit adjudication**.

OpsPilot serves three commercial subscription tiers, each governed by distinct contractual thresholds and communication norms:

- **Free Self-Serve Tier (`free_tier`)**: 99.0% availability target, ineligible for cash SLA credits (\$0 maximum payout), restricted to public status updates and self-service troubleshooting guides.
- **Growth Tier (`growth`)**: 99.9% availability target, eligible for SLA credits after 45 or more minutes of monthly unplanned downtime, capped at 15% of the monthly invoice total, requiring clear and empathetic prose free of raw internal stack traces.
- **Enterprise Platinum Tier (`enterprise_platinum`)**: 99.95% availability target, eligible for SLA credits after 15 or more minutes of monthly unplanned downtime, capped at 30% of the monthly invoice total, requiring formal executive root-cause-analysis (RCA) tone that avoids casual slang and never leaks internal container pod hostnames.

Across all tiers, routine `scheduled_maintenance_minutes` are strictly excluded from SLA breach calculations. At the tool layer, the company's internal MCP server exposes 40 operational and financial endpoints—including high-risk administrative actions such as `delete_production_cluster` and `wire_bank_transfer`. Following least-privilege principles, OpsPilot is authorized to access only six tools, cleanly partitioned by operational risk:

- **Three read-only query tools**: `search_runbooks` (retrieves operational runbooks and SLA credit rules), `query_cloud_metrics` (fetches regional availability, latency, and maintenance windows for canonical services), and `get_customer_invoice` (fetches monthly invoice IDs, subscription tiers, billed totals, and ticket notes). Because these tools mutate no external state, OpsPilot may invoke them autonomously.
- **Three irreversible write tools**: `issue_sla_credit` (commits a dollar refund against a verified invoice), `restart_service` (triggers a rolling microservice restart tied to an active incident ticket), and `send_incident_email` (dispatches an official incident or credit notice to customer stakeholders). Because these actions carry immediate external consequences, they are governed by strict parameter validation and confirmation contracts (Table 2-1 summarizes all six authorized tools).

Table 2-1  The Six Authorized Tools Exposed to OpsPilot

| Tool Name | Access Mode | Key Input Parameters | Domain Responsibility |
| :--- | :--- | :--- | :--- |
| `search_runbooks` | Read-only | `query`, `service`, `top_k` | Retrieve operational runbooks and SLA credit policies |
| `query_cloud_metrics` | Read-only | `service`, `metric`, `start_date`, `end_date`, `region` | Query service uptime, latency, and maintenance minutes |
| `get_customer_invoice` | Read-only | `customer_id`, `billing_month` | Look up monthly invoice ID, customer tier, total, and notes |
| `issue_sla_credit` | Irreversible write | `customer_id`, `invoice_id`, `credit_usd`, `sla_breach_minutes`, `reason` | Commit an official USD SLA credit against an invoice |
| `restart_service` | Irreversible write | `service`, `region`, `force`, `ticket_id` | Trigger a rolling service restart linked to an active ticket |
| `send_incident_email` | Irreversible write | `recipient_email`, `customer_tier`, `subject`, `body` | Dispatch external incident RCA or credit confirmation email |

In `examples/opspilot_core.py`, all six tools enforce strict Pydantic v2 parameter schemas—such as requiring invoice identifiers to match `INV-YYYY-NNNNN` and validating cloud region enums—laying the groundwork for deterministic code assertions in Chapters 5 and 8.

## 2.3 Prompt Engineering and Retrieval Baselines

Once components are wired together, day-to-day behavioral consistency depends on structured prompt templates and interpretable retrieval baselines.

### Modular, Version-Controlled Prompt Templates

Early prototypes often cram every instruction into a single monolithic block of prose, where tweaking one sentence inadvertently disturbs another behavior. Production prompts work far better as **modular prompt templates** organized around eight clear structural elements: **Role** anchors domain persona; **Objective** defines task success; **Instructions** enumerate explicit dos and don'ts; **Context** holds retrieved or user-supplied records; **Reasoning** specifies whether intermediate analysis is expected; **Output Format** locks down machine-parsable schemas; **Examples** calibrate granularity via one or two input-output demonstrations; and **Delimiters** (Markdown headings or XML tags) isolate trusted instructions from untrusted external data. Below is a compact modular triage template:

```markdown
### Role and Objective
You are an enterprise cloud support triage assistant. Extract structured ticket fields accurately.

### Instructions
- Summarize only the newest message; ignore quoted forwarding threads prefixed with `>`.
- Rely strictly on explicit statements in the email; output `null` for missing fields.

### Output Format
Return valid JSON only: {"sender": "...", "service": "...", "key_requests": ["..."]}

### Incoming Email
{{email_body}}
```

The real engineering payoff of modular sections is **single-line surgical maintenance**. When error analysis reveals that the model copies legal confidentiality footers into `key_requests`, you add one exclusion bullet under `### Instructions`. When a downstream router needs an urgency tier or next-action recommendation, you add one key under `### Output Format`—without untangling a sprawling wall of unstructured prose.

Two practical nuances deserve emphasis. First, tailor **reasoning guidance** to the model family: explicit "think step by step" prompts often boost accuracy on standard non-reasoning chat models, whereas native reasoning models (such as OpenAI's o-series or DeepSeek-R1) already generate internal chains of thought—forcing rigid step-by-step instructions onto them can degrade performance or waste tokens. Second, store prompt templates as standalone files in Git rather than inline string literals, and log the **prompt version hash alongside the pinned model snapshot and raw input** on every trace so quality shifts can be attributed cleanly. Placing static system rules and tool schemas at the very top of the prompt—while pushing dynamic timestamps and per-request context to the bottom—also maximizes provider KV-cache hits (cutting input token bills by over seventy percent, as quantified in Chapter 12).

### BM25 Retrieval Baselines and Ambiguity Contracts

When adding retrieval to an agent, resist deploying a complex vector database on day one; establish a fast, transparent **BM25 keyword baseline** first. Across enterprise runbooks, error codes, and service identifiers, lexical overlap runs in sub-millisecond time and makes every top-ranked hit self-explanatory. Standing up a BM25 baseline with `rank_bm25` takes ten lines of Python:

```python
import numpy as np
from rank_bm25 import BM25Okapi

corpus = [
    "Runbook 101: payments-core-v2 connection pool exhaustion and scaling steps",
    "Runbook 102: stateful-kafka-broker partition leader drain safety procedure",
    "Policy 205: enterprise_platinum monthly 30% SLA credit cap rules",
]
bm25 = BM25Okapi([doc.lower().split() for doc in corpus])
scores = bm25.get_scores("drain stateful-kafka-broker safely before restart".lower().split())
best_doc = corpus[int(np.argmax(scores))]
```

Once error analysis confirms that users frequently miss lexical matches due to colloquial phrasing, layer dense embeddings on top and fuse both ranked lists via **Reciprocal Rank Fusion (RRF)** into a **hybrid search** pipeline—letting BM25 anchor exact identifiers while embeddings capture semantic paraphrases.

Equally important, write unambiguous tool parameter descriptions (for instance, stating explicitly that telemetry queries accept canonical `payments-core-v2` rather than legacy shorthand `payments`) and declare an explicit **autonomy contract for ambiguous requests**: when a user omits the target cloud region or asks to "draft an apology note," should the agent adopt **(a) a cautious policy** (ask a clarifying question or return a text draft without invoking write tools) or **(b) an autonomous policy** (infer the likeliest parameters and execute)? OpsPilot's four-line v0.1 prompt left `free_tier` zero-payout rules, maintenance exclusions, legacy alias normalization, and write-confirmation rules completely unstated; locking those boundaries explicitly into the v0.2 prompt contract turned erratic guesses into predictable, testable behavior.

## 2.4 Two Fundamental Evaluation Setups: Absolute and Comparative

Once an agent prototype runs end to end, every evaluation technique in the literature ultimately answers one of two engineering questions. First, judging a single output against an explicit quality bar to ask, *"Is this system good enough to ship?"*—known as **absolute evaluation**. Second, placing two or more candidate outputs side by side on the same input to ask, *"Which alternative is better?"*—known as **comparative evaluation** (Figure 2-2 contrasts these two setups).

![Figure 2-2  Structural comparison of absolute and comparative evaluation](assets/fig-02-02-eval-setups.svg)

### Absolute Evaluation: Reference-Based and Reference-Free

For teams building a concrete product, getting a reliable absolute evaluation in place comes first. Depending on whether ground-truth target outputs exist upfront, absolute evaluation follows two paths:

- **Reference-based evaluation** compares the agent's output directly against human-verified **ground truth**—such as an extracted invoice ID, an exact SLA breach minute calculation, or an expected tool-call sequence. It offers crisp objectivity where a single right answer exists, but curating high-quality references takes effort, and rigid string comparison on open-ended prose can unfairly penalize alternative phrasings that are equally helpful.
- **Reference-free evaluation** requires no pre-written target answer, instead checking outputs directly against **intrinsic quality criteria** via deterministic code rules or a calibrated LLM judge (for example, verifying that required JSON keys are present, every cited uptime percentage appears in a preceding tool response, and tone matches `enterprise_platinum` standards).

When starting cold with zero labeled data, reference-free checks offer the fastest launchpad. As an agent matures into long-horizon, multi-step tool calling and RAG workflows, however, **steadily curating even 50 to 100 reference-based golden examples** delivers enormous leverage: reference-free LLM judges frequently miss subtle intermediate arithmetic or state-handoff bugs across multi-step traces, whereas human-verified ground truth anchors automated judge calibration and guards critical paths against silent regressions. Conveniently, the trace-reading workflow in Chapter 3 harvests these golden examples as a natural byproduct.

### Comparative Evaluation: Pairwise Selection and Leaderboards

Once a single configuration clears your absolute quality bar and you want to choose between two prompt revisions, chunking strategies, or candidate models, **pairwise comparison** and multi-option **leaderboards** (like public LMArena rankings or internal configuration tournaments) shine. Keep the operational sequence straight: use absolute evaluation first to answer **"Is this safe to ship?"**, and comparative evaluation second to ask **"Which passing candidate is better?"** If two candidate prompts both over-refund twenty percent of ineligible claims, picking the slightly politer winner via pairwise preference still ships a broken system. Once candidates pass absolute guardrails, rapid pairwise blind tests and live A/B experiments become powerful optimization tools (Table 2-2 summarizes when each setup applies).

Table 2-2  Comparison of Absolute and Comparative Evaluation Setups

| Evaluation Setup | Core Engineering Question | Typical Implementation | Best Fit and Key Limitation |
| :--- | :--- | :--- | :--- |
| Absolute (Reference-based) | Does output match verified ground truth? | Exact field, parameter, or math match | Ideal for deterministic targets and regression; requires labels |
| Absolute (Reference-free) | Does output satisfy explicit quality rules? | Code schema assertions, binary LLM judges | Fast cold start; scales directly to unlabeled live traffic |
| Comparative | Is Candidate A better than Candidate B? | Blind pairwise preference, leaderboards, A/B tests | Great for choosing among viable options; cannot prove readiness |

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **Corporate Expense-Audit Agents**: Resist starting with an open-ended multi-agent debate loop. Wire a deterministic three-step pipeline (structured receipt OCR → tax-authority verification API → single modular prompt checking travel-policy exceptions) so LLM autonomy is confined strictly to judging whether an entertainment justification is plausible.
> - **Internal Developer Documentation Q&A**: Stand up a transparent BM25 baseline first to lock onto exact error codes, CLI flags, and config keys, paired with reference-free code assertions verifying valid doc URLs and rejecting invented flags—long before running pairwise style comparisons.
> - **Outbound Sales and Lead Follow-Up Agents**: State an explicit ambiguity contract under `### Instructions` in your modular template: when a prospect replies vaguely ("Let's revisit next quarter"), the agent must only log a draft CRM note and never autonomously schedule follow-up calls or promise custom discounts.
>
> *Reference implementation: `examples/opspilot_core.py` (six-tool Pydantic contracts and modular prompt evolution).*

## 2.5 Summary

Single model calls, conversation history, retrieval, tool execution, and iterative control loops give agents progressively richer capabilities while expanding the space of potential failures. Disciplined teams grant only as much autonomy as the task demands, organize instructions into version-controlled modular templates, start retrieval with an interpretable BM25 baseline, and establish absolute pass/fail readiness before running comparative tournaments.

As soon as that initial prototype meets diverse domain inputs, unexpected failures begin to pile up. How do we turn a messy pile of execution logs into an actionable engineering roadmap? Chapter 3 enters the Analyze phase, walking through cold-start query synthesis and grounded-theory trace coding.

## 2.6 Review Questions

1. ★ Why must every logged execution trace record both the prompt-template version hash and the exact dated model snapshot (such as `gpt-4o-2024-08-06`) alongside the input and output?
2. ★ Compared with a single monolithic paragraph of instructions, how does a modular prompt template separated into `Role`, `Instructions`, and `Output Format` simplify iterative maintenance after error analysis?
3. ★★ When connecting an agent via MCP to an enterprise tool server exposing 40 endpoints—only 6 of which belong to the agent's job—what two evaluation risks arise beyond locally hardcoded functions?
4. ★★ Among OpsPilot's six authorized tools, why should read-only `query_cloud_metrics` and state-mutating `issue_sla_credit` operate under different autonomy rules when a user's prompt is ambiguous?
5. ★★★ Why do teams typically begin with reference-free checks during cold start, yet gain outsized long-term returns from curating 50 to 100 reference-based golden examples as agents grow into multi-step workflows?
