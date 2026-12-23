# Chapter 1  Understanding AI Agents and Evaluation

In late 2022, after his grandmother passed away, Canadian passenger Jake Moffatt visited Air Canada's website to book a last-minute flight. Uncertain how bereavement discounts worked, he asked the airline's customer-support chatbot. The chatbot replied in confident, helpful prose: Moffatt could book a regular-priced ticket immediately and submit a bereavement refund claim within 90 days of travel to recover the fare difference.

Moffatt followed the instructions, purchased the ticket, and flew to the funeral. When he later filed his refund request, human support representatives rejected it. Air Canada's actual policy stated the exact opposite: bereavement fares had to be requested prior to travel, and retroactive claims were strictly disallowed. Moffatt took the airline to the British Columbia Civil Resolution Tribunal. During the proceedings, Air Canada argued that its chatbot was a "separate legal entity" responsible for its own negligent misrepresentations. In February 2024, the tribunal rejected that defense (*Moffatt v. Air Canada*, 2024), ruling that a company is legally accountable for all information provided by an agent on its website and ordering Air Canada to pay damages. Shortly afterward, the airline quietly took the chatbot offline.

Looking back, nobody outside the company can say with certainty what triggered that specific reply—whether the model misread an internal policy page or blended Air Canada's rules with pretraining knowledge from another carrier that permitted post-travel refunds. What is unmistakable is the engineering failure around it: before exposing the chatbot to grieving passengers, no systematic pre-launch evaluation verified its answers against high-stakes ticketing rules, and after launch, no production monitoring flagged policy-violating financial promises. Shipping an unevaluated agent to real customers puts both revenue and institutional credibility directly at risk.

> **Where This Chapter Fits**
>
> - **Position in the Book**: Opening chapter — draws the architectural boundary between an LLM agent and its surrounding application, and establishes the Three Gulfs diagnostic compass alongside the Analyze–Measure–Improve loop.
> - **Problem It Solves**: A base model tops public leaderboards and passes a dozen casual local tests, yet makes costly policy errors in production, leaving the team arguing vaguely over whether to swap models or fine-tune.
> - **Minimum Viable Start vs. Scale-Up**: Start today by running a one-minute Three Gulfs triage on every bad output and closing obvious prompt ambiguities immediately; layer on systematic trace coding and statistical release gates across subsequent chapters.

## 1.1 What Is an Agent, and What Is Evaluation?

In casual conversation, the word *agent* often conjures up an autonomous system planning dozens of steps and orchestrating a fleet of external APIs. For evaluation engineering, a broader and more practical definition serves far better: any software component driven by a large language model to interpret inputs, exercise judgment, and produce outputs inside a product is an **LLM agent**. This spectrum spans a wide range. At the simplest end sits a single LLM call with no external tools; at the complex end sits an iterative loop that searches documents, invokes APIs, inspects intermediate results, and adapts its plan across multiple turns. Chapter 2 unpacks each building block along this spectrum.

Before designing evaluations, it helps to draw a clean boundary between the **agent** and its **surrounding application**. The agent is the LLM-powered core responsible for interpreting requests, reasoning over context, selecting tools, and generating responses. The surrounding application encompasses all the conventional software infrastructure wrapped around that core: user interfaces, authentication, relational databases, API gateways, queues, and deployment containers. When something breaks in production, some defects belong to the agent—picking the wrong tool, dropping a date filter, or emitting malformed JSON—while others belong to the surrounding application, such as a database connection timeout, truncated UI rendering, or a broken upstream webhook. Separating the two keeps debugging focused. Our focus throughout this book is evaluating the agent side of that boundary.

Why do traditional software testing and classical machine learning validation struggle when applied directly to LLM agents?

Conventional software obeys deterministic formal logic: identical inputs yield identical outputs, and correctness reduces to crisp boolean assertions. Classical machine learning introduces probabilistic behavior, yet its output space is usually constrained to predefined class labels or numerical targets where accuracy, precision, or F1 can be computed directly against fixed ground truth. LLMs operate without a formal behavioral specification and generate open-ended, variable outputs. Running the exact same prompt twice can yield different phrasings or even different tool-call trajectories. Worse, quality is inherently multidimensional: a reply can state every literal fact accurately while adopting an inappropriate tone, or sound polished and authoritative while fabricating its central conclusion, or satisfy four user constraints while quietly ignoring the fifth.

Because quality cannot be reduced to a single deterministic unit test, teams need systematic **evaluation**—**rigorous methods for understanding and measuring the quality of an LLM application**. Effective evaluation pairs qualitative discovery of *how* a system fails with quantitative measurement of *how often* each failure occurs. Once built, clear and interpretable evaluations integrate into an application's architecture in four primary ways:

- **Monitoring**: Sampling live production traffic asynchronously in the background to detect input distribution drift or silent quality regressions early.
- **Guardrails**: Running fast, low-false-positive checks synchronously on the critical request-response path to block, retry, or gracefully fall back before a harmful or malformed output reaches the user.
- **Improvement Mechanisms**: Feeding curated failure and success examples directly back into the system as few-shot prompt demonstrations, fine-tuning datasets, or concrete evidence for workflow redesign.
- **Model Migration**: Benchmarking newly released or lower-cost candidate models against the exact same domain ruler so upgrade and cost-reduction decisions rest on empirical proof rather than guesswork.

Pre-launch evaluation and post-launch monitoring play complementary roles. Pre-launch checks catch known failure modes before customers ever encounter them; post-launch monitoring watches over an unpredictable real world, surfacing the novel failure modes that appear only when real users phrase requests in unexpected ways or business conditions shift.

## 1.2 Where Evaluation Lives Across the LLM Lifecycle

From initial model training to serving end users, evaluation appears at every stage of an LLM's lifecycle—but the owners, optimization targets, and blind spots differ sharply at each stage. Pretraining evaluates statistical fit to language, post-training evaluates broad capability on standardized exams, and only application-level evaluation tests compliance with a company's private workflows and business guardrails (Table 1-1 summarizes these three stages).

Table 1-1  Evaluation Focus and Downstream Limitations Across the LLM Lifecycle

| Lifecycle Stage | Owning Team | Primary Metrics and Methods | Limitation for Domain Applications |
| :--- | :--- | :--- | :--- |
| Pretraining | Foundation model labs | Perplexity on held-out corpora and scaling curves | Measures statistical text fit, not task reliability |
| Post-training | Model providers | Public Q&A, math, coding, and safety benchmarks | Blind to private workflows, tool contracts, and policies |
| Application | Product engineering teams | Domain-specific test suites tied to business rules | Only direct measure of product quality; must be self-built |

**Pretraining** builds a base model from scratch on massive corpora of text and source code with a single self-supervised objective: predicting the next token in a sequence. A token is the smallest unit of text a model reads and generates—roughly a word, subword root, or short character sequence—and also serves as the billing and latency unit for commercial LLM APIs. Pretraining runs often cost tens or hundreds of millions of dollars. Evaluation at this stage is **intrinsic**, centered on **perplexity** (the exponentiated average negative log-likelihood per token) over held-out text. Paired with scaling laws, perplexity tells researchers how smoothly loss drops as compute and data grow. Yet low perplexity only confirms that a model has absorbed statistical regularities of language; it says nothing about whether the model can safely calculate an enterprise SLA refund.

**Post-training** turns a raw pretrained base model into an instruction-following assistant. Traditionally this proceeds in two steps: supervised fine-tuning on curated instruction-response pairs to teach conversational structure, followed by preference alignment on human comparisons to shape helpfulness and safety boundaries. More recently, post-training has expanded to include Direct Preference Optimization (DPO), process reward models that score intermediate reasoning steps, and **reinforcement learning with verifiable rewards (RLVR)**—used in reasoning models such as DeepSeek-R1 and OpenAI's o-series to reinforce extended chain-of-thought problem solving against deterministic verifiers.

Application engineers do not run pretraining or post-training themselves, yet knowing *how* a model was post-trained provides valuable intuition about its downstream failure habits. Standard preference-aligned chat models, rewarded for sounding agreeable and polished, tend to paper over ambiguous requests with plausible-sounding guesses. RLVR reasoning models, by contrast, may spin out long internal reasoning chains on straightforward instructions and over-interpret simple formatting rules. Post-training evaluations—run by model vendors across public math, coding, and general-knowledge leaderboards—produce the headline benchmark numbers advertised on release day.

**The application stage** is where product engineers and architects operate. Here the foundation model is already trained, and the job is to embed it inside a specific business workflow—triaging support emails, diagnosing cloud outages, reviewing contracts, or issuing billing credits. Aside from general-purpose coding assistants that partially overlap with public code benchmarks, almost no enterprise workflow exists on a public leaderboard. Defining what constitutes an acceptable output, identifying non-negotiable edge cases, and monitoring live behavior fall squarely on the application team. A concise rule of thumb captures this division of labor: public leaderboards measure a model's **capability ceiling**, whereas application evaluations guard a business's **reliability floor**.

## 1.3 The Three Gulfs of LLM Application Development

If modern foundation models possess such strong language capabilities, why do they still stumble so often inside real products? Teams building LLM applications repeatedly run into three frustrations: requirements that looked obvious on a whiteboard turn out to hide dozens of undecided edge cases once real outputs appear; natural-language prompts leave subtle ambiguities that cause erratic behavior; and logic that worked cleanly on five hand-picked examples breaks down across messy production inputs.

Drawing inspiration from cognitive scientist Donald Norman's classic *Gulfs of Execution and Evaluation* in *The Design of Everyday Things*, Shreya Shankar and colleagues (2025) organize the fracture points of LLM application engineering around three vertices—**the Developer, the Data, and the LLM Agent**. Between developer and data lies the **Gulf of Comprehension**; between developer and agent lies the **Gulf of Specification**; and between data and agent lies the **Gulf of Generalization** (Figure 1-1 illustrates this triangle). The same three fracture points also explain many classical machine learning failures—such as a recommendation team overlooking seasonal demand shifts (comprehension), optimizing pure click-through rate while ignoring product returns (specification), or underperforming on cold-start catalog items (generalization)—though open-ended natural language interfaces amplify all three dramatically.

![Figure 1-1  The Three Gulfs of LLM application development](assets/fig-01-01-three-gulfs.svg)

Giving these three gaps explicit names creates a shared diagnostic vocabulary. Instead of complaining vaguely that "the model hallucinated again," a team can pinpoint *which* gulf opened up and reach for the matching engineering remedy. Let us walk through all three using an enterprise inbox assistant designed to extract the sender's name, summarize key requests, and route incoming emails.

### The Gulf of Comprehension (Between Developer and Data)

The first gulf sits between the developer and the real data flowing through the system. You cannot write effective instructions or control flow if you do not understand what real production inputs actually look like. Without examining real data, you end up designing for an imaginary, sanitized version of the task.

Suppose you test your inbox assistant on five tidy, two-paragraph emails before writing the prompt. Everything looks effortless. Once connected to a live corporate mailbox, however, the input stream looks completely different: deeply nested forwarding chains spanning three weeks, multilingual legal disclaimers in forty-line signature blocks, garbled line breaks copied out of two-column PDF attachments, and even adversarial instructions tucked into external ticket notes. Blind to those input shapes, the model summarizes last month's quoted thread as today's urgent request or mistakes the general counsel listed in a footer disclaimer for the sender.

The Gulf of Comprehension applies equally to the output side. Nobody can read every production response forever, yet you need a disciplined way to see where the agent succeeds and where systematic failure patterns emerge at scale. Otherwise, a handful of impressive demo runs creates a false sense of maturity, masking a defect that fires once every twenty requests—such as extracting the wrong person whenever multiple recipients are CC'd, dropping the primary action item on long emails, or copying confidentiality footers verbatim into the summary. Bridging comprehension requires inspecting batches of real inputs and complete execution traces rather than trusting isolated impressions.

### The Gulf of Specification (Between Developer and Agent)

The second gulf separates what the developer intends in their head from what the prompt and tool schemas actually instruct the agent to do. Natural language is inherently underspecified, and every unstated assumption leaves room for divergent behavior.

Consider an instruction that looks perfectly clear at first glance:

```text
Extract the sender's name from this email and summarize the key requests.
```

A few follow-up questions immediately expose how much was left unsaid: Should the summary be a single prose paragraph or at most three bullet points? Should the sender field contain only the display name, or include the email address as well? Do polite hints count as key requests, or only explicit asks? What is the maximum word count?

The model cannot read your mind to settle product decisions. Wherever your specification leaves degrees of freedom open, the model guesses at generation time—and its guess will vary across inputs and runs. That is why the same agent sometimes returns crisp bullets, sometimes outputs a long essay, and handles edge cases inconsistently. Bridging the Gulf of Specification means translating implicit acceptance criteria into explicit rules, structured output schemas, and concrete edge-case instructions.

### The Gulf of Generalization (Between Data and Agent)

The third gulf sits between diverse real-world data and the model's ability to execute instructions reliably across every input. Even after you understand your data distribution thoroughly and tighten your specification until zero ambiguity remains, a probabilistic language model will still make mistakes.

Suppose your prompt explicitly states: "Extract the sender's name strictly from the `From:` header field at the top of the email." On ninety-eight percent of traffic, the model obeys. Then an email arrives whose body mentions a famous public figure six times, and pulled by strong pretraining priors, the model outputs the celebrity's name as the sender anyway. Here neither your data understanding nor your written specification is at fault; the model simply failed to generalize the rule consistently under distracting context.

That is the Gulf of Generalization. Whenever an LLM sits in the loop, long-tail inputs and distracting context will trigger occasional generalization failures. Yet experienced architects do not reflexively reach for model fine-tuning every time a generalization error appears. For structured fields like an email sender—which already exist deterministically in the protocol `Header` metadata—**offloading extraction to a few lines of deterministic surrounding application code** eliminates the failure outright, sparing the model from guessing what deterministic code can parse with 100% precision. Save heavy LLM interventions—retrieval tuning, workflow decomposition, or fine-tuning—for genuine semantic reasoning tasks where deterministic code cannot do the job, and measure failure prevalence first so you invest effort proportionally.

### User Agency, Error Stakes, and the Misdiagnosed-Gulf Trap

How much tolerance an application has across the Three Gulfs depends heavily on **user agency**—the user's ability to steer the interaction, verify outputs, and recover from mistakes. Consider a **code generation assistant**: its users are software engineers who know how to write precise technical prompts (narrowing specification), can read code diffs directly (sharing comprehension), and run compilers and unit test suites that immediately catch broken imports or edge-case bugs (catching generalization errors). Contrast that with a **personal wardrobe stylist** or our running enterprise case study, **OpsPilot**—an automated cloud incident triage and SLA billing credit agent. End customers filing an outage claim rarely state every contractual parameter upfront, cannot inspect internal cloud telemetry to verify uptime numbers, and cannot easily undo an irreversible external action once the agent issues a financial credit or restarts a stateful production service. Lower user agency and higher per-error stakes demand correspondingly stricter evaluation.

One of the costliest mistakes in practice is **misdiagnosing a Gulf of Specification gap as a Gulf of Generalization limit**.

During early internal testing of OpsPilot v0.1, engineers noticed an alarming pattern: whenever the authentication gateway `auth-gateway-v2` underwent a 60-minute scheduled maintenance window (accompanied by 12 minutes of unplanned jitter), or whenever a non-eligible `free_tier` account complained aggressively about downtime, the agent invoked `issue_sla_credit` and paid out hundreds of dollars in unauthorized credits more than one-third of the time.

Had the team leaped to the conclusion that "the base model is bad at contractual arithmetic and reasoning," they might easily have spent three weeks curating two thousand Q&A pairs for LoRA fine-tuning or switched to a frontier reasoning model at ten times the inference cost. Instead, opening the four-line v0.1 system prompt revealed the real culprit immediately: the prompt never mentioned that scheduled maintenance minutes are excluded from SLA downtime, nor did it state that `free_tier` accounts carry a maximum cash credit cap of \$0. The only reason the agent erred on one-third of those tickets rather than all of them was that it fell back on generic cloud-industry priors from pretraining—priors that buckled as soon as an angry user demanded compensation. Spelling out both policy boundaries explicitly in the v0.2 prompt and adding deterministic parameter bounds resolved those miscredits in twenty minutes.

> **Architect's Field Notes: The One-Minute Litmus Test for Specification Versus Generalization**
>
> Whenever an agent produces a bad output in production, resist blaming model intelligence until you run a zero-cost thought experiment. Print out the exact system prompt, user message, and raw tool outputs the model saw, hand them to a newly onboarded but domain-competent colleague, and forbid yourself from adding a single word of verbal context. Ask whether they can produce your expected answer without hesitation. If your human colleague pauses to ask, "Wait—does scheduled maintenance count toward SLA breach minutes or not?", you are looking at a pure **Gulf of Specification**; spend ten minutes fixing the prompt. Only when a human following the literal text gets the right answer every time while the model still stumbles under long or distracting context have you genuinely hit the **Gulf of Generalization**.

In daily debugging, run through three diagnostic questions in order: if the team has not read roughly a hundred real inputs and full execution traces, close the Gulf of Comprehension first; if two domain-competent humans reading your current prompt could disagree on edge cases, close the Gulf of Specification next; and once the rules are crystal clear yet the model still slips on complex inputs, build automated evaluators to measure and reduce the Gulf of Generalization (Table 1-2 summarizes this triage playbook).

Table 1-2  Diagnostic Clues and First-Response Actions Across the Three Gulfs

| Gulf | Typical Symptom | Fast Triage Question | First-Response Action |
| :--- | :--- | :--- | :--- |
| Comprehension | Unexpected input shapes and surprising failures post-launch | Have we read ~100 real inputs and full traces firsthand? | Sample complete traces, read qualitatively, catalog errors |
| Specification | Inconsistent format or edge-case behavior across runs | Would a human colleague reading only the prompt hesitate? | Tighten prompt rules, schemas, and explicit tool contracts |
| Generalization | Rules are unambiguous, yet the model fails on complex cases | Can a human solve it from literal rules while the model slips? | Offload deterministic parsing; measure rate, then optimize |

## 1.4 Why Evaluation Is Hard, and the Analyze–Measure–Improve Lifecycle

Seeing the Three Gulfs together clarifies why evaluating agents is fundamentally harder than running traditional test suites. Open-ended tasks rarely admit a single valid reference string; real user traffic spans messy formatting, abbreviations, and multi-turn detours that sanitized test benches miss; multi-step pipelines compound small upstream retrieval or argument errors down the execution chain; and a team's own definition of "acceptable quality" evolves as real traces expose unanticipated corner cases.

For all these reasons, the **Analyze → Measure → Improve** lifecycle treats evaluation not as a one-time pre-release stamp, but as a continuous engineering flywheel: first inspect real traces to discover failure modes, next quantify their prevalence with calibrated evaluators, and finally apply targeted fixes whose fresh traces feed the next cycle (Figure 1-2 depicts this loop).

![Figure 1-2  The Analyze-Measure-Improve evaluation lifecycle](assets/fig-01-02-ami-lifecycle.svg)

- **Analyze**: Ground yourself in real inputs and end-to-end execution traces. The goal here is **discovering and defining concrete failure modes**, not rushing to compute an aggregate score. Reading dozens to a hundred traces, aligning with domain experts on acceptance boundaries, and assembling a data-grounded failure taxonomy (Chapters 3 and 4) closes the Gulf of Comprehension while surfacing obvious specification gaps you can fix on the spot.
- **Measure**: For generalization failures that persist even under clear instructions, build automated evaluators—deterministic code checks where possible, and human-calibrated binary LLM judges where semantic nuance is required—to measure **how frequently each failure mode occurs** across hundreds or thousands of examples, replacing anecdotal guesswork with statistical confidence bounds (Chapters 5 through 8).
- **Improve**: Direct engineering effort strictly where analysis and measurement point. Specification defects call for tighter prompts and tool contracts; generalization bottlenecks call for a disciplined progression from few-shot examples and retrieval tuning to workflow decomposition or fine-tuning, balanced against latency and token cost (Chapters 9 through 12).

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **Customer Support and After-Sales Agents**: When an irate customer demands escalation yet the bot loops through polite apologies instead of transferring to a human, the prompt lacks explicit escalation triggers—a **Gulf of Specification**. When routine billing questions work reliably but questions about a niche co-branded card trigger invented policy terms, long-tail knowledge coverage is failing—a **Gulf of Generalization**.
> - **Coding and Refactoring Agents**: Vague developer prompts referencing undocumented internal libraries expose an input-context **Gulf of Comprehension**; oscillating error-handling conventions or logging formats reflect an unstated **Gulf of Specification**; and an agent that writes clean single-file Python scripts but drops cross-file references during a twelve-file refactor or stumbles in a niche DSL hits a **Gulf of Generalization**.
> - **Legal Contract and Clinical Document Extraction Agents**: Garbled two-column OCR layouts or specialty clinical abbreviations call for inspecting raw parsed inputs to bridge the **Gulf of Comprehension**; meanwhile, structured fields present in file headers, fixed ID patterns, or document metadata (such as filing dates or sender headers) should be extracted by deterministic surrounding code rather than left to probabilistic LLM generation.
>
> *Reference implementation: `examples/opspilot_core.py` (least-privilege tool boundaries and v0.1-to-v0.2 prompt contract evolution).*

## 1.5 Summary

Public benchmarks measure a foundation model's capability ceiling, whereas an application team's own evaluation suite guards the business's reliability floor. Whenever an undesirable output surfaces, separating surrounding application bugs from agent behavior and running a quick Three Gulfs triage prevents teams from spending weeks fine-tuning models to fix ambiguities that twenty minutes of clear specification or deterministic code offloading can eliminate permanently.

Before we can run systematic error analysis, however, we need a clear view of the moving parts inside the system under test. Chapter 2 dissects the five foundational building blocks of modern LLM agents, introduces the OpsPilot case study, and explains why absolute evaluation comes before comparative ranking.

## 1.6 Review Questions

1. ★ Pick an AI-powered product you build or use regularly. Draw the architectural boundary between its LLM agent core and its surrounding application infrastructure, and give one concrete failure example on each side.
2. ★ Why can a newly released model set a state-of-the-art score on general academic or coding leaderboards yet fail to improve—or even degrade—performance inside an enterprise contract-review or billing-refund pipeline?
3. ★★ An internal expense-audit assistant occasionally classifies employee travel meals under "Client Entertainment." State a one-minute diagnostic test to determine whether this defect stems from the Gulf of Specification or the Gulf of Generalization.
4. ★★ When an inbox assistant occasionally extracts a celebrity mentioned in an email body rather than the actual sender, why is parsing protocol `Header` metadata in surrounding application code superior to fine-tuning the LLM? Which fields in your own domain can be similarly offloaded?
5. ★★★ Within the Analyze → Measure → Improve loop, why should teams complete qualitative error analysis and fix obvious specification gaps *before* investing heavily in automated quantitative evaluators?
