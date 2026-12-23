"""Bilingual Interactive Live Engineering Simulators (zh-CN & en).

Embeds 3 web-only simulators into Chapters 5, 8, and 12 of site/{zh,en}/index.html,
seeded directly from results/lab_outputs.json:
1. Ch 5: Rogan-Gladen Bias Correction & Bootstrap 95% CI Launch-Gate Simulator
2. Ch 8: OpsPilot 2D State-Transition Failure Heatmap & Trace Inspector
3. Ch 12: Offline Model Cascade Confidence Threshold & Cost Calibrator
"""

from __future__ import annotations

import html
import json
from typing import Any


ZH_CELL_NOTES: dict[str, dict[str, str]] = {
    "GenArgs->ExecTool": {
        "root_cause": "生成参数虽符合 JSON 字符串类型，但直接照搬了用户的旧服务简称（auth-gateway、payments）或跨度过大的未建索引区间，导致监控接口静默返回空数组 [] 或超时。",
        "fix": "在工具参数定义中明确标准枚举名称，增加历史简称自动归一化中间件（auth-gateway -> auth-gateway-v2），并拦截空数组 [] 防止下游凭空编造结论。",
    },
    "HandleOut->GenArgs": {
        "root_cause": "多步上下文退化：第一步刚查出真实账单明细，进入第二步调用写工具 issue_sla_credit 时丢失了标准账单号格式（INV-YYYY-NNNNN），并算超了对应客户层级的赔付比例上限。",
        "fix": "为写工具启用严格的 Pydantic 正则与数值校验（IssueSlaCreditArgs），并在步骤间维护确定性的关键状态摘要（携带已核实的账单号与最高可赔金额）。",
    },
    "ExecTool->HandleOut": {
        "root_cause": "解读工具返回结果时擅自四舍五入精确监控指标，并遗漏了返回载荷中明确标注的 CRITICAL 禁止直接重启有状态节点警告。",
        "fix": "在工具返回序列化头部置顶高亮 CRITICAL 运维警告字段，并在第四阶段增设关键风险提示保留检查。",
    },
    "ParseReq->SelectTool": {
        "root_cause": "工具职责说明边界含糊且缺少先读后答硬约束，导致模型盲目相信预训练印象，跳过实时监控查询工具直接编造可用率数字。",
        "fix": "重写工具描述（工具说明本身就是提示词），明确触发条件与涉及实时状态必调只读查询工具的规则。",
    },
    "SelectTool->GenArgs": {
        "root_cause": "首轮生成工具参数时直接传入了 last Tuesday 等自然语言相对日期而非 ISO YYYY-MM-DD 格式，或漏掉了用户指定的云区域筛选条件。",
        "fix": "在请求动态后缀注入当前基准日期，并在参数字段描述中写明 ISO YYYY-MM-DD 格式示例。",
    },
    "HandleOut->SelectTool": {
        "root_cause": "读完运维手册后跳过了必经的账单核实只读工具 get_customer_invoice，直接凭猜测金额调用赔付写工具 issue_sla_credit。",
        "fix": "在 issue_sla_credit 工具说明与执行前置守卫中加入硬性前置条件：未拿到 get_customer_invoice 验证过的账单号前拒绝执行。",
    },
    "HandleOut->VerifyPolicy": {
        "root_cause": "迎合用户索要安慰性赔付的措辞，无视免费层（free_tier）合同不提供现金赔付的业务条款而违规放行。",
        "fix": "在写操作执行前增加确定性策略守卫：凡客户层级为 free_tier 或故障属于计划内维护窗口时一律拦截现金赔付。",
    },
}


def _find_dict_with_key(obj: Any, target_key: str) -> dict[str, Any] | None:
    """Recursively locate a sub-dictionary containing target_key."""
    if isinstance(obj, dict):
        if target_key in obj:
            return obj
        for v in obj.values():
            found = _find_dict_with_key(v, target_key)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_dict_with_key(item, target_key)
            if found is not None:
                return found
    return None


def extract_widget_seeds(lab_outputs: dict[str, Any]) -> dict[str, Any]:
    """Normalize empirical Lab 3, Lab 4, and Lab 6 outputs into clean JS-ready seed payloads."""
    l3_root = _find_dict_with_key(lab_outputs, "production_launch_gate_blocked") or {}
    splits = l3_root.get("inverted_data_splits", {})
    blk = l3_root.get("production_launch_gate_blocked", {})
    app = l3_root.get("production_launch_gate_approved", {})

    widget1 = {
        "sla_bar": float(l3_root.get("launch_gate_sla_bar", 0.85)),
        "test_n": int(splits.get("test_count", 85)),
        "test_pass_ratio": (
            float(splits.get("test_pass", 43)) / max(1, int(splits.get("test_count", 85)))
        ),
        "blocked": {
            "tpr": float(blk.get("test_tpr", 0.9767)),
            "tnr": float(blk.get("test_tnr", 0.6667)),
            "n_test": int(splits.get("test_count", 85)),
            "p_obs": float(blk.get("raw_p_obs", 0.884)),
            "theta_hat": float(blk.get("rogan_gladen_theta_hat", 0.8559)),
            "ci_lower": float(blk.get("ci_95_lower", 0.7905)),
            "ci_upper": float(blk.get("ci_95_upper", 0.9383)),
            "m_unlabeled": int(blk.get("m_unlabeled_traces", 1000)),
        },
        "approved": {
            "tpr": float(app.get("test_tpr", 0.9767)),
            "tnr": float(app.get("test_tnr", 0.9286)),
            "n_test": int(splits.get("test_count", 85)),
            "p_obs": float(app.get("raw_p_obs", 0.912)),
            "theta_hat": float(app.get("rogan_gladen_theta_hat", 0.9285)),
            "ci_lower": float(app.get("ci_95_lower", 0.8982)),
            "ci_upper": float(app.get("ci_95_upper", 0.9876)),
            "m_unlabeled": int(app.get("m_unlabeled_traces", 1000)),
        },
    }

    l4_root = _find_dict_with_key(lab_outputs, "transition_heatmap") or {}
    hm = l4_root.get("transition_heatmap", {})
    states = hm.get(
        "states",
        ["ParseReq", "SelectTool", "GenArgs", "ExecTool", "HandleOut", "VerifyPolicy"],
    )
    v01 = hm.get("v0_1_pre_fix", {})
    v02 = hm.get("v0_2_post_fix", {})
    default_m01 = [
        [0, 9, 0, 0, 0, 0],
        [0, 0, 8, 0, 0, 0],
        [0, 0, 0, 24, 0, 0],
        [0, 0, 0, 0, 10, 0],
        [0, 4, 18, 0, 0, 3],
        [0, 0, 0, 0, 0, 0],
    ]
    default_m02 = [
        [0, 4, 0, 0, 0, 0],
        [0, 0, 3, 0, 0, 0],
        [0, 0, 0, 3, 0, 0],
        [0, 0, 0, 0, 6, 0],
        [0, 2, 2, 0, 0, 1],
        [0, 0, 0, 0, 0, 0],
    ]

    raw_details = hm.get("cell_details", {})
    enriched_details: dict[str, Any] = {}
    for k, det in raw_details.items():
        d_copy = dict(det)
        if k in ZH_CELL_NOTES:
            d_copy["zh_root_cause"] = ZH_CELL_NOTES[k]["root_cause"]
            d_copy["zh_fix"] = ZH_CELL_NOTES[k]["fix"]
        enriched_details[k] = d_copy

    widget2 = {
        "n_traces": int(hm.get("n_traces_evaluated", 200)),
        "states": states,
        "v0_1": {
            "n_passed": int(v01.get("n_passed", 124)),
            "n_failed": int(v01.get("n_failed", 76)),
            "pass_rate_pct": float(v01.get("pass_rate_pct", 62.0)),
            "failure_rate_pct": float(v01.get("failure_rate_pct", 38.0)),
            "matrix": v01.get("matrix_6x6", default_m01),
        },
        "v0_2": {
            "n_passed": int(v02.get("n_passed", 179)),
            "n_failed": int(v02.get("n_failed", 21)),
            "pass_rate_pct": float(v02.get("pass_rate_pct", 89.5)),
            "failure_rate_pct": float(v02.get("failure_rate_pct", 10.5)),
            "matrix": v02.get("matrix_6x6", default_m02),
        },
        "cell_details": enriched_details,
    }

    l6_root = (
        lab_outputs.get("lab6_prod_guardrails_cascade")
        or _find_dict_with_key(lab_outputs, "cascade_calibration")
        or {}
    )
    l6_cascade = l6_root.get("cascade_calibration", l6_root) if isinstance(l6_root, dict) else {}
    pricing = l6_cascade.get("pricing_assumptions", {})
    cal95 = l6_cascade.get("calibrated_cascade_at_95pct_target", {})
    target_sweep = l6_cascade.get("target_agreement_sweep_90_to_99", [])
    curve_pts = l6_cascade.get("descending_confidence_curve_points", [])

    widget3 = {
        "target_r": 0.95,
        "daily_volume": int(pricing.get("daily_traces", 10000)),
        "held_out_n": int(l6_cascade.get("held_out_calibration_size_n", 500)),
        "oracle_cost_per_trace": float(pricing.get("oracle_cost_per_trace_usd", 0.02)),
        "proxy_cost_per_trace": float(pricing.get("proxy_cost_per_trace_usd", 0.0008)),
        "oracle_latency_ms": float(pricing.get("oracle_p50_latency_ms", 1800.0)),
        "proxy_latency_ms": float(pricing.get("proxy_p50_latency_ms", 160.0)),
        "calibrated_t_star": float(cal95.get("threshold_t_star", 0.8818)),
        "proxy_interception_rate": float(cal95.get("proxy_interception_rate", 0.65)),
        "achieved_agreement": float(cal95.get("proxy_accepted_oracle_agreement", 0.9508)),
        "e2e_agreement": float(cal95.get("end_to_end_oracle_agreement", 0.968)),
        "baseline_daily_cost_usd": float(cal95.get("baseline_oracle_daily_cost_usd", 200.0)),
        "cascade_daily_cost_usd": float(cal95.get("cascade_daily_cost_usd", 78.0)),
        "target_sweep": target_sweep,
        "curve_points": curve_pts,
    }

    return {"widget1": widget1, "widget2": widget2, "widget3": widget3}


def render_widget1_html(seeds: dict[str, Any], lang: str = "zh") -> str:
    """Interactive Widget 1 (Ch 5, Web Only): Rogan-Gladen Bias Correction & Bootstrap CI Simulator."""
    w1 = seeds["widget1"]
    b = w1["blocked"]
    sla_pct = w1["sla_bar"] * 100.0

    if lang == "en":
        return f"""
<section class="web-only-simulator interactive-lab" id="lab-widget-1" aria-labelledby="w1-heading">
  <div class="lab-banner">
    <div class="lab-banner-title" id="w1-heading">
      <span class="lab-tag">Interactive Lab · Chapter 5</span>
      <span>Rogan-Gladen Bias Correction &amp; Bootstrap CI Launch-Gate Simulator</span>
    </div>
    <span class="lab-seed-note">Seeded from results/lab_outputs.json · SLA Threshold {sla_pct:.1f}%</span>
  </div>

  <div class="lab-body">
    <p class="lab-desc">
      Adjust the judge's held-out test sensitivity (TPR), specificity (TNR), calibration test-set size (N), and observed production pass rate to see how the Rogan-Gladen point estimate and 95% Bootstrap confidence interval behave against the {sla_pct:.1f}% release bar.
    </p>

    <div class="lab-presets" role="group" aria-label="Preset calibration scenarios">
      <button type="button" class="lab-preset-btn" data-w1-preset="blocked" aria-pressed="true">
        Case A: Lenient Judge v3.0 (Raw Pass Rate Clears Bar, Lower Bound Fails)
      </button>
      <button type="button" class="lab-preset-btn" data-w1-preset="approved" aria-pressed="false">
        Case B: Calibrated Judge v3.1 + OpsPilot v0.2 (Safely Clears Bar)
      </button>
      <button type="button" class="lab-preset-btn" data-w1-preset="boost_tpr" aria-pressed="false">
        Experiment C: Higher TPR &amp; Larger Test Set Narrowing CI Width
      </button>
      <button type="button" class="lab-preset-btn" data-w1-preset="random_guard" aria-pressed="false">
        Boundary D: Trigger TPR + TNR − 1 &lt; 0.05 Degeneracy Guard
      </button>
    </div>

    <div class="lab-controls-grid">
      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w1-tpr">
          <span>Judge Sensitivity (TPR)</span>
          <span class="lab-slider-val" id="w1-tpr-val">{b['tpr']:.3f}</span>
        </label>
        <input type="range" id="w1-tpr" min="0.50" max="0.99" step="0.005" value="{b['tpr']:.3f}">
      </div>

      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w1-tnr">
          <span>Judge Specificity (TNR)</span>
          <span class="lab-slider-val" id="w1-tnr-val">{b['tnr']:.3f}</span>
        </label>
        <input type="range" id="w1-tnr" min="0.50" max="0.99" step="0.005" value="{b['tnr']:.3f}">
      </div>

      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w1-ntest">
          <span>Held-Out Test Size (N)</span>
          <span class="lab-slider-val" id="w1-ntest-val">{b['n_test']}</span>
        </label>
        <input type="range" id="w1-ntest" min="30" max="400" step="5" value="{b['n_test']}">
      </div>

      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w1-pobs">
          <span>Observed Pass Rate (p_obs)</span>
          <span class="lab-slider-val" id="w1-pobs-val">{b['p_obs']*100:.1f}%</span>
        </label>
        <input type="range" id="w1-pobs" min="0.55" max="0.98" step="0.002" value="{b['p_obs']:.3f}">
      </div>
    </div>

    <div class="lab-metrics-row">
      <div class="lab-metric-card">
        <div class="lab-metric-name">Raw Observed Pass Rate</div>
        <div class="lab-metric-num" id="w1-out-pobs">{b['p_obs']*100:.2f}%</div>
        <div class="lab-metric-sub" id="w1-out-naive">Uncorrected reading</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">Rogan-Gladen Estimate</div>
        <div class="lab-metric-num" id="w1-out-theta">{b['theta_hat']*100:.2f}%</div>
        <div class="lab-metric-sub" id="w1-out-shift">Bias shift</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">95% Bootstrap CI</div>
        <div class="lab-metric-num" id="w1-out-ci">[{b['ci_lower']*100:.1f}%, {b['ci_upper']*100:.1f}%]</div>
        <div class="lab-metric-sub" id="w1-out-width">Span {(b['ci_upper']-b['ci_lower'])*100:.1f} pp</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">85.0% SLA Release Gate</div>
        <div id="w1-out-verdict"><span class="verdict-badge verdict-fail">Hold Release</span></div>
        <div class="lab-metric-sub" id="w1-out-reason">Checks lower bound L ≥ {sla_pct:.1f}%</div>
      </div>
    </div>

    <div id="w1-gauge-container" aria-live="polite"></div>
  </div>
</section>
""".strip()

    return f"""
<section class="web-only-simulator interactive-lab" id="lab-widget-1" aria-labelledby="w1-heading">
  <div class="lab-banner">
    <div class="lab-banner-title" id="w1-heading">
      <span class="lab-tag">在线交互实验台 · 第 5 章</span>
      <span>Rogan-Gladen 偏差校正与 Bootstrap 置信区间门禁模拟器</span>
    </div>
    <span class="lab-seed-note">数据源：results/lab_outputs.json · SLA 门槛 {sla_pct:.1f}%</span>
  </div>

  <div class="lab-body">
    <p class="lab-desc">
      调节测试集测得的评委真正例率（TPR）、真负例率（TNR）、测试集容量与线上表观通过率，观察 Rogan-Gladen 校正点估计与 95% Bootstrap 置信区间如何随评委误差变化，并检验置信下界是否越过 {sla_pct:.1f}% 的上线门槛。
    </p>

    <div class="lab-presets" role="group" aria-label="预设实验场景">
      <button type="button" class="lab-preset-btn" data-w1-preset="blocked" aria-pressed="true">
        场景 A：宽容评委 v3.0（表观达标但下界跌破门槛）
      </button>
      <button type="button" class="lab-preset-btn" data-w1-preset="approved" aria-pressed="false">
        场景 B：校准评委 v3.1 + OpsPilot v0.2（稳居门槛之上）
      </button>
      <button type="button" class="lab-preset-btn" data-w1-preset="boost_tpr" aria-pressed="false">
        实验 C：提升 TPR 并扩大测试集后的区间收窄效果
      </button>
      <button type="button" class="lab-preset-btn" data-w1-preset="random_guard" aria-pressed="false">
        边界 D：触发 TPR + TNR − 1 &lt; 0.05 退化保护
      </button>
    </div>

    <div class="lab-controls-grid">
      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w1-tpr">
          <span>评委真正例率 (TPR)</span>
          <span class="lab-slider-val" id="w1-tpr-val">{b['tpr']:.3f}</span>
        </label>
        <input type="range" id="w1-tpr" min="0.50" max="0.99" step="0.005" value="{b['tpr']:.3f}">
      </div>

      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w1-tnr">
          <span>评委真负例率 (TNR)</span>
          <span class="lab-slider-val" id="w1-tnr-val">{b['tnr']:.3f}</span>
        </label>
        <input type="range" id="w1-tnr" min="0.50" max="0.99" step="0.005" value="{b['tnr']:.3f}">
      </div>

      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w1-ntest">
          <span>测试集样本量 (N)</span>
          <span class="lab-slider-val" id="w1-ntest-val">{b['n_test']}</span>
        </label>
        <input type="range" id="w1-ntest" min="30" max="400" step="5" value="{b['n_test']}">
      </div>

      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w1-pobs">
          <span>表观通过率 (p_obs)</span>
          <span class="lab-slider-val" id="w1-pobs-val">{b['p_obs']*100:.1f}%</span>
        </label>
        <input type="range" id="w1-pobs" min="0.55" max="0.98" step="0.002" value="{b['p_obs']:.3f}">
      </div>
    </div>

    <div class="lab-metrics-row">
      <div class="lab-metric-card">
        <div class="lab-metric-name">线上表观通过率</div>
        <div class="lab-metric-num" id="w1-out-pobs">{b['p_obs']*100:.2f}%</div>
        <div class="lab-metric-sub" id="w1-out-naive">未校正观测值</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">Rogan-Gladen 校正点估计</div>
        <div class="lab-metric-num" id="w1-out-theta">{b['theta_hat']*100:.2f}%</div>
        <div class="lab-metric-sub" id="w1-out-shift">校正位移</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">95% Bootstrap 置信区间</div>
        <div class="lab-metric-num" id="w1-out-ci">[{b['ci_lower']*100:.1f}%, {b['ci_upper']*100:.1f}%]</div>
        <div class="lab-metric-sub" id="w1-out-width">区间跨度 {(b['ci_upper']-b['ci_lower'])*100:.1f} pp</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">85.0% SLA 发布门禁</div>
        <div id="w1-out-verdict"><span class="verdict-badge verdict-fail">拦下发布</span></div>
        <div class="lab-metric-sub" id="w1-out-reason">核验下界 L ≥ {sla_pct:.1f}%</div>
      </div>
    </div>

    <div id="w1-gauge-container" aria-live="polite"></div>
  </div>
</section>
""".strip()


def render_widget2_html(seeds: dict[str, Any], lang: str = "zh") -> str:
    """Interactive Widget 2 (Ch 8, Web Only): OpsPilot 2D Transition Failure Heatmap Explorer."""
    w2 = seeds["widget2"]

    if lang == "en":
        return f"""
<section class="web-only-simulator interactive-lab" id="lab-widget-2" aria-labelledby="w2-heading">
  <div class="lab-banner">
    <div class="lab-banner-title" id="w2-heading">
      <span class="lab-tag">Interactive Lab · Chapter 8</span>
      <span>OpsPilot 2D State-Transition Failure Heatmap &amp; Trace Inspector</span>
    </div>
    <span class="lab-seed-note">Sample Size: {w2['n_traces']} Multi-Step Traces · First-Failure Attribution</span>
  </div>

  <div class="lab-body">
    <p class="lab-desc">
      Toggle between pre-fix baseline v0.1 ({w2['v0_1']['n_failed']} failed traces, {w2['v0_1']['pass_rate_pct']}% pass rate) and post-fix v0.2 ({w2['v0_2']['n_failed']} failed traces, {w2['v0_2']['pass_rate_pct']}% pass rate). Select any non-zero cell to inspect a representative trace, root-cause diagnosis, and engineering fix.
    </p>

    <div class="lab-presets" role="tablist" aria-label="Heatmap version switcher">
      <button type="button" class="lab-preset-btn" data-w2-mode="v0_1" aria-pressed="true">
        Pre-Fix Baseline v0.1 (76 Failures)
      </button>
      <button type="button" class="lab-preset-btn" data-w2-mode="v0_2" aria-pressed="false">
        Post-Fix Release v0.2 (21 Failures)
      </button>
      <button type="button" class="lab-preset-btn" data-w2-mode="delta" aria-pressed="false">
        Net Reduction Delta (−72.4% Failures)
      </button>
    </div>

    <div class="lab-metrics-row" id="w2-summary-cards"></div>

    <div class="heatmap-grid-wrap" id="w2-heatmap-mount" role="region" aria-label="2D State-Transition Failure Matrix"></div>

    <div class="trace-inspector" id="w2-inspector" aria-live="polite"></div>
  </div>
</section>
""".strip()

    return f"""
<section class="web-only-simulator interactive-lab" id="lab-widget-2" aria-labelledby="w2-heading">
  <div class="lab-banner">
    <div class="lab-banner-title" id="w2-heading">
      <span class="lab-tag">在线交互实验台 · 第 8 章</span>
      <span>OpsPilot 状态转移失败热力图与轨迹下钻台</span>
    </div>
    <span class="lab-seed-note">样本量：{w2['n_traces']} 条多步轨迹 · 按首次出错步骤归因</span>
  </div>

  <div class="lab-body">
    <p class="lab-desc">
      在修复前基线 v0.1（{w2['v0_1']['n_failed']} 条失败，通过率 {w2['v0_1']['pass_rate_pct']}%）与修复后版本 v0.2（{w2['v0_2']['n_failed']} 条失败，通过率 {w2['v0_2']['pass_rate_pct']}%）之间切换，选择任意非零单元格查看对应故障链的代表性轨迹、根因分析与工程修复方式。
    </p>

    <div class="lab-presets" role="tablist" aria-label="热力图版本切换">
      <button type="button" class="lab-preset-btn" data-w2-mode="v0_1" aria-pressed="true">
        修复前基线 v0.1（76 条失败）
      </button>
      <button type="button" class="lab-preset-btn" data-w2-mode="v0_2" aria-pressed="false">
        修复后版本 v0.2（21 条失败）
      </button>
      <button type="button" class="lab-preset-btn" data-w2-mode="delta" aria-pressed="false">
        前后变化对比（故障减少 72.4%）
      </button>
    </div>

    <div class="lab-metrics-row" id="w2-summary-cards"></div>

    <div class="heatmap-grid-wrap" id="w2-heatmap-mount" role="region" aria-label="二维状态转移故障矩阵"></div>

    <div class="trace-inspector" id="w2-inspector" aria-live="polite"></div>
  </div>
</section>
""".strip()


def render_widget3_html(seeds: dict[str, Any], lang: str = "zh") -> str:
    """Interactive Widget 3 (Ch 12, Web Only): Model Cascade Offline Threshold & Cost Calibrator."""
    w3 = seeds["widget3"]
    r_pct = w3["target_r"] * 100.0
    vol = w3["daily_volume"]
    savings = max(0.0, w3["baseline_daily_cost_usd"] - w3["cascade_daily_cost_usd"])
    savings_pct = (savings / max(0.01, w3["baseline_daily_cost_usd"])) * 100.0

    if lang == "en":
        return f"""
<section class="web-only-simulator interactive-lab" id="lab-widget-3" aria-labelledby="w3-heading">
  <div class="lab-banner">
    <div class="lab-banner-title" id="w3-heading">
      <span class="lab-tag">Interactive Lab · Chapter 12</span>
      <span>Offline Model Cascade Confidence Threshold &amp; Cost Calibrator</span>
    </div>
    <span class="lab-seed-note">Held-Out Calibration Set: {w3.get('held_out_n', 500)} Traces · Descending Confidence Scan</span>
  </div>

  <div class="lab-body">
    <p class="lab-desc">
      Adjust the minimum Oracle agreement target (90.0% to 99.0%) and daily traffic volume to scan the Proxy model's confidence threshold on the held-out calibration set, computing interception rate, end-to-end agreement, expected latency, and daily inference spend.
    </p>

    <div class="lab-presets" role="group" aria-label="Cascade calibration presets">
      <button type="button" class="lab-preset-btn" data-w3-preset="standard" aria-pressed="true">
        Recommended Production Target (95.0% Agreement · 10,000 Calls/Day)
      </button>
      <button type="button" class="lab-preset-btn" data-w3-preset="strict" aria-pressed="false">
        High-Stakes Risk Tier (98.0% Agreement · 10,000 Calls/Day)
      </button>
      <button type="button" class="lab-preset-btn" data-w3-preset="aggressive" aria-pressed="false">
        High-Throughput Cost-Saving Tier (92.0% Agreement · 50,000 Calls/Day)
      </button>
    </div>

    <div class="lab-controls-grid">
      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w3-target-r">
          <span>Minimum Oracle Agreement Target</span>
          <span class="lab-slider-val" id="w3-target-r-val">{r_pct:.1f}%</span>
        </label>
        <input type="range" id="w3-target-r" min="0.900" max="0.990" step="0.005" value="{w3['target_r']:.3f}">
      </div>

      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w3-volume">
          <span>Daily Traffic Volume (Calls/Day)</span>
          <span class="lab-slider-val" id="w3-volume-val">{vol:,}</span>
        </label>
        <input type="range" id="w3-volume" min="1000" max="100000" step="1000" value="{vol}">
      </div>
    </div>

    <div class="lab-metrics-row">
      <div class="lab-metric-card">
        <div class="lab-metric-name">Calibrated Threshold t*</div>
        <div class="lab-metric-num" id="w3-out-tstar">{w3['calibrated_t_star']:.4f}</div>
        <div class="lab-metric-sub" id="w3-out-agr">Accepted agreement {w3['achieved_agreement']*100:.2f}%</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">Proxy Interception Rate</div>
        <div class="lab-metric-num" id="w3-out-intercept">{w3['proxy_interception_rate']*100:.1f}%</div>
        <div class="lab-metric-sub" id="w3-out-escalate">Escalated to Oracle {(1.0-w3['proxy_interception_rate'])*100:.1f}%</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">Cascade Daily Spend</div>
        <div class="lab-metric-num" id="w3-out-cost">${w3['cascade_daily_cost_usd']:.2f}/d</div>
        <div class="lab-metric-sub" id="w3-out-basecost">All-Oracle baseline ${w3['baseline_daily_cost_usd']:.2f}/d</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">Daily Savings &amp; Latency</div>
        <div class="lab-metric-num" id="w3-out-savings">-${savings:.2f}/d ({savings_pct:.1f}%)</div>
        <div class="lab-metric-sub" id="w3-out-latency">Includes two-hop escalation latency</div>
      </div>
    </div>

    <div id="w3-chart-mount" aria-live="polite"></div>
  </div>
</section>
""".strip()

    return f"""
<section class="web-only-simulator interactive-lab" id="lab-widget-3" aria-labelledby="w3-heading">
  <div class="lab-banner">
    <div class="lab-banner-title" id="w3-heading">
      <span class="lab-tag">在线交互实验台 · 第 12 章</span>
      <span>模型级联离线置信度阈值与成本校准器</span>
    </div>
    <span class="lab-seed-note">留出集样本：{w3.get('held_out_n', 500)} 条 · 置信度降序扫描</span>
  </div>

  <div class="lab-body">
    <p class="lab-desc">
      调节目标一致率下限（90.0% 至 99.0%）与每日线上调用规模，在留出校准集上扫描轻量代理模型（Proxy）的置信度阈值，即时计算拦截分流比例、端到端一致率、平均响应延迟与每日推理成本。
    </p>

    <div class="lab-presets" role="group" aria-label="级联校准策略预设">
      <button type="button" class="lab-preset-btn" data-w3-preset="standard" aria-pressed="true">
        生产推荐档（目标一致率 95.0% · 每天 10,000 次）
      </button>
      <button type="button" class="lab-preset-btn" data-w3-preset="strict" aria-pressed="false">
        高风险风控档（目标一致率 98.0% · 每天 10,000 次）
      </button>
      <button type="button" class="lab-preset-btn" data-w3-preset="aggressive" aria-pressed="false">
        高吞吐降本档（目标一致率 92.0% · 每天 50,000 次）
      </button>
    </div>

    <div class="lab-controls-grid">
      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w3-target-r">
          <span>目标一致率下限</span>
          <span class="lab-slider-val" id="w3-target-r-val">{r_pct:.1f}%</span>
        </label>
        <input type="range" id="w3-target-r" min="0.900" max="0.990" step="0.005" value="{w3['target_r']:.3f}">
      </div>

      <div class="lab-slider-field">
        <label class="lab-slider-label" for="w3-volume">
          <span>日均请求量（次/天）</span>
          <span class="lab-slider-val" id="w3-volume-val">{vol:,}</span>
        </label>
        <input type="range" id="w3-volume" min="1000" max="100000" step="1000" value="{vol}">
      </div>
    </div>

    <div class="lab-metrics-row">
      <div class="lab-metric-card">
        <div class="lab-metric-name">校准置信度阈值 t*</div>
        <div class="lab-metric-num" id="w3-out-tstar">{w3['calibrated_t_star']:.4f}</div>
        <div class="lab-metric-sub" id="w3-out-agr">拦截段一致率 {w3['achieved_agreement']*100:.2f}%</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">轻量模型直接拦截率</div>
        <div class="lab-metric-num" id="w3-out-intercept">{w3['proxy_interception_rate']*100:.1f}%</div>
        <div class="lab-metric-sub" id="w3-out-escalate">升级旗舰模型 {(1.0-w3['proxy_interception_rate'])*100:.1f}%</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">级联日均总成本</div>
        <div class="lab-metric-num" id="w3-out-cost">${w3['cascade_daily_cost_usd']:.2f}/d</div>
        <div class="lab-metric-sub" id="w3-out-basecost">纯旗舰基线 ${w3['baseline_daily_cost_usd']:.2f}/d</div>
      </div>
      <div class="lab-metric-card">
        <div class="lab-metric-name">每日节省与平均延迟</div>
        <div class="lab-metric-num" id="w3-out-savings">-${savings:.2f}/d ({savings_pct:.1f}%)</div>
        <div class="lab-metric-sub" id="w3-out-latency">含升级双跳期望延迟</div>
      </div>
    </div>

    <div id="w3-chart-mount" aria-live="polite"></div>
  </div>
</section>
""".strip()


UI_STRINGS: dict[str, dict[str, str]] = {
    "zh": {
        "auto_suffix": " · 跟随系统",
        "light_paper": "浅色纸张",
        "dark_mode": "深色模式",
        "aria_to_light": "切换为浅色主题",
        "aria_to_dark": "切换为深色主题",
        "show_toc": "展开目录",
        "hide_toc": "收起目录",
        "copied": "已复制 ✓",
        "w1_naive_pass": "直觉误判：表面已达 85.0%，看似可发版",
        "w1_naive_fail": "表观通过率已低于 85.0% 门槛",
        "w1_unstable_val": "不可用",
        "w1_unstable_width": "评委辨别力过低，分母接近零",
        "w1_unstable_badge": "暂停使用评委",
        "w1_unstable_reason": "请先回到开发集改进评委提示词",
        "w1_shift_prefix": "校正位移：",
        "w1_span_prefix": "95% CI 跨度：",
        "w1_approve": "准予发布",
        "w1_approve_reason": "95% 置信下界 L ({L}%) ≥ 85.0% SLA",
        "w1_block": "拦下发布",
        "w1_block_false_pass": "表观达标但下界 L ({L}%) 低于 85.0% SLA",
        "w1_block_low": "下界 L ({L}%) 低于 85.0% SLA 门槛",
        "w1_gauge_aria": "95% Bootstrap 置信区间与 SLA 门槛标尺",
        "w2_total_traces": "评测多步轨迹总数",
        "w2_six_states": "6 个离散执行状态",
        "w2_net_eliminated": "净消除失败轨迹数",
        "w2_first_failures": "首次出错轨迹总计",
        "w2_sum_note": "等于矩阵全部单元格之和",
        "w2_e2e_pass": "端到端轨迹通过率",
        "w2_selected_hotspot": "当前选中转移节点",
        "w2_click_hint": "点击下方单元格切换轨迹",
        "w2_row_sum": "行合计",
        "w2_col_sum": "列合计（按首次出错状态）",
        "w2_cell_aria": "从 {from} 进入 {to} 首次出错计数 {val}",
        "w2_path_title": "状态转移路径：",
        "w2_zero_badge": "0 次首错（健康路径）",
        "w2_zero_desc": "在评测集的 {n} 条多步轨迹中，该交接处未发生首次出错。可点击上方深色热点单元格（如 GenArgs → ExecTool 或 HandleOut → GenArgs）查看代表性故障轨迹与修复方案。",
        "w2_drill_title": "热点下钻：",
        "w2_sample_prefix": "· 代表性轨迹 ",
        "w2_count_unit": " 次",
        "w2_k_query": "用户请求",
        "w2_k_spans": "轨迹片段",
        "w2_k_root": "首次出错根因",
        "w2_k_fix": "v0.2 工程修复",
        "w3_all_oracle": "1.00（全转旗舰模型）",
        "w3_fallback_note": "轻量模型无法满足该一致率 → 自动全量转交旗舰模型",
        "w3_agr_fmt": "拦截段一致率：{p}% | 端到端一致率：{s}%",
        "w3_esc_fmt": "升级旗舰模型比例：{e}%",
        "w3_base_fmt": "纯旗舰基线：${b}/d",
        "w3_lat_fmt": "平均延迟：{l} ms（纯旗舰 {o} ms）",
        "w3_svg_aria": "模型级联离线置信度扫描曲线",
        "w3_leg_agr": "累计一致率",
        "w3_leg_cov": "轻量模型累计拦截率",
        "w3_x_high": "conf=1.00 (高置信)",
        "w3_x_low": "conf=0.50 (放宽阈值 →)",
        "w3_target_lbl": "目标一致率 r=",
        "w3_cal_lbl": "校准点 t*=",
    },
    "en": {
        "auto_suffix": " · Auto",
        "light_paper": "Light Paper",
        "dark_mode": "Dark Mode",
        "aria_to_light": "Switch to light paper theme",
        "aria_to_dark": "Switch to dark theme",
        "show_toc": "Show Contents",
        "hide_toc": "Hide Contents",
        "copied": "Copied ✓",
        "w1_naive_pass": "Naive check: raw rate ≥ 85.0% looks ready to ship",
        "w1_naive_fail": "Raw observed rate is already below 85.0% SLA",
        "w1_unstable_val": "Unstable",
        "w1_unstable_width": "Judge discrimination too low (denominator near zero)",
        "w1_unstable_badge": "Judge Invalid",
        "w1_unstable_reason": "Refine judge prompt on the development split first",
        "w1_shift_prefix": "Bias shift: ",
        "w1_span_prefix": "95% CI width: ",
        "w1_approve": "Approve Release",
        "w1_approve_reason": "95% CI lower bound L ({L}%) ≥ 85.0% SLA",
        "w1_block": "Hold Release",
        "w1_block_false_pass": "Raw rate passed, but lower bound L ({L}%) < 85.0% SLA",
        "w1_block_low": "Lower bound L ({L}%) is below the 85.0% SLA threshold",
        "w1_gauge_aria": "95% Bootstrap confidence interval vs. SLA release bar",
        "w2_total_traces": "Evaluated Multi-Step Traces",
        "w2_six_states": "6 discrete execution states",
        "w2_net_eliminated": "Net Eliminated Failures",
        "w2_first_failures": "Total First-Failure Traces",
        "w2_sum_note": "Equals sum across all matrix cells",
        "w2_e2e_pass": "End-to-End Pass Rate",
        "w2_selected_hotspot": "Selected Transition",
        "w2_click_hint": "Select any cell below to inspect",
        "w2_row_sum": "Row Sum",
        "w2_col_sum": "Column Sum (by Failure State)",
        "w2_cell_aria": "Transition from {from} to {to}, first-failure count {val}",
        "w2_path_title": "Transition Path: ",
        "w2_zero_badge": "0 First Failures (Healthy)",
        "w2_zero_desc": "Across all {n} evaluated multi-step traces, no first failure occurred at this handoff. Select a highlighted hotspot cell above (such as GenArgs → ExecTool or HandleOut → GenArgs) to inspect a sample trace and engineering fix.",
        "w2_drill_title": "Hotspot Drill-Down: ",
        "w2_sample_prefix": "· Sample Trace ",
        "w2_count_unit": "",
        "w2_k_query": "User Query",
        "w2_k_spans": "Trace Spans",
        "w2_k_root": "First-Failure Root Cause",
        "w2_k_fix": "v0.2 Engineering Fix",
        "w3_all_oracle": "1.00 (100% Oracle)",
        "w3_fallback_note": "Proxy cannot meet target agreement → safely routing 100% to Oracle",
        "w3_agr_fmt": "Accepted agreement: {p}% | End-to-end: {s}%",
        "w3_esc_fmt": "Escalated to Oracle: {e}%",
        "w3_base_fmt": "All-Oracle baseline: ${b}/d",
        "w3_lat_fmt": "Expected latency: {l} ms (Oracle {o} ms)",
        "w3_svg_aria": "Offline model cascade confidence calibration curve",
        "w3_leg_agr": "Cumulative Oracle Agreement",
        "w3_leg_cov": "Cumulative Proxy Interception",
        "w3_x_high": "conf=1.00 (highest)",
        "w3_x_low": "conf=0.50 (lower cutoff →)",
        "w3_target_lbl": "Target r=",
        "w3_cal_lbl": "Calibrated t*=",
    },
}


def get_interactive_labs_js(seeds: dict[str, Any], lang: str = "zh") -> str:
    """Self-contained Vanilla JS driving all 3 simulators, theme toggle, TOC scrollspy & copy buttons."""
    if lang == "zh":
        lang_seeds = seeds
    else:
        lang_seeds = json.loads(json.dumps(seeds))
        cell_details = lang_seeds.get("widget2", {}).get("cell_details", {})
        for det in cell_details.values():
            if isinstance(det, dict):
                det.pop("zh_root_cause", None)
                det.pop("zh_fix", None)
    seed_json = json.dumps(lang_seeds, ensure_ascii=False)
    i18n_json = json.dumps(UI_STRINGS.get(lang, UI_STRINGS["zh"]), ensure_ascii=False)
    is_zh = "true" if lang == "zh" else "false"

    return f"""
(function () {{
  "use strict";

  const LAB_SEEDS = {seed_json};
  const T = {i18n_json};
  const IS_ZH = {is_zh};

  const metaScheme = document.querySelector('meta[name="color-scheme"]');
  const themeBtn = document.getElementById("theme-toggle-btn");
  const themeBtnLabel = document.getElementById("theme-toggle-label");
  const darkMql = window.matchMedia("(prefers-color-scheme: dark)");

  function getRenderedScheme() {{
    const dt = document.documentElement.dataset.theme;
    if (dt === "dark" || dt === "light") return dt;
    const content = metaScheme ? metaScheme.content : "light dark";
    if (content === "dark" || content === "light") return content;
    return darkMql.matches ? "dark" : "light";
  }}

  function applySchemeState(val) {{
    if (val === "dark" || val === "light") {{
      if (metaScheme) metaScheme.content = val;
      document.documentElement.dataset.theme = val;
    }} else {{
      if (metaScheme) metaScheme.content = "light dark";
      delete document.documentElement.dataset.theme;
    }}
  }}

  function safeGetStorage(k) {{
    try {{ return localStorage.getItem(k); }} catch (_) {{ return null; }}
  }}
  function safeSetStorage(k, v) {{
    try {{
      if (v === null) localStorage.removeItem(k);
      else localStorage.setItem(k, v);
    }} catch (_) {{}}
  }}

  function syncThemeButtonUI() {{
    if (!themeBtn) return;
    const current = getRenderedScheme();
    if (themeBtnLabel) {{
      const stored = safeGetStorage("color-scheme");
      const suffix = stored ? "" : T.auto_suffix;
      themeBtnLabel.textContent = current === "dark" ? (T.light_paper + suffix) : (T.dark_mode + suffix);
    }}
    const lbl = current === "dark" ? T.aria_to_light : T.aria_to_dark;
    themeBtn.setAttribute("aria-label", lbl);
    themeBtn.setAttribute("title", lbl);
  }}

  if (themeBtn) {{
    themeBtn.addEventListener("click", function () {{
      const current = getRenderedScheme();
      const target = current === "dark" ? "light" : "dark";
      const sysScheme = darkMql.matches ? "dark" : "light";
      if (target === sysScheme) {{
        safeSetStorage("color-scheme", null);
        applySchemeState(null);
      }} else {{
        safeSetStorage("color-scheme", target);
        applySchemeState(target);
      }}
      syncThemeButtonUI();
    }});
    darkMql.addEventListener("change", syncThemeButtonUI);
    window.addEventListener("storage", function (ev) {{
      if (ev.key === "color-scheme") {{
        applySchemeState(ev.newValue);
        syncThemeButtonUI();
      }}
    }});
    syncThemeButtonUI();
  }}

  const desktopTocBtn = document.getElementById("desktop-toc-toggle");
  if (desktopTocBtn) {{
    desktopTocBtn.addEventListener("click", function () {{
      const collapsed = document.body.classList.toggle("toc-collapsed");
      desktopTocBtn.setAttribute("aria-expanded", collapsed ? "false" : "true");
      const lbl = collapsed ? T.show_toc : T.hide_toc;
      desktopTocBtn.setAttribute("aria-label", lbl);
      desktopTocBtn.setAttribute("title", lbl);
    }});
  }}

  const mobileDrawer = document.getElementById("mobile-toc-drawer");
  const mobileOpenBtn = document.getElementById("mobile-toc-open");
  const mobileCloseBtn = document.getElementById("mobile-toc-close");
  if (mobileDrawer && mobileOpenBtn && mobileCloseBtn) {{
    const sheet = mobileDrawer.querySelector(".Drawer-sheet");
    const openMobile = function () {{
      mobileDrawer.showModal();
      mobileOpenBtn.setAttribute("aria-expanded", "true");
    }};
    const closeMobile = function () {{
      mobileDrawer.close();
      mobileOpenBtn.setAttribute("aria-expanded", "false");
    }};
    mobileOpenBtn.addEventListener("click", openMobile);
    mobileCloseBtn.addEventListener("click", closeMobile);
    mobileDrawer.addEventListener("click", function (ev) {{
      if (sheet && !sheet.contains(ev.target)) closeMobile();
    }});
    mobileDrawer.addEventListener("close", function () {{
      mobileOpenBtn.setAttribute("aria-expanded", "false");
    }});
    mobileDrawer.querySelectorAll("a[href^='#']").forEach(function (a) {{
      a.addEventListener("click", closeMobile);
    }});
  }}

  if (!window.CSS || !CSS.supports("animation-timeline", "scroll()")) {{
    const prog = document.getElementById("reading-progress");
    if (prog) {{
      window.addEventListener("scroll", function () {{
        const scrollable = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        const ratio = Math.min(1, Math.max(0, window.scrollY / scrollable));
        prog.style.transform = "scaleX(" + ratio.toFixed(4) + ")";
      }}, {{ passive: true }});
    }}
  }}

  const tocLinks = Array.from(document.querySelectorAll(".toc-nav a[href^='#']"));
  if (window.CSS && CSS.supports("scroll-target-group: auto")) {{
    const syncAria = function () {{
      const cur = document.querySelector(".toc-nav a:target-current");
      tocLinks.forEach(function (l) {{
        l.setAttribute("aria-current", l === cur ? "true" : "false");
      }});
    }};
    document.addEventListener("scrollend", syncAria, {{ passive: true }});
  }} else if ("IntersectionObserver" in window && tocLinks.length > 0) {{
    const targets = tocLinks
      .map(function (a) {{ return document.getElementById(a.getAttribute("href").slice(1)); }})
      .filter(Boolean);
    const obs = new IntersectionObserver(function (entries) {{
      entries.forEach(function (entry) {{
        if (entry.isIntersecting) {{
          const id = "#" + entry.target.id;
          tocLinks.forEach(function (link) {{
            const active = link.getAttribute("href") === id;
            link.classList.toggle("target-current", active);
            link.setAttribute("aria-current", active ? "true" : "false");
          }});
        }}
      }});
    }}, {{ rootMargin: "-18% 0px -72% 0px", threshold: 0 }});
    targets.forEach(function (t) {{ obs.observe(t); }});
  }}

  document.querySelectorAll(".copy-btn").forEach(function (btn) {{
    btn.addEventListener("click", function () {{
      const wrapper = btn.closest(".code-block-wrapper");
      const pre = wrapper ? wrapper.querySelector("pre") : null;
      if (!pre) return;
      const text = pre.innerText || pre.textContent || "";
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(text).then(function () {{
          showCopied(btn);
        }}).catch(function () {{ fallbackCopy(text, btn); }});
      }} else {{
        fallbackCopy(text, btn);
      }}
    }});
  }});

  function fallbackCopy(text, btn) {{
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {{ document.execCommand("copy"); showCopied(btn); }} catch (_) {{}}
    document.body.removeChild(ta);
  }}

  function showCopied(btn) {{
    const orig = btn.textContent;
    btn.textContent = T.copied;
    btn.setAttribute("data-copied", "true");
    setTimeout(function () {{
      btn.textContent = orig;
      btn.removeAttribute("data-copied");
    }}, 1600);
  }}

  function mulberry32(seed) {{
    let a = seed >>> 0;
    return function () {{
      a |= 0;
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    }};
  }}

  function binomialSample(n, p, rand) {{
    let hits = 0;
    for (let i = 0; i < n; i++) {{
      if (rand() < p) hits++;
    }}
    return hits;
  }}

  /* 1. Widget 1: Rogan-Gladen & Bootstrap CI */
  (function initWidget1() {{
    const tprEl = document.getElementById("w1-tpr");
    const tnrEl = document.getElementById("w1-tnr");
    const nEl = document.getElementById("w1-ntest");
    const pobsEl = document.getElementById("w1-pobs");
    const gaugeEl = document.getElementById("w1-gauge-container");
    if (!tprEl || !tnrEl || !nEl || !pobsEl || !gaugeEl) return;

    const s1 = LAB_SEEDS.widget1;
    const slaBar = s1.sla_bar || 0.85;
    const passRatio = s1.test_pass_ratio || 0.5;

    function computeRoganGladenBootstrap(tpr, tnr, nTest, pObs) {{
      const denom = tpr + tnr - 1.0;
      if (denom < 0.05) return {{ unstable: true, denom: denom }};
      const rawTheta = (pObs + tnr - 1.0) / denom;
      const thetaHat = Math.min(1.0, Math.max(0.0, rawTheta));
      const nPass = Math.max(5, Math.round(nTest * passRatio));
      const nFail = Math.max(5, nTest - nPass);
      const pTrueRate = Math.round(nPass * tpr) / nPass;
      const fTrueRate = Math.round(nFail * tnr) / nFail;

      const B = 3000;
      const rand = mulberry32(42 + Math.round(tpr * 1000) + Math.round(tnr * 1000) + nTest);
      const boots = [];
      for (let b = 0; b < B; b++) {{
        const nP = Math.max(1, binomialSample(nTest, nPass / nTest, rand));
        const nF = Math.max(1, nTest - nP);
        const tprStar = binomialSample(nP, pTrueRate, rand) / nP;
        const tnrStar = binomialSample(nF, fTrueRate, rand) / nF;
        const dStar = tprStar + tnrStar - 1.0;
        if (dStar >= 0.05) {{
          boots.push(Math.min(1.0, Math.max(0.0, (pObs + tnrStar - 1.0) / dStar)));
        }}
      }}
      boots.sort(function (x, y) {{ return x - y; }});
      const lo = boots.length > 10 ? boots[Math.floor(0.025 * (boots.length - 1))] : 0.0;
      const hi = boots.length > 10 ? boots[Math.floor(0.975 * (boots.length - 1))] : 1.0;
      return {{ unstable: false, denom: denom, thetaHat: thetaHat, ciLow: lo, ciHigh: hi }};
    }}

    function updateW1(exactOverride) {{
      const tpr = parseFloat(tprEl.value);
      const tnr = parseFloat(tnrEl.value);
      const nTest = parseInt(nEl.value, 10);
      const pObs = parseFloat(pobsEl.value);

      document.getElementById("w1-tpr-val").textContent = tpr.toFixed(3);
      document.getElementById("w1-tnr-val").textContent = tnr.toFixed(3);
      document.getElementById("w1-ntest-val").textContent = String(nTest);
      document.getElementById("w1-pobs-val").textContent = (pObs * 100).toFixed(1) + "%";

      document.getElementById("w1-out-pobs").textContent = (pObs * 100).toFixed(2) + "%";
      document.getElementById("w1-out-naive").textContent = pObs >= slaBar ? T.w1_naive_pass : T.w1_naive_fail;

      const res = exactOverride
        ? {{ unstable: false, denom: tpr + tnr - 1.0, thetaHat: exactOverride.theta_hat, ciLow: exactOverride.ci_lower, ciHigh: exactOverride.ci_upper }}
        : computeRoganGladenBootstrap(tpr, tnr, nTest, pObs);

      const thetaEl = document.getElementById("w1-out-theta");
      const shiftEl = document.getElementById("w1-out-shift");
      const ciEl = document.getElementById("w1-out-ci");
      const widthEl = document.getElementById("w1-out-width");
      const verdictEl = document.getElementById("w1-out-verdict");
      const reasonEl = document.getElementById("w1-out-reason");

      if (res.unstable) {{
        thetaEl.textContent = T.w1_unstable_val;
        shiftEl.textContent = "TPR + TNR − 1 = " + res.denom.toFixed(3) + " < 0.05";
        ciEl.textContent = "[N/A, N/A]";
        widthEl.textContent = T.w1_unstable_width;
        verdictEl.innerHTML = '<span class="verdict-badge verdict-fail">' + T.w1_unstable_badge + '</span>';
        reasonEl.textContent = T.w1_unstable_reason;
        gaugeEl.innerHTML = "";
        return;
      }}

      const diffPct = (res.thetaHat - pObs) * 100;
      thetaEl.textContent = (res.thetaHat * 100).toFixed(2) + "%";
      shiftEl.textContent = T.w1_shift_prefix + (diffPct >= 0 ? "+" : "") + diffPct.toFixed(2) + " pp";
      ciEl.textContent = "[" + (res.ciLow * 100).toFixed(1) + "%, " + (res.ciHigh * 100).toFixed(1) + "%]";
      widthEl.textContent = T.w1_span_prefix + ((res.ciHigh - res.ciLow) * 100).toFixed(1) + " pp";

      const passed = res.ciLow >= slaBar;
      const lStr = (res.ciLow * 100).toFixed(1);
      if (passed) {{
        verdictEl.innerHTML = '<span class="verdict-badge verdict-pass">' + T.w1_approve + '</span>';
        reasonEl.textContent = T.w1_approve_reason.replace("{{L}}", lStr);
      }} else {{
        verdictEl.innerHTML = '<span class="verdict-badge verdict-fail">' + T.w1_block + '</span>';
        reasonEl.textContent = (pObs >= slaBar ? T.w1_block_false_pass : T.w1_block_low).replace("{{L}}", lStr);
      }}

      const scaleX = function (v) {{
        const clamped = Math.min(1.0, Math.max(0.5, v));
        return 60 + ((clamped - 0.5) / 0.5) * 760;
      }};
      const xSla = scaleX(slaBar);
      const xLo = scaleX(res.ciLow);
      const xHi = scaleX(res.ciHigh);
      const xTh = scaleX(res.thetaHat);
      const xObs = scaleX(pObs);
      const ciColor = passed ? "var(--svg-pass)" : "var(--svg-fail)";
      const ciFill = passed ? "var(--svg-pass-bg)" : "var(--svg-fail-bg)";

      let ticks = "";
      for (let pct = 50; pct <= 100; pct += 10) {{
        const tx = scaleX(pct / 100);
        ticks += '<line x1="' + tx + '" y1="54" x2="' + tx + '" y2="64" stroke="var(--svg-border)" stroke-width="1.2"/>';
        ticks += '<text x="' + tx + '" y="80" text-anchor="middle" font-size="12" font-family="JetBrains Mono, monospace" fill="var(--svg-muted)">' + pct + '%</text>';
      }}

      gaugeEl.innerHTML =
        '<svg viewBox="0 0 880 105" role="img" aria-label="' + T.w1_gauge_aria + '" style="width:100%;height:auto;display:block;">' +
        '<rect x="2" y="2" width="876" height="101" rx="3" fill="var(--svg-subtle)" stroke="var(--svg-hairline)"/>' +
        '<line x1="60" y1="54" x2="820" y2="54" stroke="var(--svg-border)" stroke-width="3"/>' +
        ticks +
        '<rect x="' + xLo + '" y="44" width="' + Math.max(4, xHi - xLo) + '" height="20" rx="3" fill="' + ciFill + '" stroke="' + ciColor + '" stroke-width="2"/>' +
        '<line x1="' + xSla + '" y1="18" x2="' + xSla + '" y2="88" stroke="var(--svg-fail)" stroke-width="2.2" stroke-dasharray="4,2"/>' +
        '<text x="' + xSla + '" y="14" text-anchor="middle" font-size="12" font-family="JetBrains Mono, monospace" font-weight="700" fill="var(--svg-fail)">SLA 85.0%</text>' +
        '<circle cx="' + xObs + '" cy="54" r="5.5" fill="var(--svg-warn)"/>' +
        '<text x="' + xObs + '" y="36" text-anchor="middle" font-size="12" font-family="JetBrains Mono, monospace" font-weight="700" fill="var(--svg-warn)">p_obs</text>' +
        '<circle cx="' + xTh + '" cy="54" r="6" fill="var(--svg-accent)"/>' +
        '<text x="' + xTh + '" y="96" text-anchor="middle" font-size="12" font-family="JetBrains Mono, monospace" font-weight="700" fill="var(--svg-accent)">θ̂=' + (res.thetaHat * 100).toFixed(1) + '%</text>' +
        '</svg>';
    }}

    function clearPresetButtons() {{
      document.querySelectorAll("[data-w1-preset]").forEach(function (b) {{
        b.setAttribute("aria-pressed", "false");
      }});
    }}

    [tprEl, tnrEl, nEl, pobsEl].forEach(function (el) {{
      el.addEventListener("input", function () {{
        clearPresetButtons();
        updateW1(null);
      }});
    }});

    document.querySelectorAll("[data-w1-preset]").forEach(function (btn) {{
      btn.addEventListener("click", function () {{
        clearPresetButtons();
        btn.setAttribute("aria-pressed", "true");
        const key = btn.getAttribute("data-w1-preset");
        if (key === "blocked") {{
          tprEl.value = s1.blocked.tpr;
          tnrEl.value = s1.blocked.tnr;
          nEl.value = s1.blocked.n_test;
          pobsEl.value = s1.blocked.p_obs;
          updateW1(s1.blocked);
        }} else if (key === "approved") {{
          tprEl.value = s1.approved.tpr;
          tnrEl.value = s1.approved.tnr;
          nEl.value = s1.approved.n_test;
          pobsEl.value = s1.approved.p_obs;
          updateW1(s1.approved);
        }} else if (key === "boost_tpr") {{
          tprEl.value = Math.min(0.99, s1.blocked.tpr + 0.01);
          tnrEl.value = Math.min(0.99, s1.blocked.tnr + 0.12);
          nEl.value = 160;
          pobsEl.value = s1.blocked.p_obs;
          updateW1(null);
        }} else if (key === "random_guard") {{
          tprEl.value = 0.52;
          tnrEl.value = 0.51;
          nEl.value = 85;
          pobsEl.value = 0.86;
          updateW1(null);
        }}
      }});
    }});

    updateW1(s1.blocked);
  }})();

  /* 2. Widget 2: OpsPilot 2D Transition Failure Heatmap Explorer */
  (function initWidget2() {{
    const mount = document.getElementById("w2-heatmap-mount");
    const inspector = document.getElementById("w2-inspector");
    const cardsMount = document.getElementById("w2-summary-cards");
    if (!mount || !inspector || !cardsMount) return;

    const w2 = LAB_SEEDS.widget2;
    const states = w2.states;
    let currentMode = "v0_1";
    let selectedKey = "GenArgs->ExecTool";

    function escapeHtml(s) {{
      return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
    }}

    function cellStyle(val, mode) {{
      if (val === 0) return "background:transparent;color:var(--muted);font-weight:400;";
      if (mode === "delta") {{
        const alpha = Math.min(0.85, 0.18 + (Math.abs(val) / 24) * 0.65);
        return "background:color-mix(in srgb, var(--pass-bg) " + Math.round(alpha * 100) + "%, transparent);color:var(--pass);";
      }}
      const ratio = Math.min(1, val / 24);
      return ratio >= 0.45 ? "background:var(--fail-bg);color:var(--fail);" : "background:var(--warn-bg);color:var(--warn);";
    }}

    function renderHeatmap() {{
      const m01 = w2.v0_1.matrix;
      const m02 = w2.v0_2.matrix;
      const activeMat = states.map(function (_, r) {{
        return states.map(function (__, c) {{
          if (currentMode === "v0_1") return m01[r][c];
          if (currentMode === "v0_2") return m02[r][c];
          return m02[r][c] - m01[r][c];
        }});
      }});

      let totalSum = 0;
      const colSums = new Array(states.length).fill(0);
      activeMat.forEach(function (row) {{
        row.forEach(function (v, c) {{
          totalSum += v;
          colSums[c] += v;
        }});
      }});

      const activeMeta = currentMode === "v0_2" ? w2.v0_2 : w2.v0_1;
      cardsMount.innerHTML =
        '<div class="lab-metric-card"><div class="lab-metric-name">' + T.w2_total_traces + '</div><div class="lab-metric-num">' + w2.n_traces + '</div><div class="lab-metric-sub">' + T.w2_six_states + '</div></div>' +
        '<div class="lab-metric-card"><div class="lab-metric-name">' + (currentMode === "delta" ? T.w2_net_eliminated : T.w2_first_failures) + '</div><div class="lab-metric-num">' + (currentMode === "delta" ? totalSum : activeMeta.n_failed) + '</div><div class="lab-metric-sub">' + T.w2_sum_note + '</div></div>' +
        '<div class="lab-metric-card"><div class="lab-metric-name">' + T.w2_e2e_pass + '</div><div class="lab-metric-num">' + (currentMode === "delta" ? ("+" + (w2.v0_2.pass_rate_pct - w2.v0_1.pass_rate_pct).toFixed(1) + " pp") : (activeMeta.pass_rate_pct.toFixed(1) + "%")) + '</div><div class="lab-metric-sub">v0.1 (' + w2.v0_1.pass_rate_pct + '%) → v0.2 (' + w2.v0_2.pass_rate_pct + '%)</div></div>' +
        '<div class="lab-metric-card"><div class="lab-metric-name">' + T.w2_selected_hotspot + '</div><div class="lab-metric-num" style="font-size:0.9rem;">' + escapeHtml(selectedKey.replace("->", " → ")) + '</div><div class="lab-metric-sub">' + T.w2_click_hint + '</div></div>';

      let htmlStr = '<table class="heatmap-table"><thead><tr><th>From State ↓ \\ Failure In →</th>';
      states.forEach(function (s) {{ htmlStr += "<th>" + escapeHtml(s) + "</th>"; }});
      htmlStr += "<th>" + T.w2_row_sum + "</th></tr></thead><tbody>";

      states.forEach(function (sFrom, r) {{
        let rowSum = 0;
        htmlStr += "<tr><th>" + escapeHtml(sFrom) + "</th>";
        states.forEach(function (sIn, c) {{
          const val = activeMat[r][c];
          rowSum += val;
          const key = sFrom + "->" + sIn;
          const isSel = key === selectedKey;
          const disp = val === 0 ? "0" : (currentMode === "delta" && val > 0 ? "+" + val : String(val));
          const ariaTxt = T.w2_cell_aria.replace("{{from}}", escapeHtml(sFrom)).replace("{{to}}", escapeHtml(sIn)).replace("{{val}}", disp);
          htmlStr +=
            '<td><button type="button" class="hm-cell-btn" data-hm-key="' + escapeHtml(key) + '" ' +
            'aria-selected="' + (isSel ? "true" : "false") + '" ' +
            'aria-label="' + ariaTxt + '" ' +
            'style="' + cellStyle(val, currentMode) + '">' + disp + "</button></td>";
        }});
        htmlStr += "<td><strong>" + rowSum + "</strong></td></tr>";
      }});

      htmlStr += "<tr><th>" + T.w2_col_sum + "</th>";
      colSums.forEach(function (cs) {{ htmlStr += "<td><strong>" + cs + "</strong></td>"; }});
      htmlStr += "<td><strong>" + totalSum + "</strong></td></tr></tbody></table>";

      mount.innerHTML = htmlStr;
      mount.querySelectorAll("[data-hm-key]").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          selectedKey = btn.getAttribute("data-hm-key");
          renderHeatmap();
          renderInspector();
        }});
      }});
    }}

    function formatInlineCode(s) {{
      return escapeHtml(s).replace(/`([^`]+)`/g, "<code>$1</code>");
    }}

    function renderInspector() {{
      const detail = w2.cell_details[selectedKey];
      const parts = selectedKey.split("->");
      const sFrom = parts[0] || "";
      const sIn = parts[1] || "";

      if (!detail) {{
        inspector.innerHTML =
          '<div class="trace-inspector-head">' +
          '<strong>' + T.w2_path_title + '<code>' + escapeHtml(sFrom) + ' → ' + escapeHtml(sIn) + '</code></strong>' +
          '<span class="verdict-badge verdict-pass">' + T.w2_zero_badge + '</span>' +
          '</div>' +
          '<p style="margin:0;font-size:0.83rem;color:var(--ink-secondary);">' + T.w2_zero_desc.replace("{{n}}", String(w2.n_traces)) + '</p>';
        return;
      }}

      const stepsHtml = (detail.trace_steps || []).map(function (st) {{
        const isFail = st.indexOf("FIRST FAILURE") !== -1;
        return '<div style="padding:0.32rem 0.55rem;border-inline-start:2.5px solid ' +
          (isFail ? "var(--fail)" : "var(--border-strong)") +
          ";background:" + (isFail ? "var(--fail-bg)" : "var(--bg-subtle)") +
          ';margin-block-end:0.3rem;font-family:var(--font-mono);font-size:0.76rem;">' +
          formatInlineCode(st) + "</div>";
      }}).join("");

      const rootTxt = (IS_ZH && detail.zh_root_cause) ? detail.zh_root_cause : detail.first_failure_root_cause;
      const fixTxt = (IS_ZH && detail.zh_fix) ? detail.zh_fix : detail.concrete_fix;

      inspector.innerHTML =
        '<div class="trace-inspector-head">' +
        '<div><strong>' + T.w2_drill_title + '<code>' + escapeHtml(detail.from_state) + ' → ' + escapeHtml(detail.failure_in_state) + '</code></strong> ' +
        '<span style="font-family:var(--font-mono);font-size:0.76rem;color:var(--muted);">' + T.w2_sample_prefix + escapeHtml(detail.sample_trace_id) + '</span></div>' +
        '<span class="verdict-badge verdict-warn">v0.1: ' + detail.count_v0_1 + T.w2_count_unit + ' → v0.2: ' + detail.count_v0_2 + T.w2_count_unit + ' (-' + detail.reduction_pct + '%)</span>' +
        '</div>' +
        '<div class="trace-step-grid">' +
        '<div class="trace-kv"><div class="trace-k">' + T.w2_k_query + '</div><div class="trace-v"><code>' + escapeHtml(detail.user_query) + '</code></div></div>' +
        '<div class="trace-kv"><div class="trace-k">' + T.w2_k_spans + '</div><div class="trace-v">' + stepsHtml + '</div></div>' +
        '<div class="trace-kv"><div class="trace-k">' + T.w2_k_root + '</div><div class="trace-v">' + formatInlineCode(rootTxt) + '</div></div>' +
        '<div class="trace-kv"><div class="trace-k">' + T.w2_k_fix + '</div><div class="trace-v"><strong>' + formatInlineCode(fixTxt) + '</strong></div></div>' +
        '</div>';
    }}

    document.querySelectorAll("[data-w2-mode]").forEach(function (btn) {{
      btn.addEventListener("click", function () {{
        document.querySelectorAll("[data-w2-mode]").forEach(function (b) {{ b.setAttribute("aria-pressed", "false"); }});
        btn.setAttribute("aria-pressed", "true");
        currentMode = btn.getAttribute("data-w2-mode");
        renderHeatmap();
      }});
    }});

    renderHeatmap();
    renderInspector();
  }})();

  /* 3. Widget 3: Model Cascade Offline Threshold & Cost Calibrator */
  (function initWidget3() {{
    const rEl = document.getElementById("w3-target-r");
    const volEl = document.getElementById("w3-volume");
    const chartEl = document.getElementById("w3-chart-mount");
    if (!rEl || !volEl || !chartEl) return;

    const w3 = LAB_SEEDS.widget3;

    const curveSweep = (Array.isArray(w3.curve_points) && w3.curve_points.length > 3)
      ? w3.curve_points.map(function (p) {{
          let agr = Number(p.prefix_oracle_agreement_pct ?? p.proxy_oracle_agreement ?? p.agreement ?? 95);
          if (agr > 1.0) agr /= 100.0;
          let cov = Number(p.coverage_pct ?? p.proxy_interception_rate ?? p.coverage ?? 65);
          if (cov > 1.0) cov /= 100.0;
          return {{
            conf: Number(p.confidence_cutoff ?? p.threshold ?? p.t ?? 0.88),
            agreement: agr,
            coverage: cov
          }};
        }}).sort(function (a, b) {{ return b.conf - a.conf; }})
      : [];

    function calibrateCascade(targetR) {{
      if (Array.isArray(w3.target_sweep) && w3.target_sweep.length >= 2) {{
        const rows = w3.target_sweep.slice().sort(function (a, b) {{
          return Number(a.target_oracle_agreement) - Number(b.target_oracle_agreement);
        }});
        for (let i = 0; i < rows.length; i++) {{
          if (Math.abs(Number(rows[i].target_oracle_agreement) - targetR) < 0.0011) {{
            const row = rows[i];
            return {{
              fallbackAllOracle: !row.threshold_found,
              tStar: Number(row.threshold_t_star),
              interceptionRate: Number(row.proxy_interception_rate),
              proxyAgreement: Number(row.proxy_accepted_oracle_agreement),
              systemAgreement: Number(row.end_to_end_oracle_agreement),
              sweep: curveSweep
            }};
          }}
        }}
        for (let i = 0; i < rows.length - 1; i++) {{
          const r0 = Number(rows[i].target_oracle_agreement);
          const r1 = Number(rows[i + 1].target_oracle_agreement);
          if (targetR >= r0 && targetR <= r1) {{
            const u = (targetR - r0) / Math.max(1e-6, r1 - r0);
            const lerp = function (a, b) {{ return a + u * (b - a); }};
            return {{
              fallbackAllOracle: false,
              tStar: lerp(Number(rows[i].threshold_t_star), Number(rows[i + 1].threshold_t_star)),
              interceptionRate: lerp(Number(rows[i].proxy_interception_rate), Number(rows[i + 1].proxy_interception_rate)),
              proxyAgreement: lerp(Number(rows[i].proxy_accepted_oracle_agreement), Number(rows[i + 1].proxy_accepted_oracle_agreement)),
              systemAgreement: lerp(Number(rows[i].end_to_end_oracle_agreement), Number(rows[i + 1].end_to_end_oracle_agreement)),
              sweep: curveSweep
            }};
          }}
        }}
      }}

      let chosen = null;
      curveSweep.forEach(function (pt) {{ if (pt.agreement >= targetR) chosen = pt; }});
      if (!chosen) {{
        return {{ fallbackAllOracle: true, tStar: 1.0, interceptionRate: 0.0, proxyAgreement: 1.0, systemAgreement: 1.0, sweep: curveSweep }};
      }}
      return {{
        fallbackAllOracle: false,
        tStar: chosen.conf,
        interceptionRate: chosen.coverage,
        proxyAgreement: chosen.agreement,
        systemAgreement: chosen.coverage * chosen.agreement + (1.0 - chosen.coverage),
        sweep: curveSweep
      }};
    }}

    function updateW3() {{
      const targetR = parseFloat(rEl.value);
      const volume = parseInt(volEl.value, 10);

      document.getElementById("w3-target-r-val").textContent = (targetR * 100).toFixed(1) + "%";
      document.getElementById("w3-volume-val").textContent = volume.toLocaleString("en-US");

      const cal = calibrateCascade(targetR);
      const baseCost = volume * w3.oracle_cost_per_trace;
      const cascadeCost = cal.fallbackAllOracle
        ? baseCost
        : volume * (w3.proxy_cost_per_trace + (1.0 - cal.interceptionRate) * w3.oracle_cost_per_trace);
      const saved = Math.max(0, baseCost - cascadeCost);
      const savedPct = baseCost > 0 ? (saved / baseCost) * 100 : 0;

      const avgLatency = cal.fallbackAllOracle
        ? w3.oracle_latency_ms
        : (w3.proxy_latency_ms + (1.0 - cal.interceptionRate) * w3.oracle_latency_ms);

      document.getElementById("w3-out-tstar").textContent = cal.fallbackAllOracle ? T.w3_all_oracle : cal.tStar.toFixed(4);
      document.getElementById("w3-out-agr").textContent = cal.fallbackAllOracle
        ? T.w3_fallback_note
        : T.w3_agr_fmt.replace("{{p}}", (cal.proxyAgreement * 100).toFixed(2)).replace("{{s}}", (cal.systemAgreement * 100).toFixed(1));
      document.getElementById("w3-out-intercept").textContent = (cal.interceptionRate * 100).toFixed(1) + "%";
      document.getElementById("w3-out-escalate").textContent = T.w3_esc_fmt.replace("{{e}}", ((1.0 - cal.interceptionRate) * 100).toFixed(1));
      document.getElementById("w3-out-cost").textContent = "$" + cascadeCost.toFixed(2) + "/d";
      document.getElementById("w3-out-basecost").textContent = T.w3_base_fmt.replace("{{b}}", baseCost.toFixed(2));
      document.getElementById("w3-out-savings").textContent = "-$" + saved.toFixed(2) + "/d (" + savedPct.toFixed(1) + "%)";
      document.getElementById("w3-out-latency").textContent = T.w3_lat_fmt
        .replace("{{l}}", String(Math.round(avgLatency)))
        .replace("{{o}}", String(Math.round(w3.oracle_latency_ms)));

      const xConf = function (c) {{
        const cl = Math.min(1.0, Math.max(0.5, c));
        return 68 + ((1.0 - cl) / 0.5) * 760;
      }};
      const yPct = function (p) {{
        const cl = Math.min(1.0, Math.max(0.0, p));
        return 184 - cl * 132;
      }};

      const agrPoints = cal.sweep.map(function (pt) {{ return xConf(pt.conf).toFixed(1) + "," + yPct(pt.agreement).toFixed(1); }}).join(" ");
      const covPoints = cal.sweep.map(function (pt) {{ return xConf(pt.conf).toFixed(1) + "," + yPct(pt.coverage).toFixed(1); }}).join(" ");

      const yTarget = yPct(targetR);
      const xStar = xConf(cal.tStar);

      chartEl.innerHTML =
        '<svg viewBox="0 0 880 218" role="img" aria-label="' + T.w3_svg_aria + '" style="width:100%;height:auto;display:block;">' +
        '<rect x="2" y="2" width="876" height="214" rx="3" fill="var(--svg-subtle)" stroke="var(--svg-hairline)"/>' +
        '<rect x="68" y="13" width="14" height="4" fill="var(--svg-pass)"/>' +
        '<text x="88" y="19" font-size="12" fill="var(--svg-ink)">' + T.w3_leg_agr + '</text>' +
        '<rect x="280" y="13" width="14" height="4" fill="var(--svg-accent)"/>' +
        '<text x="300" y="19" font-size="12" fill="var(--svg-ink)">' + T.w3_leg_cov + '</text>' +
        '<line x1="68" y1="184" x2="828" y2="184" stroke="var(--svg-border)" stroke-width="1.4"/>' +
        '<line x1="68" y1="50" x2="68" y2="184" stroke="var(--svg-border)" stroke-width="1.4"/>' +
        '<text x="68" y="203" text-anchor="start" font-size="12" font-family="JetBrains Mono, monospace" fill="var(--svg-muted)">' + T.w3_x_high + '</text>' +
        '<text x="448" y="203" text-anchor="middle" font-size="12" font-family="JetBrains Mono, monospace" fill="var(--svg-muted)">conf=0.75</text>' +
        '<text x="828" y="203" text-anchor="end" font-size="12" font-family="JetBrains Mono, monospace" fill="var(--svg-muted)">' + T.w3_x_low + '</text>' +
        '<line x1="68" y1="' + yTarget.toFixed(1) + '" x2="828" y2="' + yTarget.toFixed(1) + '" stroke="var(--svg-fail)" stroke-width="1.6" stroke-dasharray="5,3"/>' +
        '<text x="824" y="' + (yTarget - 5).toFixed(1) + '" text-anchor="end" font-size="12" font-family="JetBrains Mono, monospace" font-weight="700" fill="var(--svg-fail)">' + T.w3_target_lbl + (targetR * 100).toFixed(1) + '%</text>' +
        (covPoints ? '<polyline fill="none" stroke="var(--svg-accent)" stroke-width="2.2" points="' + covPoints + '"/>' : '') +
        (agrPoints ? '<polyline fill="none" stroke="var(--svg-pass)" stroke-width="2.5" points="' + agrPoints + '"/>' : '') +
        (!cal.fallbackAllOracle
          ? ('<line x1="' + xStar.toFixed(1) + '" y1="42" x2="' + xStar.toFixed(1) + '" y2="184" stroke="var(--svg-accent)" stroke-width="2.2"/>' +
             '<circle cx="' + xStar.toFixed(1) + '" cy="' + yPct(cal.proxyAgreement).toFixed(1) + '" r="5" fill="var(--svg-pass)"/>' +
             '<circle cx="' + xStar.toFixed(1) + '" cy="' + yPct(cal.interceptionRate).toFixed(1) + '" r="5" fill="var(--svg-accent)"/>' +
             '<text x="' + Math.min(715, Math.max(72, xStar + 8)).toFixed(1) + '" y="38" font-size="12" font-family="JetBrains Mono, monospace" font-weight="700" fill="var(--svg-accent)">' + T.w3_cal_lbl + cal.tStar.toFixed(4) + '</text>')
          : '') +
        '</svg>';
    }}

    function clearW3Presets() {{
      document.querySelectorAll("[data-w3-preset]").forEach(function (b) {{ b.setAttribute("aria-pressed", "false"); }});
    }}

    [rEl, volEl].forEach(function (el) {{
      el.addEventListener("input", function () {{
        clearW3Presets();
        updateW3();
      }});
    }});

    document.querySelectorAll("[data-w3-preset]").forEach(function (btn) {{
      btn.addEventListener("click", function () {{
        clearW3Presets();
        btn.setAttribute("aria-pressed", "true");
        const p = btn.getAttribute("data-w3-preset");
        if (p === "standard") {{
          rEl.value = w3.target_r;
          volEl.value = w3.daily_volume;
        }} else if (p === "strict") {{
          rEl.value = 0.980;
          volEl.value = 10000;
        }} else if (p === "aggressive") {{
          rEl.value = 0.920;
          volEl.value = 50000;
        }}
        updateW3();
      }});
    }});

    updateW3();
  }})();
}})();
""".strip()
