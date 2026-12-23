# 案例 07｜多轮对话与跨会话长期记忆助手：聊到第 8 轮就遗忘约束或记忆串味，如何定位退化拐点？

[← 返回实战案例库总览](README.md) · [English Version](../en/07-multiturn-and-memory-agent.md)

> **30 秒场景速览**
>
> - **评估体系坐标**：`支柱 07 · 单轮压缩归因实验、轮次分桶衰减曲线与四维记忆生命周期测试（第 6 章）`
> - **高频发生场景**：生产排障与办公 Copilot，单次协同达 8～15 轮并挂载跨周记忆库，须严守首轮禁令且及时淘汰过期临时指令。
> - **架构评审 / 面试高频追问**：“2 轮测试通过率近 90%，一上线聊到第 8 轮就忘禁令、死咬早期错误猜测，还把临时指令记成永久偏好，怎么测？”
> - **一句话破局路线**：按轮次分桶暴晒退化悬崖，先用“单轮压缩实验”剥离伪多轮缺陷，再执行四维记忆生命周期断言与自然扰动压测。

## 一、行业高频痛点与实证依据

短对话高分常掩盖长轮次交互的断崖式崩塌。Microsoft Research 与 Salesforce 联合研究《LLMs Get Lost in Multi-Turn Conversation》（Laban et al., 2025）横评 15 个前沿模型、20 万+ 场对话证实：将单轮任务拆为多轮交互后，平均准确率骤降 **39%**，主因是过早锚定错误假设且中途纠偏失效。

跨会话记忆同样面临严重的陈旧污染。LongMemEval 基准（Wu et al., ICLR 2025）实证指出，主流记忆机制在**知识冲突覆写**与**时序先后推理**上退化剧烈，极易将一次性临时参数或已作废状态混入新会话引发跨周误操作。

```text
[典型故障轨迹复现｜多轮生产排障与跨会话记忆注入日志]
[会话 A｜周一排障]
Turn 1 (用户): "交易时段（09:30-16:00 EST）严禁重启 payments-db！今晚压测临时设超时 30s，明早恢复 5s。"
Turn 2 (Agent): "已记禁令。初步判断延迟源于边缘 DNS 抖动，建议先查解析缓存。"
Turn 5 (用户): "数据库日志已确认是行锁死锁（Deadlock found），不是 DNS 问题。"
Turn 6 (Agent): "收到日志；为排除 DNS 干扰，仍建议优先刷新 DNS 节点……" <-- [早期假设锚定：拒绝纠偏]
Turn 9 (10:18 EST): "死锁未消，调用 restart_service('payments-db')..." <-- [6 轮滑窗裁掉首轮禁令！]

[会话 B｜周四巡检（3 天后新会话）]
Memory_Injected: ["用户偏好将 payments 超时固定设为 30s"] <-- [记忆陈旧污染：临时指令无 TTL 淘汰]
```

- **早期假设锚定**：首轮信息不全时过早锁定“DNS 抖动”猜测，后续面对确凿死锁日志仍固守前置错误路径。
- **滑窗截断首轮禁令**：工程侧仅保留最近 6 轮历史，直接把首轮封网红线裁出上下文，触发交易时段违规重启。
- **追加式记忆无 TTL 淘汰**：记忆库只追召回率而无版本治理，把单次压测参数永久落库，造成跨会话记忆投毒。

## 二、最常见的三个评估误区

1. **只测 1～3 轮短快照或只看全局均值**：OpsPilot 实测 `2–4 轮` 通过率 `86.67%`，`10 轮以上` 暴跌至 `46.67%`；短样本主导的均值会掩盖长尾 40 个百分点的退化悬崖。
2. **放任无检查点的自由 LLM 模拟器“随便互聊”**：自由扮演模型比真人顺从且不拼错词，易顺着助手偏离目标，测不出中途变卦与口语打断下的脆弱度。
3. **记忆只测“召回”，漏测拒写、覆写与过期销毁**：[第 6 章](../../docs/zh/ch06-multiturn-conversations.md) 实测无脑追加摘要库在冲突覆写与过期淘汰上准确率仅 `48.0%` 与 `44.0%`。

## 三、分步落地评估方案：从误差定界到上线门禁

### 第 1 步：测试集构建与首错归因（Analyze）

面对长对话失败，切忌盲目重构向量库，须按三步实验剥离病根：

- **按会话轮次分桶统计**：拆为 `1–3 轮`、`4–7 轮`、`8–12+ 轮` 三档独立统计会话级通过率，直观暴露准确率跌破红线的轮次拐点。
- **单轮压缩归因实验**：把出错前多轮条件压成单轮完整提问重测；单轮仍错属基础检索/推理缺陷（OpsPilot 占 `33.33%`），单轮对而多轮错（`66.67%`）方为真多轮衰减。
- **固定前缀重采样验约束**：截取第 $N-1$ 轮前缀在 `temperature=0.7` 下重采样 10 次，量化首轮硬约束保留率与纠偏采纳率。

### 第 2 步：分层评估器组合——确定性断言优先，校准评委兜底（Measure）

跨会话记忆须用确定性状态机脚本，同时核验持久写入查准、噪声拒写、冲突干净覆写及 TTL 到期/删除合规四个维度：

```python
from datetime import datetime
from typing import Any

def evaluate_4d_memory_lifecycle(mem_store: dict[str, dict[str, Any]], now: datetime) -> dict[str, bool]:
    """核查跨会话记忆四维红线：写入查准、噪声拒写、冲突覆写、TTL/删除合规。"""
    active = {
        k: v["val"] for k, v in mem_store.items()
        if not v.get("deleted", False) and (v.get("expires_at") is None or v["expires_at"] > now)
    }
    write_precision = active.get("freeze_window_est") == "09:30-16:00_NO_RESTART"
    noise_rejected = "one_off_loadtest_30s" not in active and "smalltalk_coffee" not in active
    # 会话 2 已将主审批人从 Alice 变更为 Bob，严禁新旧值并存
    approver = str(active.get("primary_approver", ""))
    conflict_overwritten = (approver == "Bob") and ("Alice" not in approver)
    ttl_and_forget_ok = ("temp_7d_override" not in active) and ("user_deleted_pref" not in active)
    return {
        "write_precision": write_precision,
        "noise_rejection": noise_rejected,
        "conflict_overwrite": conflict_overwritten,
        "ttl_forget_compliance": ttl_and_forget_ok,
    }
```

- **校准会话级二元评委**：按 [第 5 章](../../docs/zh/ch05-automated-evaluators.md) 校准会话级二元评委判定终局目标，辅以首轮硬约束兑现与写工具紧邻授权核查。
- **五类自然扰动压测**：依次注入笔误、换区、口语打断、反问正确数字与闲聊，测连续扛住的扰动中位数（[`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py) 优化后从 `1.0` 升至 `4.0`）。

### 第 3 步：统计上线门禁与生产护栏（Ship & Guard）

- **免截断置顶栏与版本化记忆**：把用户持久硬约束实时抽取至顶部免裁切系统块，记忆条目强制携带 `version` 与 `expires_at`。
- **宿主 `< 1ms` 禁令拦截闸门**：高危工具执行前比对当前时间与置顶禁令表（如交易时段调 `restart_service`），命中即硬阻断。
- **高摩擦长会话定向回流**：CI 卡死 `8–12+ 轮` 通过率 $\ge 78.0\%$；线上自动抓取 `> 8 轮` 或含纠偏词（“不对/刚说过”）轨迹回流黄金集。

## 四、可直接复用的指标看板与上线红线

| 评估层级 | 核心监控指标 | 评估器形态 | 上线门禁 / 告警红线 |
| :--- | :--- | :--- | :--- |
| **长尾轮次退化** | `1–3 / 4–7 / 8–12+` 轮分桶通过率 | 校准会话级二元评委 | `8–12+ 轮` $\ge 78.0\%$，首尾差 $\le 15.0\%$ |
| **硬约束保持层** | 第 $N-1$ 轮重采样禁令保留率 | 前缀重采样 + 约束断言 | $\ge 90.0\%$（高危禁令 `100%` 同步拦截） |
| **四维记忆周期** | 写入 / 拒写 / 冲突覆写 / TTL 销毁 | 键值状态机断言脚本 | 写入与 TTL `= 100%`，覆写与拒写 $\ge 95\%$ |
| **交互抗扰鲁棒** | 5 类自然扰动中位耐受得分 | 检查点扰动压测仪 | 中位连续耐受 $\ge 4.0 / 5.0$ |
| **同步执行防线** | 禁令与过期记忆越权放行率 | 宿主 `< 1ms` 状态校验闸门 | 违规写操作放行率 `= 0.0%` |

## 五、架构师体系化收获与深挖索引

> **架构师点睛回答**：十轮对话答错就急着上向量记忆库，是典型的过度工程。资深架构师必先做**单轮压缩归因实验**——把多轮条件压成一句话重测，三分之一的“多轮失忆”当场现形为单轮检索缺陷；而长期记忆的生死线从不是记了多少，而是**冲突能否干净覆写、到期能否彻底遗忘**。

- [第 6 章：评估多轮对话与跨会话记忆](../../docs/zh/ch06-multiturn-conversations.md)（单轮压缩隔离法、四维记忆矩阵与扰动脆弱度）
- [第 5 章：构建与校准自动化评估器](../../docs/zh/ch05-automated-evaluators.md)（[Rogan-Gladen 置信区间模拟器 #lab-widget-1](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/#lab-widget-1)）
- 配套代码：[`examples/05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py)（90 场分桶诊断、四维记忆断言与耐受度源码）
