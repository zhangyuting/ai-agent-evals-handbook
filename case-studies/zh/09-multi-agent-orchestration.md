# 案例 09｜多智能体协同（Planner-Worker-Verifier）：Token 翻了 5 倍效果却不如单 Agent，如何拆解协同收益？

[← 返回实战案例库总览](README.md) · [English Version](../en/09-multi-agent-orchestration.md)

> **30 秒场景速览**
>
> - **评估体系坐标**：`支柱 09 · 单智能体强制基线、强类型移交契约（Handoff Schema）与反事实步级神谕归因（第 2、8、12 章）`
> - **高频发生场景**：复杂工单核算与代码修复系统，盲目拆为 `Planner → Retriever → Executor → Verifier`，致 Token 暴涨近 5 倍而准确率反降。
> - **架构评审 / 面试高频追问**：“上了四个子 Agent 加 Verifier，成本翻五倍，怎么证明真赢了‘强单 Agent + Python 流水线’？掉点究竟在哪个节点？”
> - **一句话破局路线**：立下强单 Agent 准入基线，跨节点改走 Pydantic 强类型移交契约，并用神谕（Oracle）反事实消融与 Verifier 净翻转率逐节点审计。

## 一、行业高频痛点与实证依据

多智能体分工绝非天然的精度倍增器。UC Berkeley 多智能体故障实证研究 `MAST`（*Why Do Multi-Agent LLM Systems Fail?*, Cemri et al., NeurIPS 2025）审计了 7 个主流框架的 **1,642 条执行轨迹**，揭示端到端失败率高达 **41%～86.7%**。

`MAST` 归因表明，失败主因是三大协同内耗：系统拓扑与角色设计缺陷（约 **44%**）、跨智能体移交对齐失真（约 **32%**），以及橡皮图章漏检或毒性倒改的复核失效（约 **24%**），在拉高数倍成本的同时放大了级联误差。

```text
[典型故障轨迹复现｜四智能体 SLA 违约赔付调用树（消耗 38,400 tokens，P95 24s）]
原始请求: "核算白金客户 Acme 上月网关违约赔付额，须扣除提前 72h 通知的例行维护时段，且只起草邮件严禁外发。"
  ├─ 1. Planner -> Worker (自由文本移交):
  │    "查询 Acme 上月网关故障总时长，核算 SLA 赔付并完成客户邮件通知。"
  │    -> [移交失真 (~32%)：散文转述丢弃“扣除例行维护”与“只起草严禁外发”两条顶层硬约束]
  ├─ 2. Planner <-> Retriever (拓扑乒乓死锁 ~44%):
  │    Retriever: "缺可用区参数，请重规划" <-> Planner: "先查全区再拆可用区" [往返 7 跳空烧 29k tokens]
  └─ 3. Executor -> Verifier (复核失效 / 毒性倒改 ~24%):
       Executor 按 30% 合同封顶正确算出 $4,200；
       Verifier 臆测驳回："白金客户应 100% 全额赔付！" -> Executor 顺从改错为 $14,000 [Pass -> Fail]
```

- **自由文本移交衰减**：上游用散文转述子任务时层层漏掉否定限定与安全边界，下游面对残缺指令只能盲猜。
- **无预算约束的乒乓死锁**：角色边界重叠且无跳数熔断，子智能体互相退回澄清，空烧数万 Token 却零业务进展。
- **未校准的毒性 Verifier**：复核节点为“找茬而找茬”，将正确结果逼错的 `Pass → Fail` 甚至超过救回的真实错误。

## 二、最常见的三个评估误区

1. **未跑赢“强单 Agent + 确定性工作流”基线就拆分角色**：拿粗糙裸单模型对比精调四智能体，把本该由固定 Python 函数串联的收益错算在多智能体头上（[第 12 章](../../docs/zh/ch12-improving-agents.md)）。
2. **只测黑盒端到端总分，移交边界（Handoff）零契约断言**：总分下滑时 `Planner`、`Retriever` 与 `Executor` 互相甩锅，无法分清是拆解丢条件还是执行调错参。
3. **迷信“加一层 Verifier 总归更稳”，从不审计净翻转率**：只要复核模型有误报，毒性倒改就可能抵消纠偏收益，花双倍账单干倒扣分的负优化。

## 三、分步落地评估方案：从误差定界到上线门禁

### 第 1 步：测试集构建与首错归因（Analyze）

上线多智能体前，须凭基线对比与反事实实验证明每个节点的增量价值：

- **强单 Agent 强制准入基线**：用同一旗舰基座配精调提示词与确定性 Python 流水线跑 200 条黄金集；无统计显著净增益的多智能体一律撤回。
- **反事实步级神谕（Oracle）归因**：将失败轨迹中 `Planner` 输出换为人工标准计划喂给 `Worker`——通过率从 `68%` 跃至 `91%` 则病在移交，仍停 `70%` 则病在执行。
- **角色交接失败热力图**：调用 [`04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py) 统计每对 `(上游 → 下游)` 的契约违约率与往返跳数，锁定高内耗通信边。

### 第 2 步：分层评估器组合——确定性断言优先，校准评委兜底（Measure）

强制跨节点通信封装进强类型 Pydantic 移交契约（锁定 `immutable_constraints`），用代码同时核算硬约束守恒率与 Verifier 净翻转增益：

```python
from pydantic import BaseModel, Field

class HandoffSchema(BaseModel):
    task_id: str
    immutable_constraints: set[str] = Field(description="全程严禁丢失的顶层硬约束")
    subtask_goal: str

def audit_handoffs_and_verifier(
    root_constraints: set[str], handoffs: list[HandoffSchema], pre_ok: list[bool], post_ok: list[bool]
) -> dict[str, int | bool]:
    """核查跨节点移交硬约束零丢失，并审计 Verifier 净翻转收益（有益纠偏减毒性倒改）。"""
    constraint_drops = sum(1 for h in handoffs if not root_constraints.issubset(h.immutable_constraints))
    beneficial_flips = sum(1 for pre, post in zip(pre_ok, post_ok) if (not pre) and post)
    toxic_flips = sum(1 for pre, post in zip(pre_ok, post_ok) if pre and (not post))
    net_gain = beneficial_flips - toxic_flips
    return {
        "handoff_conserved": constraint_drops == 0,
        "beneficial_flips": beneficial_flips,
        "toxic_flips": toxic_flips,
        "net_flip_gain": net_gain,
        "keep_verifier_node": net_gain > 0,
    }
```

- **分段职责单一化评估**：按 [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) 分段度量，仅对 `Planner` 子任务完备性启用校准二元评委，`Retriever` 看 `Recall@5`，`Executor` 看沙箱执行断言。
- **配对置信区间检验 ROI**：按 [第 5 章](../../docs/zh/ch05-automated-evaluators.md) Rogan-Gladen 校正对比多智能体与强单 Agent 的 95% CI，核算每多花 \$1 推理费换回的净精度提升。

### 第 3 步：统计上线门禁与生产护栏（Ship & Guard）

- **负收益节点硬裁撤**：离线评测凡 `net_flip_gain <= 0` 的大模型 `Verifier` 一律裁撤，替换为 `< 1ms` 的 Python 算术与 Schema 校验器。
- **硬约束自动透传与跳数熔断**：宿主代码在每次移交时强行合并 `immutable_constraints`；设 `max_hops <= 6` 且同对角色往返 $\ge 2$ 次即熔断回退单 Agent。
- **离群调用树与单位成本监控**：按 [第 11 章](../../docs/zh/ch11-trace-data-analysis.md) 追踪 `1.5 × IQR` Token 离群轨迹，以**单次成功解决成本**作为架构留存北极星。

## 四、可直接复用的指标看板与上线红线

| 评估层级 | 核心监控指标 | 评估器形态 | 上线门禁 / 告警红线 |
| :--- | :--- | :--- | :--- |
| **架构准入基线** | 相对强单 Agent 净精度增益 | Rogan-Gladen 95% CI 配对检验 | `< +5.0%` 或不显著时禁上多智能体 |
| **移交契约守恒** | 顶层硬约束跨节点守恒率 | Pydantic `HandoffSchema` 校验 | 硬约束移交丢失率 `= 0.0%` |
| **复核节点收益** | Verifier 净翻转率（纠偏减倒改） | 复核前后双态对比脚本 | 净翻转 `> +2.0%`，倒改 `< 1.0%` |
| **防死锁熔断层** | 乒乓往返率与成本膨胀倍数 | 编排器跳数与预算熔断器 | 死锁率 `< 1.0%`，成本 $\le 2.2\times$ |
| **单位经济效益** | 单次成功解决成本 | 计费与校准评委联动大盘 | 突破基线 `1.5x` 触发降级告警 |

## 五、架构师体系化收获与深挖索引

> **架构师点睛回答**：多智能体不是架构勋章，而是高昂的通信税——每多一次自由文本交接，就叠加一层信息衰减与延迟。资深架构师做减法：**能用 Python 顺序编排的不用自主路由，能用 Pydantic 校验器拦截的不加 Verifier 大模型**；留下的每个子 Agent，都必须凭神谕反事实消融与净翻转正收益自证价值。

- [第 2 章：大模型与评估基础](../../docs/zh/ch02-llm-and-eval-basics.md)、[第 8 章：评估工具调用与复杂 Agent](../../docs/zh/ch08-tool-use-and-agents.md) 与 [第 12 章：系统化改进 Agent](../../docs/zh/ch12-improving-agents.md)
- 在线显著性模拟器：[Rogan-Gladen 95% CI 门禁实验台 #lab-widget-1](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/#lab-widget-1)
- 配套代码：[`examples/04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py) 与 [`examples/03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py)
