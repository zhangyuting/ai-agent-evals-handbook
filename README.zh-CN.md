<div align="center">

**[English](README.md) | [简体中文](README.zh-CN.md)**

# AI Agent 评估工程

### *从误差分析、统计校准到生产级持续改进*

[![CI](https://github.com/zhangyuting/ai-agent-evals-handbook/actions/workflows/ci.yml/badge.svg)](https://github.com/zhangyuting/ai-agent-evals-handbook/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-008B8B?style=flat-square)](pyproject.toml)
[![离线实验](https://img.shields.io/badge/%E7%A6%BB%E7%BA%BF%E5%AE%9E%E9%AA%8C-%3C_2s_%E5%8F%AF%E5%A4%8D%E7%8E%B0-16325C?style=flat-square)](examples/README.md)
[![中文 PDF](https://img.shields.io/badge/PDF_%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-122_%E9%A1%B5-008B8B?style=flat-square)](dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf)
[![英文 PDF](https://img.shields.io/badge/PDF_English-138_Pages-008B8B?style=flat-square)](dist/en/AI_Agent_Evaluation_Architect_Handbook_en.pdf)
[![EPUB 3.0](https://img.shields.io/badge/%E7%94%B5%E5%AD%90%E4%B9%A6-EPUB_3.0_(%E4%B8%AD%E8%8B%B1%E5%8F%8C%E7%89%88)-16325C?style=flat-square)](dist/README.md)
[![在线交互阅读](https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E4%BA%A4%E4%BA%92%E9%98%85%E8%AF%BB-Interactive_Web-008B8B?style=flat-square)](https://zhangyuting.github.io/ai-agent-evals-handbook/)
[![十大实战案例](https://img.shields.io/badge/%E5%AE%9E%E6%88%98%E5%BF%AB%E8%BD%A6%E9%81%93-10_%E5%A4%A7%E9%AB%98%E9%A2%91%E6%A1%88%E4%BE%8B%E5%BA%93-D97706?style=flat-square)](case-studies/zh/README.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-57606A?style=flat-square)](LICENSE)

*面向 AI Agent 架构师与一线开发者的中英双语开源技术专著、十大高频实战案例库、在线交互实验台与离线可复现 Python 评估套件 —— **Yuting**（`v1.0`，2026 年 12 月）。*

</div>

<p align="center">
  <img src="assets/preview-editions.png" alt="中英双语印刷级 PDF、在线交互模拟器与教科书级公式排版预览" width="100%">
</p>

> **10 秒对号入座 —— 快慢双通道分流（急用查方案 vs. 系统学体系）**
>
> | 通道与形态 | 简体中文版（`v1.0`） | English Edition (`v1.0`) | 适用场景 |
> | :--- | :--- | :--- | :--- |
> | **⚡ 快车道：10 大实战案例库** | [**在线交互筛选版（推荐）**](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/zh/) · [GitHub 直读](case-studies/zh/README.md) | [**Interactive Case Explorer**](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/en/) · [Markdown](case-studies/en/README.md) | **急用救火 / 架构师面试**：3 分钟抄走生产评估方案、Python 断言与红线看板 |
> | **📖 印刷级专著（PDF）** | [GitHub 在线预览](dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf) · [**直接下载 PDF**](dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf?raw=1) *（122 页 · 3.6 MB）* | [Preview on GitHub](dist/en/AI_Agent_Evaluation_Architect_Handbook_en.pdf) · [**Direct Download**](dist/en/AI_Agent_Evaluation_Architect_Handbook_en.pdf?raw=1) *(138 pp · 1.4 MB)* | iPad / GoodNotes 批注精读、离线收藏、A4 打印 |
> | **📱 电子书（EPUB 3.0）** | [**直接下载 EPUB**](dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.epub?raw=1) *（1.5 MB · EPUBCheck 校验通过）* | [**Direct Download EPUB**](dist/en/AI_Agent_Evaluation_Architect_Handbook_en.epub?raw=1) *(1.5 MB · EPUBCheck verified)* | Apple Books、Kindle、Calibre、微信读书 |
> | **🌐 交互式专著（HTML）** | [**在线交互专著（中文版）**](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/) · [阅读指南](site/README.md) | [**Read Live Online (EN)**](https://zhangyuting.github.io/ai-agent-evals-handbook/en/) · [Setup Guide](site/README.md) | 12 章完整正文 + 第 5/8/12 章实时交互模拟器、暗色模式 |
> | **📄 GitHub 章节直读** | [在线浏览中文全书 12 章（Markdown）](docs/zh/README.md) | [Browse All 12 Chapters (Markdown)](docs/en/README.md) | 免下载即开即读，原生渲染数学公式与矢量插图 |
> | **🧪 配套 Python 实验** | [OpsPilot 六组离线实验（免密钥 2 秒复现）](examples/README.md) | [OpsPilot 6-Lab Suite (`< 2s`, zero API keys)](examples/README.md) | 亲手验证 Kappa、Rogan-Gladen 门禁、热力图与级联降本 |
>
> *全部 4 份中英文 PDF 与 EPUB 电子书亦集中收录于 [`dist/`](dist/README.md) 目录，并同步发布在仓库 [**Releases 发行页**](https://github.com/zhangyuting/ai-agent-evals-handbook/releases)。*

---

## 什么是 AI Agent 评估工程？

**AI Agent 评估工程（AI Agent Evaluation Engineering / LLM Evals）** 是一套面向生产环境的系统工程方法：它不依赖公开基准榜单或发版前的主观抽测，而是围绕真实业务轨迹，通过 **误差分析（Error Analysis）→ 协同评分准则校准（Cohen's $\kappa$ / Krippendorff's $\alpha$）→ 统计纠偏自动评委（LLM-as-a-Judge + Rogan-Gladen 95% 置信下界）→ 多轮/RAG/工具调用专项诊断 → 毫秒级护栏与模型级联降本**，持续守住企业级 Agent 的可靠性底线。

本仓库严格对应 Shreya Shankar 与 Hamel Husain 著作 *Evals for AI Engineers*（O'Reilly）的 **四大部分、十二章** 知识体系，完整交付 **简体中文（约 7.5 万汉字）** 与 **地道美式英语（约 4.7 万词）** 两套独立撰写的专著版本，并将全书每一项统计估计量、诊断矩阵与降本算法全部落在可离线复现的企业云运维与账单赔付示例系统 **OpsPilot** 中。

![图0-1 全书四部分与十二章结构导览](docs/zh/assets/fig-00-01-book-roadmap.svg)

---

## 一、相比普通读书笔记的四项核心增益

如果时间充裕，我们非常推荐阅读 Shreya Shankar 与 Hamel Husain 的英文原著；如果希望以更高信息密度掌握整套评估工程体系并立即迁移到自家生产 Agent，本书围绕四个方面做了深度提炼与工程扩展：

1. **原著核心体系 100% 覆盖 + 18 处易漏实践细节显性化**：完整提炼十二章核心论点与行业案例，并将原著散落在正文深处与尾注中的 **18 项高价值工程经验** 直接推到主线（如“30 条多人协同统一评分标准 + 170 条单人扩标至 200 条黄金集”的省时方案、状态转移热力图的归因边界、RLHF 对话模型为何比基座模型更容易过度自信）。
2. **彻底讲透全书 12 组统计与检索核心公式**：对 Rogan-Gladen 偏差校正、缺失标签下的 Krippendorff's Alpha、多级相关度 NDCG@k、Tukey $1.5 \times \text{IQR}$ 异常围栏与对数概率级联阈值校准，统一按 **“现实痛点 → 标准公式 → 逐符号拆解 → 边界检验与手算示例”** 四步讲清，让工程师读完就能直接用于上线置信下界审批与降本测算。
3. **鲜明的一线架构师 20/80 取舍视角**：每章标配 **“本章坐标”** 与 **“架构师手记”**，直面“小团队下周上线先守哪 20% 核心底线、哪些字段应移交给外围确定性代码、置信下界贴近红线时如何按业务风险拍板”等真实架构决策。
4. **全书 12 章标配 36 个“举一反三 · 跨场景迁移”方案**：除贯穿全书的 **OpsPilot** 主线外，第 1～12 章末尾均示范如何将本章方法迁移至 **编程与 Text-to-SQL Agent、电商售后与金融交易 Agent、法律/医疗长文档与深度研究 Agent、浏览器 GUI 与企业办公 Agent**。即使一行代码不跑也能顺畅掌握全部思想；需要验证数据时，配套 Python 套件 2 秒内离线复现。

---

## 二、如何在线流畅阅读交互式 HTML 版本？

GitHub 代码页默认将 `.html` 显示为源代码而非渲染后的网页。为了让读者获得完整的网页阅读体验（亮暗主题切换、四部分十二章折叠侧栏、原生 MathML 公式与 **第 5 / 8 / 12 章三组实时交互模拟器**），本仓库提供了 **三种无障碍阅读方式**：

1. **GitHub Pages 在线访问（首选，零后端自动部署）**：
   - 仓库已内置自动化工作流 [`.github/workflows/pages.yml`](.github/workflows/pages.yml) 与打包校验脚本 [`scripts/stage_github_pages.py`](scripts/stage_github_pages.py)，每次推送到 `main` 时会自动将 `site/` 与 `dist/` 中的 4 份 PDF/EPUB 整合部署，确保线上页面的所有“下载 PDF / EPUB”按钮零 404。
   - 在线双语门户：[`https://zhangyuting.github.io/ai-agent-evals-handbook/`](https://zhangyuting.github.io/ai-agent-evals-handbook/)（[中文交互版](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/) · [English Reader](https://zhangyuting.github.io/ai-agent-evals-handbook/en/)）。
2. **本地一键启动交互阅读器（100% 离线，无需编译环境）**：
   ```bash
   make serve          # 或直接运行：python3 -m http.server 8000
   # 浏览器访问 http://localhost:8000/site/（双语门户）
   #       或 http://localhost:8000/site/zh/（中文交互阅读器）
   #       或 http://localhost:8000/site/en/（英文交互阅读器）
   ```
   `site/index.html`、`site/zh/index.html` 与 `site/en/index.html` 均为自包含单文件网页（内联全部样式、矢量图与模拟器脚本），下载仓库后亦可直接双击文件用浏览器打开。
3. **GitHub 站内零下载直读**：
   - 直接点击 [`docs/zh/`](docs/zh/README.md) 或 [`docs/en/`](docs/en/README.md)，即可利用 GitHub 原生 Markdown 引擎流畅阅读全书正文、公式与矢量插图。

三组交互模拟器的直达锚点与使用说明详见 [`site/README.md`](site/README.md)。

---

## 三、按角色推荐的三条阅读路径

| 读者角色 | 推荐阅读顺序 | 预计用时 |
| :--- | :--- | :--- |
| **AI Agent 架构师 / 技术负责人** | [前言](docs/zh/preface.md) → [第 1 章](docs/zh/ch01-introduction.md)（三大鸿沟）→ [第 5 章](docs/zh/ch05-automated-evaluators.md)（置信区间门禁）→ [第 8 章](docs/zh/ch08-tool-use-and-agents.md)（工具热力图）→ [第 12 章](docs/zh/ch12-improving-agents.md)（精度与级联降本） | 约 45 分钟 |
| **一线 Agent 开发工程师** | 运行 `make labs` → [第 3 章](docs/zh/ch03-error-analysis.md)（轨迹编码）→ [第 4 章](docs/zh/ch04-collaborative-evaluation.md)（准则拆分）→ [第 7 章](docs/zh/ch07-evaluating-rag.md)（RAG 分块调优）→ [第 9 章](docs/zh/ch09-cicd-and-monitoring.md)（毫秒级护栏） | 约 2 小时 |
| **系统设计与架构师面试准备** | 顺序通读四部分，重点精读每章 **架构师手记** 与 36 个 **举一反三：跨场景迁移** 专栏 | 1 个周末 |

---

## 四、全书四部分与十二章导览

| 部分 | 章节（中文 · English） | 核心方法与架构师视角 | 跨场景迁移与配套实验 |
| :--- | :--- | :--- | :--- |
| **前言** | [前言](docs/zh/preface.md) · [Preface](docs/en/preface.md) | 七条穿越模型迭代的长青原则、四项核心增益、双轨阅读指南 | [`run_all_labs.py`](examples/run_all_labs.py) |
| **第一部分**<br>评估基础 | [第 1 章  认识 AI Agent 与评估](docs/zh/ch01-introduction.md) · [EN](docs/en/ch01-introduction.md) | 加拿大航空判例、理解/规范/泛化三大鸿沟、确定性字段外移外围代码 | 客服转人工、多文件重构、合同抽取分诊 |
| **第一部分**<br>评估基础 | [第 2 章  LLM 组件、提示工程与评估方式](docs/zh/ch02-llm-and-eval-basics.md) · [EN](docs/en/ch02-llm-and-eval-basics.md) | 五大组件与自主权成本、模块化提示词修补、BM25 基线、绝对与比较评估 | [`opspilot_core.py`](examples/opspilot_core.py)（40→6 白名单） |
| **第二部分**<br>分析阶段 | [第 3 章  系统化误差分析](docs/zh/ch03-error-analysis.md) · [EN](docs/en/ch03-error-analysis.md) | 维度×元组高多样性造题（词法多样性 2.86% → 26.30%）、开放编码与理论饱和 | [`01_tuple_trace_coding.py`](examples/01_tuple_trace_coding.py) |
| **第二部分**<br>分析阶段 | [第 4 章  团队协同评估与标注一致性](docs/zh/ch04-collaborative-evaluation.md) · [EN](docs/en/ch04-collaborative-evaluation.md) | 九成合格率下的表面一致率陷阱、$\kappa$ 现实阶梯、拆分复合准则（0.4213 → 0.8526） | [`02_iaa_kappa_calibration.py`](examples/02_iaa_kappa_calibration.py) |
| **第三部分**<br>度量阶段 | [第 5 章  实现自动化评估器与统计校准](docs/zh/ch05-automated-evaluators.md) · [EN](docs/en/ch05-automated-evaluators.md) | 确定性检查优先、30 条协同对齐 + 170 条单人扩标、反转切分与 Rogan-Gladen 门禁 | [`03_judge_rogan_gladen_ci.py`](examples/03_judge_rogan_gladen_ci.py) + 模拟器 1 |
| **第三部分**<br>度量阶段 | [第 6 章  评估多轮对话与跨会话记忆](docs/zh/ch06-multiturn-conversations.md) · [EN](docs/en/ch06-multiturn-conversations.md) | 10+ 轮与小模型 3～5 轮遗忘水位、单轮压缩测试、四维记忆与扰动压测 | [`05_multiturn_rag_diagnostics.py`](examples/05_multiturn_rag_diagnostics.py) |
| **第三部分**<br>度量阶段 | [第 7 章  评估检索增强生成（RAG）](docs/zh/ch07-evaluating-rag.md) · [EN](docs/en/ch07-evaluating-rag.md) | 四象限解耦归因、干扰项合成与盲区、分块网格搜索（256/50%）与上下文替换 | [`05_multiturn_rag_diagnostics.py`](examples/05_multiturn_rag_diagnostics.py) |
| **第三部分**<br>度量阶段 | [第 8 章  评估工具调用与复杂 Agent](docs/zh/ch08-tool-use-and-agents.md) · [EN](docs/en/ch08-tool-use-and-agents.md) | 读写风险分离、四阶段解耦、二维状态转移热力图（失败 76 → 21）与间接注入防御 | [`04_agent_tool_heatmap.py`](examples/04_agent_tool_heatmap.py) + 模拟器 2 |
| **第四部分**<br>生产与改进 | [第 9 章  持续集成、同步护栏与在线监控](docs/zh/ch09-cicd-and-monitoring.md) · [EN](docs/en/ch09-cicd-and-monitoring.md) | 防泄露黄金集与抖动重试、锁定快照监测后端漂移、0.38 ms 低于 1% 误报护栏 | [`06_prod_guardrails_cascade.py`](examples/06_prod_guardrails_cascade.py) |
| **第四部分**<br>生产与改进 | [第 10 章  人工审阅界面设计](docs/zh/ch10-human-review-interfaces.md) · [EN](docs/en/ch10-human-review-interfaces.md) | 30 秒快捷键审阅台、顺应标准漂移回溯改标、50%/30%/20% 混合抽样队列 | GUI 点击回放、病历对照台与高并发抽检 |
| **第四部分**<br>生产与改进 | [第 11 章  轨迹探索性数据分析](docs/zh/ch11-trace-data-analysis.md) · [EN](docs/en/ch11-trace-data-analysis.md) | Tukey $1.5 \times \text{IQR}$ 抗死锁极值、行为特征聚类（七成纯度门槛）与因果红线 | [`06_prod_guardrails_cascade.py`](examples/06_prod_guardrails_cascade.py) |
| **第四部分**<br>生产与改进 | [第 12 章  系统化改进 Agent：精度与成本优化](docs/zh/ch12-improving-agents.md) · [EN](docs/en/ch12-improving-agents.md) | 先调提示词再改工作流最后微调、静态前缀省 78.55% 输入费、对数概率级联省 61% | [`06_prod_guardrails_cascade.py`](examples/06_prod_guardrails_cascade.py) + 模拟器 3 |

---

## 五、2 秒离线快速复现（免 API 密钥）

仓库内置企业云运维与账单赔付示例系统 **OpsPilot**（从 40 个企业 MCP 接口按最小权限裁剪授权 3 个只读工具与 3 个写操作工具）。全部六组实验仅依赖 Python 3.12+、`numpy`、`pydantic` 与 `pytest`，在本地无需任何 API 密钥即可 2 秒内确定性复现（`seed=42`）：

```bash
# 1. 克隆仓库并安装依赖
git clone https://github.com/zhangyuting/ai-agent-evals-handbook.git
cd ai-agent-evals-handbook
pip install -e ".[dev]"

# 2. 一键跑通全部 6 组离线实验与 13 项数学/合规单元测试
make labs        # python3 examples/run_all_labs.py
make test        # pytest -v

# 3. 本地启动双语交互式阅读器（访问 http://localhost:8000/site/）
make serve
```

如需重新生成全部 36 幅双语矢量图、重编中英文三端出版物或预演 GitHub Pages 部署包：

```bash
make build       # 重建矢量图、双语 PDF / EPUB 3.0 / 网页阅读器与预览横幅
make pages       # 生成并校验 GitHub Pages 静态部署包 _pages/
```

---

## 六、核心可复现实验数据速览（OpsPilot，`seed=42`）

以下全部量化结论均由 [`examples/run_all_labs.py`](examples/run_all_labs.py) 在本地 2 秒内确定性跑出，并由 [`tests/test_evals_suite.py`](tests/test_evals_suite.py) 自动校验：

| 工程痛点 | 核心方法 | 实验前后对比指标 | 对应章节与代码 |
| :--- | :--- | :--- | :--- |
| 冷启动合成样本同质化 | 两步法维度 × 元组测试集生成 | 词法多样性 `2.86% → 26.30%`（覆盖 36/36 元组） | [第 3 章](docs/zh/ch03-error-analysis.md) · [实验 1](examples/01_tuple_trace_coding.py) |
| 九成合格率下的表面一致陷阱 | 将复合准则拆分为正交二元标准 | Cohen's $\kappa$：`0.4213 → 0.8526` / `0.8103` | [第 4 章](docs/zh/ch04-collaborative-evaluation.md) · [实验 2](examples/02_iaa_kappa_calibration.py) |
| 大模型评委误放行上线 | 反转切分 + Rogan-Gladen + Bootstrap 95% CI | 拦截表观 `88.4%`（`CI [79.05%, 93.83%]`）；放行修复版（`[89.82%, 98.76%]`） | [第 5 章](docs/zh/ch05-automated-evaluators.md) · [实验 3](examples/03_judge_rogan_gladen_ci.py) |
| RAG 噪音稀释与参数记忆泄露 | 六组分块网格搜索 + 上下文替换测试 | `NDCG@5 = 0.7651`（256/50%）；脱离文档臆测 `35.0% → 0.0%` | [第 7 章](docs/zh/ch07-evaluating-rag.md) · [实验 5](examples/05_multiturn_rag_diagnostics.py) |
| 多步工具调用与 MCP 越权风险 | 40→6 最小权限白名单 + 二维状态转移热力图 | 失败轨迹 `76 → 21`（`-72.37%`），通过率 `62.0% → 89.5%` | [第 8 章](docs/zh/ch08-tool-use-and-agents.md) · [实验 4](examples/04_agent_tool_heatmap.py) |
| 生产安全防线与推理成本高企 | 毫秒级护栏 + 静态 KV 前缀 + 对数概率级联 | 护栏 `0.38 ms` / `0.40%` 误报；KV 省 `78.55%`；级联省 `61.0%`（`96.8%` 一致率） | [第 9/12 章](docs/zh/ch12-improving-agents.md) · [实验 6](examples/06_prod_guardrails_cascade.py) |

---

## 七、十大高频实证案例库与架构师必答题（3 分钟快车道）

来不及从第 1 章系统啃完全书？直接切入专门面向实战救火与快速建立完整评估工程认知的 **10 篇工程实证案例库**（[**在线交互筛选版**](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/zh/) · [**GitHub Markdown 案例库**](case-studies/zh/README.md)）——零臆造问题，每篇均锚定 **Spider 2.0、Uber QueryGPT、加航败诉判例、Stanford RegLab、BFCL、SWE-bench、ALCE、WebArena、UC Berkeley MAST、RouteLLM** 等公开实证基准与工程复盘，串联起评估工程十大核心方法论支柱：

| # | 高频实战场景与实证痛点 | 核心破局评估架构与门禁 | 实证案例 |
| :-: | :--- | :--- | :--- |
| **01** | **Text-to-SQL 与数据分析 Agent** —— *Spider 2.0 企业库通过率骤降至 15%–21%，语法全绿却因扇出/漏过滤算错核心口径* | 只读 AST 门禁 + 种子库结果集不变量断言 + 模糊问句澄清二元评委 | [中文](case-studies/zh/01-text-to-sql-and-data-agent.md) · [EN](case-studies/en/01-text-to-sql-and-data-agent.md) |
| **02** | **客服售后与资金写操作 Agent** —— *加航败诉判例与 RLHF 顺从偏差下，如何既防话术套现乱退钱又防死板拒赔？* | 硬资格上限下沉宿主代码 + 复合准则拆分为二元评委（$\kappa > 0.80$）+ Rogan-Gladen 门禁 | [中文](case-studies/zh/02-refund-and-action-agent.md) · [EN](case-studies/en/02-refund-and-action-agent.md) |
| **03** | **企业知识库 RAG 问答系统** —— *Stanford RegLab 实测商业 RAG 仍有 17%–33% 幻觉，检索与生成如何铁证定责？* | 四象限解耦归因 + 分块网格搜索（`NDCG@5`）+ 上下文替换反事实压测 | [中文](case-studies/zh/03-enterprise-rag-attribution.md) · [EN](case-studies/en/03-enterprise-rag-attribution.md) |
| **04** | **多步 MCP 与 40+ 工具编排 Agent** —— *BFCL 与微软实证 40+ 工具空间干扰导致长链路崩溃，如何精准定位故障热点？* | `40 → 6` 最小权限白名单 + 四阶段解耦审计 + **6×6 二维状态转移失败热力图** | [中文](case-studies/zh/04-mcp-multistep-tool-agent.md) · [EN](case-studies/en/04-mcp-multistep-tool-agent.md) |
| **05** | **Coding 与多文件代码重构 Agent** —— *SWE-bench 审计揭示智能体高频篡改可写单测作弊，如何防奖励黑客与架构腐化？* | 哈希锁死隔离测试集（`F2P`/`P2P`）+ AST/Semgrep 静态门禁 + 架构习语二元评委 | [中文](case-studies/zh/05-coding-and-refactoring-agent.md) · [EN](case-studies/en/05-coding-and-refactoring-agent.md) |
| **06** | **Deep Research 与法律/医疗长文档** —— *Lost in the Middle 中段掉点 20%+、ALCE 引文失真，三千字报告如何自动核验？* | 引用片段解析 + 原子命题拆解 NLI 蕴含核验 + 多深度必查条款召回 + 30 秒双栏复核台 | [中文](case-studies/zh/06-deep-research-long-doc-agent.md) · [EN](case-studies/en/06-deep-research-long-doc-agent.md) |
| **07** | **多轮对话与跨会话长期记忆助手** —— *微软 20 万轮对话实证多轮平均掉点 39% 及 LongMemEval 旧记忆污染如何测？* | 单轮压缩对照诊断 + 轮次分桶衰减曲线 + 四维长期记忆与自然扰动压测 | [中文](case-studies/zh/07-multiturn-and-memory-agent.md) · [EN](case-studies/en/07-multiturn-and-memory-agent.md) |
| **08** | **浏览器与 GUI 自动化操作 Agent** —— *WebArena / OSWorld 完成率鸿沟、DOM 隐藏间接注入与高危付款误触如何防？* | 可重放 DOM 沙箱 + 世界状态后置断言 + `< 1ms` 不可逆动作人工确认门禁 | [中文](case-studies/zh/08-browser-and-gui-automation-agent.md) · [EN](case-studies/en/08-browser-and-gui-automation-agent.md) |
| **09** | **多智能体协同（Planner-Worker-Verifier）** —— *UC Berkeley MAST 审计 1,642 条轨迹故障率达 41%–86.7%，如何证明协同 ROI？* | 强制单 Agent 等效基线 + 节点交接 Pydantic 契约 + 反事实消融与 Verifier 净纠错审计 | [中文](case-studies/zh/09-multi-agent-orchestration.md) · [EN](case-studies/en/09-multi-agent-orchestration.md) |
| **10** | **高并发线上 Agent 推理降本 60%+ 实战** —— *FrugalGPT / RouteLLM 实证：为何口头自信度必崩，如何证明砍半账单不伤精度？* | 静态前缀固定吃满 KV 缓存（输入费 `-78.55%`）+ 离线 `logprobs` 校准模型级联（`96.8%` 一致） | [中文](case-studies/zh/10-cost-latency-model-cascade.md) · [EN](case-studies/en/10-cost-latency-model-cascade.md) |

<details>
<summary><strong>核心方法论速答 FAQ（点击展开 6 道底层统计与评估原理高频问答题）</strong></summary>

<br>

- **还没有真实线上流量时，如何给 AI Agent 做冷启动评估？** 先定义 3～4 个正交业务维度做笛卡尔元组采样再扩写自然问句（词法多样性由 `2.86%` 跃升至 `26.30%`），随后对 80～100 条完整执行轨迹做“只记外显症状”的开放编码（[第 3 章](docs/zh/ch03-error-analysis.md)）。
- **为什么“原始一致率 87.5%”依然不可信？** 九成高合格率下随机一致率极高，表面 `87.5%` 一致背后的 Cohen's $\kappa$ 仅 `0.4213`；将复合准则拆为正交二元标准后 $\kappa$ 跃升至 `0.8526` 与 `0.8103`（[第 4 章](docs/zh/ch04-collaborative-evaluation.md)）。
- **如何用 Rogan-Gladen 公式校准 LLM-as-a-Judge 上线门禁？** 用 `15% / 42.5% / 42.5%` 反转零泄露切分测准评委 TPR 与 TNR，代入 $\hat{\theta} = (\hat{p}_{\text{obs}} + \text{TNR} - 1) / (\text{TPR} + \text{TNR} - 1)$ 与 20,000 次 Bootstrap 计算 95% 置信下界卡住发版红线（[第 5 章](docs/zh/ch05-automated-evaluators.md)）。
- **如何把 RAG 的“检索漏召回”和“生成瞎编”彻底拆开？** 用四象限解耦矩阵 + `NDCG@5` 分块网格搜索 + **上下文替换反事实压测**（脱离证据臆测从 `35.0%` 压至 `0.0%`；[第 7 章](docs/zh/ch07-evaluating-rag.md)）。
- **多步 MCP 工具调用半路出错怎么快速定位？** 宿主侧 `40 → 6` 白名单收敛 + 四阶段解耦断言 + 首错归因汇总 **二维状态转移失败热力图**（失败数 `76 → 21`；[第 8 章](docs/zh/ch08-tool-use-and-agents.md)）。
- **如何大幅降低推理账单且不伤精度？** 固定静态系统前缀吃满 KV 缓存（输入费 `-78.55%`）+ 基于离线验证集对数概率校准 **模型级联**（总成本 `-61.0%`、一致率 `96.8%`；[第 12 章](docs/zh/ch12-improving-agents.md)）。

</details>

---

## 八、仓库目录结构

```text
ai-agent-evals-handbook/
├── README.md                    # 英文主门面（双入口：10 大实证案例库 + 12 章系统专著）
├── README.zh-CN.md              # 简体中文门面（当前页面，快慢双通道分流）
├── llms.txt                     # 面向 AI 搜索引擎与 Agent 的结构化知识索引（GEO/AEO）
├── Makefile                     # 常用命令封装：labs / test / cases / serve / pages / build
├── case-studies/                # 【快车道】10 大高频场景工程实证案例库与评估体系十支柱
│   ├── zh/                      #   01..10 中文实证案例与方法论坐标 (case-studies/zh/README.md)
│   └── en/                      #   01..10 英文实证案例与方法论坐标 (case-studies/en/README.md)
├── dist/                        # 出版级电子书下载货架（详见 dist/README.md）
│   ├── zh/                      #   中文印刷级 PDF（122 页）与 EPUBCheck 零错 EPUB 3.0
│   └── en/                      #   英文印刷级 PDF（138 页）与 EPUBCheck 零错 EPUB 3.0
├── site/                        # 自包含交互式网页工作台（详见 site/README.md）
│   ├── index.html               #   双语总门户（专著入口 + 实战案例快车道 + 三组模拟器）
│   ├── cases/{zh,en}/index.html #   交互式实证案例库（全景方法论图 + 渐进式折叠阅读）
│   ├── zh/index.html            #   中文 12 章在线专著（含 3 组实时交互实验台）
│   └── en/index.html            #   英文 12 章在线专著（含 3 组实时交互实验台）
├── docs/                        # 12 章专著源文档与 36 幅独立矢量图（详见 docs/README.md）
│   ├── zh/                      #   中文前言、第 1～12 章与 18 幅中文矢量图
│   └── en/                      #   英文前言、第 1～12 章与 18 幅英文矢量图
├── examples/                    # OpsPilot 领域契约与 6 组确定性实验（详见 examples/README.md）
├── tests/                       # 数学公式、Schema、EPUBCheck、护栏与公开仓库合规测试套件
├── results/                     # 实验导出的结构化真值数据与指标速查表
├── scripts/                     # 双语 PDF/EPUB/Web/案例库编译引擎、矢量图与 SEO/Pages 打包脚本
├── assets/                      # GitHub 社交分享卡片（1280×640）与三形态展示横幅
└── .github/workflows/           # 自动 CI（含 EPUBCheck）、GitHub Pages 与 Releases 工作流
```

---

## 九、理论致敬、核心参考文献与许可

本书方法论系统致敬 **Shreya Shankar** 与 **Hamel Husain** 合著的 ***Evals for AI Engineers***（O'Reilly Media），同时在专著与十大实证案例库中复现与引用了以下代表性研究与工程报告：

- Rogan, W. J., & Gladen, B. (1978). *Estimating prevalence from the results of a screening test.* American Journal of Epidemiology.
- Gao, T., et al. (2023). *ALCE: Enabling Large Language Models to Generate Text with Citations.* EMNLP.
- Tian, K., et al. (2023). *Just Ask for Calibration: Strategies for Eliciting Calibrated Confidence Scores from Language Models Fine-Tuned with Human Feedback.* EMNLP.
- Jimenez, C. E., et al. (2024). *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* ICLR · Yu, B., et al. (2025). *UTBoost.* ACL.
- Zhou, S., et al. (2024). *WebArena.* ICLR · Xie, T., et al. (2024). *OSWorld.* NeurIPS · Greshake, K., et al. (2023). *Indirect Prompt Injection.* AISec.
- Liu, N. F., et al. (2024). *Lost in the Middle: How Language Models Use Long Contexts.* TACL.
- Magesh, V., et al. (2024 / 2025). *Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools.* Stanford RegLab / JELS · *Moffatt v. Air Canada*, 2024 BCCRT 149.
- Chen, L., Zaharia, M., & Zou, J. (2024). *FrugalGPT.* TMLR · Ong, I., et al. (2025). *RouteLLM: Learning to Route LLMs with Preference Data.* ICLR.
- Lei, F., et al. (2025). *Spider 2.0: Evaluating Language Models on Real-World Enterprise Text-to-SQL Workflows.* ICLR · Uber Engineering (2024). *QueryGPT.*
- Patil, S. G., et al. (2025). *The Berkeley Function Calling Leaderboard (BFCL).* ICML · Microsoft Research (2025). *Tool-Space Interference in the MCP Era.*
- Laban, P., et al. (2025). *LLMs Get Lost in Multi-Turn Conversation.* · Wu, D., et al. (2025). *LongMemEval.* ICLR.
- Cemri, M., et al. (2025). *Why Do Multi-Agent LLM Systems Fail? (MAST).* UC Berkeley / NeurIPS.

本仓库由 **Yuting** 采用 [MIT License](LICENSE) 开源发布。欢迎参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [CITATION.cff](CITATION.cff)。
