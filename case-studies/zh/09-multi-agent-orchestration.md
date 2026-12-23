# 案例 09｜多智能体协同（Planner-Worker-Verifier）：Token 翻了 5 倍效果却不如单 Agent，如何拆解评估协同收益？

[← 返回实战案例库总览](README.md) · [English Version](../en/09-multi-agent-orchestration.md)

> **30 秒场景速览**
>
> - **场景分类**：`多轮与多智能体 · Multi-Agent 编排 · 交接契约与反事实消融`
> - **业务高压约束**：企业复杂工单与赔付核算自动化系统，团队将原单 Agent 拆成 `Planner → Retriever → Executor → Verifier` 四智能体编排后，单请求 Token 暴涨 `4.8x`、端到端延迟恶化 `3.5x`（P95 达 24 秒），线上整体准确率却停滞在 `68.0%`，反而比精调单 Agent 低 2 个百分点。
> - **架构评审 / 面试高频追问**：“你们上了四个子 Agent 外加专门的 Verifier 复核节点，推理成本翻了近五倍，怎么证明它真的比‘一个强单 Agent + 确定性 Python 流水线’更好？准确率掉点究竟掉在哪个节点？”
> - **一句话破局路线**：设立“强单 Agent 等价基线门禁”，在每次跨智能体交接处强制挂载 Pydantic 约束守恒断言，并用“Oracle 黄金交接反事实消融”与“Verifier 净翻转率审计”逐节点验明正身。

## 一、真实翻车现场：为什么“看起来能跑”却在线上出大事？

某企业服务团队迷信“多智能体分工涌现”，将原本职责清晰的 SLA 故障赔付助手拆成四角色协同架构。上线后账单激增近五倍，故障率却不降反升。拉取一条典型的失败调用树，多智能体编排最致命的三大协同内耗在同一条请求里暴露无遗：

```text
[用户原始请求] "核实白金客户 Acme 上月网关违约赔付额，注意扣除提前 72h 通知的例行维护时段，且只起草邮件严禁直接外发。"
  ├─ 1. Planner -> Retriever/Executor (自然语言传话):
  │    "查询 Acme 上月网关故障时长，计算 SLA 赔付并完成客户邮件通知。"
  │    <-- [传话筒约束丢失：漏掉“扣除例行维护”与“只起草严禁外发”两条硬红线！]
  ├─ 2. Planner <-> Retriever (乒乓死锁):
  │    Retriever: "缺少可用区参数，请重新规划" <-> Planner: "请先查全区汇总再拆可用区" (往返 7 跳，空烧 31,000 tokens)
  └─ 3. Executor -> Verifier (迎合性毒性倒改):
       Executor 正确按 30% 合同封顶算出赔付 $4,200；
       Verifier 臆测质疑："白金客户理应获得 100% 全额补偿，请重算！" -> Executor 顺从改错为 $14,000 [Pass -> Fail！]
```

为什么四个大模型凑在一起反而考不过一个？病根恰恰出在未经约束的通信拓扑上：**传话筒效应（Telephone-Game Constraint Loss）**让上游用自由散文转述子任务时层层漏掉限定词；**Verifier 迎合幻觉**让未经特异度校准的复核模型为了“显得在认真找茬”而强行推翻正确结论；再加上缺乏硬跳数熔断的**双向乒乓死锁**，白白烧掉数万 Token 却只放大了级联噪声。

## 二、外行最常踩的三个评估死穴

1. **没有跑赢“强单 Agent + 确定性工作流”基线就仓促上多智能体**：不少团队拿一个提示词粗糙的裸单模型去跟精调过的四智能体比，把“分步提取与工具校验”带来的确定性收益错当成多智能体功劳。按 [第 2 章](../../docs/zh/ch02-llm-and-eval-basics.md) 与 [第 12 章](../../docs/zh/ch12-improving-agents.md) 准则，能用固定 Python 函数编排串联的步骤，绝不引入自由对话的多智能体路由。
2. **只看端到端总分，交接边界（Handoff Boundary）零契约断言**：把四个智能体当成一个黑盒只测末尾输出，一旦准确率波动，负责 `Planner`、`Retriever` 与 `Executor` 的工程师互相甩锅，没人说得清究竟是计划拆错了，还是下游没按计划执行。
3. **迷信“多加一个 Verifier 节点总归更稳”，从不核算净翻转率**：只要 `Verifier` 自身存在误报，它把正确草稿逼着改错的**毒性倒改（Pass → Fail）**次数完全可能超过它救回来的**有益纠偏（Fail → Pass）**，花着双倍推理费却干着倒扣分的负向优化。

## 三、分步落地评估方案：从冷启动到上线门禁

### 第 1 步：高覆盖测试集构建与首错归因（Analyze）

第一步先立下**单 Agent 等价基线门禁（Single-Agent Equivalence Gate）**：用同一旗舰基座配齐清晰提示词与确定性 Python 顺序流水线跑完 200 条黄金集。多智能体方案唯有在 [第 5 章](../../docs/zh/ch05-automated-evaluators.md) Rogan-Gladen 校正后的 95% 置信区间下显著优于单 Agent 基线，且每多消耗 1 美元或 1 秒延迟换回的精度增益符合业务 ROI，才准许立项保留。定位内部掉点时，执行**黄金交接反事实消融（Oracle Handoff Counterfactual Ablation）**：在失败用例上把 `Planner` 的输出直接替换为人工编写的标准拆解计划喂给下游 `Worker`——若端到端通过率瞬间从 `68.0%` 跃升至 `91.5%`，说明病根八成在 `Planner` 拆解与传话丢条件；若喂入黄金计划后依然只有 `70.0%`，则瓶颈在 `Worker` 工具执行层，死磕 `Planner` 提示词纯属南辕北辙。

### 第 2 步：分层评估器组合——确定性代码死守红线，二元评委校准主观质量（Measure）

废除智能体之间的自由文本传话，强制所有跨节点通信走强类型 Pydantic 信封（显式携带不可篡改的 `immutable_constraints` 硬约束列表），并用确定性代码同时审计**交接约束守恒率**与 **Verifier 净翻转增益**：

```python
from pydantic import BaseModel, Field

class HandoffEnvelope(BaseModel):
    task_id: str
    immutable_constraints: set[str] = Field(description="全程严禁丢弃的用户硬约束集合")
    subtask_spec: str

def audit_handoff_and_verifier(
    root_constraints: set[str], handoffs: list[HandoffEnvelope], pre_verdicts: list[bool], post_verdicts: list[bool]
) -> dict[str, float | int | bool]:
    """校验跨节点交接硬约束零丢失，并核算 Verifier 净翻转增益（有益纠偏减毒性倒改）。"""
    dropped = sum(1 for h in handoffs if not root_constraints.issubset(h.immutable_constraints))
    beneficial_fixes = sum(1 for pre, post in zip(pre_verdicts, post_verdicts) if (not pre) and post)
    toxic_corruptions = sum(1 for pre, post in zip(pre_verdicts, post_verdicts) if pre and (not post))
    net_flip = beneficial_fixes - toxic_corruptions
    return {
        "handoff_conservation_ok": dropped == 0,
        "beneficial_fixes": beneficial_fixes,
        "toxic_corruptions": toxic_corruptions,
        "net_flip_gain": net_flip,
        "keep_verifier": net_flip > 0,
    }
```

在阶段级语义质量上，参照 [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) Uber QueryGPT 的分段度量体系，为每个子智能体配备职责单一的阶段指标：`Planner` 由校准二元评委核查子任务完备性，`Retriever` 用 `Recall@5 / NDCG@5` 度量证据覆盖，`Executor` 用参数 Schema 与沙箱执行成功率把关，并借助 [`04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py) 绘制跨智能体二维交接失败热力图，一眼锁定失控比例最高的角色交接边。

### 第 3 步：上线门禁、毫秒级同步护栏与线上异步抽检（Ship & Guard）

在发版门禁上执行严格的“减法纪律”：凡离线评测中 `net_flip_gain <= 0` 的 `Verifier` 大模型节点一律裁撤，替换为 `< 1ms` 的确定性代码算术与规则校验器。线上编排器强制挂载硬性熔断护栏：第一，宿主代码在每次 `Planner → Worker` 交接时自动把顶层 `immutable_constraints` 合并注入，从架构上根绝传话筒丢条件；第二，设置硬跳数与预算上限（如单请求 `max_hops <= 6`、`max_tokens <= 18,000`，同一对角色连续往返 $\ge 2$ 次立即熔断降级至单 Agent 兜底路径）。线上监控按 [第 11 章](../../docs/zh/ch11-trace-data-analysis.md) 持续追踪 `1.5 × IQR` 耗时与 Token 离群轨迹，并以**单次成功解决成本（Cost per Resolved Task）**作为架构演进的唯一北极星。

## 四、可直接复制的指标看板与上线红线

| 评估层级 | 核心监控指标 | 评估器形态 | 上线门禁 / 告警红线 |
| :--- | :--- | :--- | :--- |
| **架构准入基线层** | 相对强单 Agent 基线的净精度增益 | Rogan-Gladen 95% CI 配对显著性检验 | 净精度增益 `< +5.0%` 或统计不显著时禁止上多智能体 |
| **跨节点交接契约层** | 交接硬约束守恒率（Constraint Conservation） | Pydantic 信封不变量确定性校验 | 核心安全与业务硬约束交接丢失率 `= 0.0%` |
| **复核节点收益层** | Verifier 净翻转增益（`Fail→Pass` 减 `Pass→Fail`） | 复核前后黄金集双态对比审计脚本 | 净翻转率必须严格 `> +2.0%`，且毒性倒改率 `< 1.0%` |
| **编排防死锁熔断层** | 角色间乒乓往返率与单请求 Token 膨胀倍数 | 编排器跳数计数器与预算熔断器 | 往返死锁熔断率 `< 1.0%`，总成本膨胀 $\le 2.2\times$ 单 Agent |
| **单位经济效益层** | 单次成功解决成本（总推理账单 / 成功会话数） | 线上全链路成本与校准评委联动大盘 | 单位成功解决成本突破基线 `1.5x` 时触发架构降级告警 |

## 五、架构师点睛追问与深挖索引

> **架构师面试 / 评审点睛回答**：多智能体不是架构勋章，而是高昂的通信税——每多一次自由文本交接，就会叠加一次传话筒信息衰减和一轮延迟。资深架构师做减法：**能用 Python `for` 循环编排的绝不用自主路由，能用 Pydantic 校验器卡住的绝不加 Verifier 大模型**；留下的每一个子 Agent，都必须拿出反事实消融实验和净翻转正收益来买自己的生存门票。

**延伸深挖（本仓库配套章节与实验）**：
- [第 2 章：大模型与评估基础](../../docs/zh/ch02-llm-and-eval-basics.md)、[第 8 章：评估工具调用与复杂 Agent](../../docs/zh/ch08-tool-use-and-agents.md) 与 [第 12 章：系统化改进 Agent](../../docs/zh/ch12-improving-agents.md)
- 在线统计门禁显著性模拟器：[Rogan-Gladen 95% CI 门禁实验台 #lab-widget-1](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/#lab-widget-1)
- 配套可运行实验代码：[`examples/04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py) 与 [`examples/03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py)
