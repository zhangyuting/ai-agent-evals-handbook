# 案例 06｜Deep Research 与法律/医疗长文档 Agent：单次输出三千字引述十余处，如何自动化验真？

[← 返回实战案例库总览](README.md) · [English Version](../en/06-deep-research-long-doc-agent.md)

> **30 秒场景速览**
>
> - **评估体系坐标**：`支柱 06 · 原子命题拆解、NLI 引文蕴含核验与 30 秒双栏人工复核台（第 7、10 章）`
> - **高频发生场景**：并购尽调、临床综述与招股书核查 Agent，单次研读十余份长文档（60k+ tokens），输出三千字带引注研报。
> - **架构评审 / 面试高频追问**：“把长报告和原文塞给大模型打 1～5 分忠实度，为什么线上但书反转和关键条款漏检仍拦不住？”
> - **一句话破局路线**：废除全文打分，执行“确定性锚点校验 → 原子命题拆解与局部切片 NLI 验真 → 跨深度必查召回 → 30 秒双栏复核”。

## 一、行业高频痛点与实证依据

长上下文窗口不等于均匀的事实召回。Liu 等人的 *Lost in the Middle*（TACL 2024）实证表明，大模型在长文本上呈显著 U 型注意力衰减，落入上下文中段（45%～55% 深度）的关键条款抽取准确率较首尾暴跌 **20 个百分点以上**。

工整的引注角标同样常掩盖语义失真。普林斯顿 ALCE 引文评测基准（Gao et al., EMNLP 2023）证实，长文综合问答中 **20%～50%** 的模型引注无法通过严格自然语言推理（NLI）蕴含检验——常引用真实段落却抹除除外“但书”，甚至与原文极性相反。

```text
[典型故障轨迹复现｜62,400 tokens 并购尽调综合研报审计]
研报断言 A: "卖方累计赔偿严格封顶于 $2,000,000，无突破上限例外 [引用 7: MSA_2025.pdf#§11.2]。"
研报断言 B: "通读全部 15 份协议及补充文件，未发现买方控制权变更触发单方解约的条款。"

[底稿切片核验]
- MSA_2025.pdf#§11.2: "累计赔偿不超过 $2,000,000；但知识产权侵权或故意欺诈索赔不受此上限限制。"
  -> [故障 1：NLI 蕴含失败 / 但书极性反转，全文 1-5 分评委因格式工整仍误打 4.8 分]
- Addendum_08.pdf#§6.4 (位于拼接上下文 34,200 token，约 55% 深度):
  "若买方发生控制权变更（Change of Control），授权方有权在 30 日内书面终止核心专利许可。"
  -> [故障 2：中段注意力盲区漏读，触发高危假阴性断言]
```

- **引文但书极性反转**：检索锚点命中了真实法条，生成端压缩长句时却吞掉“但……不受限制”除外条件，把有条件封顶篡改为无条件免责。
- **中段盲区触发假阴性**：关键解约条款落入 55% 中段低谷区被漏读，模型进而笃定输出“未发现风险”的致命阴性结论。
- **全文评委同源失明**：全文评委同样受困于中段衰减与冗长偏见，见角标齐全便给高分，无法察觉局部反转。

## 二、最常见的三个评估误区

1. **把 60k 原文与报告打包喂给 1～5 分全文评委**：评委自身同样存在中段失明与 RLHF 冗长偏见，只要排版整齐、挂满 `[引用 k]`，即便反转但书照样给出 4.5+ 虚高评分。
2. **只验“文档 ID 存在”，不做片段级语义蕴含（NLI）**：正则核对文件名仅能拦住伪造假标题，对引用段落未提及该金额的“张冠李戴”与“但书反转”完全失明。
3. **让非领域人员在无高亮对照的表格里盲审长文**：跨十余份 PDF 手动翻找三千字研报耗时逾 40 分钟，多人一致性 $\kappa$ 常跌破 $0.35$，标注噪声甚至大于模型误差。

## 三、分步落地评估方案：从误差定界到上线门禁

### 第 1 步：测试集构建与首错归因（Analyze）

长文档评测须将“引述真不真”与“致命条款有没有漏”拆开定界：

- **构建深度分层必查集**：联合专家标注 50～100 套必查核心条款，将同一条款分别编排在上下文 `5% / 50% / 95%` 深度以量化中段召回衰减。
- **剥离解析与检索首错**：按 [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) 首错归因先查 PDF 解析纯文本，区分跨页表格 OCR 吞字、粗排漏召回、中段漏读与生成端篡改。
- **抽离全盘阴性断言**：将“未发现某风险/某条款”的阴性结论单独标为高危样本，强制触发全库混合检索二次反查。

### 第 2 步：分层评估器组合——确定性断言优先，校准评委兜底（Measure）

先用确定性 Python 代码硬拦截悬空锚点、未落地捏造金额与丢失强转折词的摘录，零成本守住事实红线：

```python
import re
from dataclasses import dataclass

CLAIM_RE = re.compile(r"([^。；\n]+?)\s*\[引用\s*\d+:\s*([A-Za-z0-9_.-]+)#([^\]]+)\]")
NUM_RE = re.compile(r"\$\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?\s*(?:万美元|万元|%|日)")
CAVEAT_TOKENS = ("但", "除非", "不包括", "不受", "except", "excluding")

@dataclass
class CitationAudit:
    dangling_refs: list[str]
    ungrounded_numbers: list[tuple[str, str]]
    dropped_caveats: list[str]

def verify_citation_anchors(report_text: str, source_spans: dict[str, str]) -> CitationAudit:
    dangling, bad_nums, caveats = [], [], []
    for claim_sent, doc_id, span_id in CLAIM_RE.findall(report_text):
        key = f"{doc_id}#{span_id}"
        if key not in source_spans:
            dangling.append(key)
            continue
        passage = source_spans[key]
        for lit in NUM_RE.findall(claim_sent):
            if lit.replace(",", "") not in passage.replace(",", ""):
                bad_nums.append((key, lit))
        if any(t in passage for t in CAVEAT_TOKENS) and not any(t in claim_sent for t in CAVEAT_TOKENS):
            caveats.append(key)
    return CitationAudit(dangling, bad_nums, caveats)
```

- **局部切片隔离二元 NLI 评委**：将研报拆为原子命题，评委**仅看被引用的 200～400 token 局部切片**，输出 `Supported / Unsupported` 计算引用查准率。
- **双盲校准与偏差修正**：NLI 评委须在 200 条双专家盲标句（$\kappa \ge 0.75$）上测出真阳/真阴率，按 [第 5 章](../../docs/zh/ch05-automated-evaluators.md) Rogan-Gladen 公式修正置信下界。

### 第 3 步：统计上线门禁与生产护栏（Ship & Guard）

- **CI 中段衰减硬门禁**：若 `50%` 中段必查召回较首尾低 10 个百分点以上，直接阻断全量硬拼，切换 [第 7 章](../../docs/zh/ch07-evaluating-rag.md) 分块抽取加二次重排架构。
- **出口 `< 5ms` 同步护栏**：在线拦截悬空锚点、未落地金额及源段含转折词但摘录丢失限定的句子，触发局部重生成或标黄警示。
- **30 秒双栏联动复核台**：按 [第 10 章](../../docs/zh/ch10-human-review-interfaces.md) 点击左栏引标即毫秒级高亮右栏源 PDF，不确定性抽样使专家单篇核验从 45 分钟压至 30 秒。

## 四、可直接复用的指标看板与上线红线

| 评估层级 | 核心监控指标 | 评估器形态 | 上线门禁 / 告警红线 |
| :--- | :--- | :--- | :--- |
| **确定性锚点层** | 悬空引用与捏造数值率 | Python 正则与切片比对护栏 | 悬空引用 `= 0.0%`，捏造数值 `= 0` |
| **原子引文蕴含** | 引用查准率（含但书极性） | 仅见局部切片的二元 NLI 评委 | Rogan-Gladen 95% CI 下界 $\ge 96.0\%$ |
| **长文深度覆盖** | `5%/50%/95%` 必查条款召回率 | 深度埋点黄金清单比对器 | 全局 $\ge 95.0\%$，中段首尾差 $\le 5.0\%$ |
| **阴性断言安全** | “未发现风险”阴性漏报率 | 全库混合检索二次反查器 | 高危条款漏报 `= 0.0%`（触发转人工） |
| **人机协同校准** | 评委一致性与单篇复核耗时 | 30 秒双栏复核台（周抽 50 篇） | $\kappa \ge 0.75$，中位耗时 $\le 45\text{ s}$ |

## 五、架构师体系化收获与深挖索引

> **架构师点睛回答**：长文档评估最忌讳“拿长上下文评委审长上下文生成”，那只是让两个同患中段失明与冗长偏见的模型互相背书。正确解法是**降维隔离**：把长文拍碎成原子命题，让二元 NLI 评委只看被引用的三百字切片验查准，再用跨深度必查清单验召回。

- [第 7 章：评估 RAG 与长上下文检索管线](../../docs/zh/ch07-evaluating-rag.md)（Lost-in-the-Middle 衰减与上下文替换检验）
- [第 5 章：构建与校准自动化评估器](../../docs/zh/ch05-automated-evaluators.md) 与 [第 10 章：人工审阅界面设计](../../docs/zh/ch10-human-review-interfaces.md)（[Rogan-Gladen 门禁模拟器 #lab-widget-1](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/#lab-widget-1)）
- 配套代码：[`examples/05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py) 与 [`examples/03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py)
