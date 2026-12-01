"""
Compile ConfigDrift_IEEE_Paper.pdf in authentic two-column IEEE conference format
using headless Google Chrome and embedded vector SVG figures.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

PAPER_DIR = Path(__file__).resolve().parent
FIG_DIR = PAPER_DIR / "figures"
HTML_PATH = PAPER_DIR / ".build_ieee_paper.html"
PDF_PATH = PAPER_DIR / "ConfigDrift_IEEE_Paper.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def _svg(name: str) -> str:
    p = FIG_DIR / f"{name}.svg"
    raw = p.read_text(encoding="utf-8")
    # Strip XML declaration if present so it embeds cleanly in HTML5
    if raw.lstrip().startswith("<?xml"):
        raw = raw.split("?>", 1)[1]
    return raw


HTML_TEMPLATE = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>ConfigDrift: IEEE Research Paper</title>
<style>
  @page {{
    size: letter;
    margin: 0.68in 0.62in 0.72in 0.62in;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Times New Roman", Times, Georgia, serif;
    font-size: 9.4pt;
    line-height: 1.32;
    color: #111827;
    margin: 0;
    padding: 0;
  }}
  .ieee-header {{
    text-align: center;
    margin-bottom: 14pt;
  }}
  .ieee-title {{
    font-size: 20pt;
    font-weight: 700;
    line-height: 1.15;
    margin: 0 0 10pt 0;
    color: #000000;
  }}
  .ieee-authors {{
    display: flex;
    justify-content: center;
    gap: 36pt;
    margin-bottom: 6pt;
    font-size: 9.5pt;
  }}
  .author-block .name {{ font-weight: 600; font-size: 10pt; }}
  .author-block .affil {{ font-style: italic; font-size: 8.8pt; color: #374151; }}
  .author-block .email {{ font-family: "Courier New", monospace; font-size: 8.2pt; color: #374151; }}

  .two-col {{
    column-count: 2;
    column-gap: 0.22in;
    text-align: justify;
  }}

  .abstract-box {{
    margin-bottom: 8pt;
  }}
  .abstract-title {{
    font-weight: 700;
    font-style: italic;
  }}
  .keywords-box {{
    margin-bottom: 10pt;
    font-size: 8.8pt;
  }}
  .keywords-title {{
    font-weight: 700;
    font-style: italic;
  }}

  h2.sec {{
    font-size: 10.2pt;
    font-weight: 700;
    text-transform: uppercase;
    text-align: center;
    letter-spacing: 0.03em;
    margin: 11pt 0 5pt 0;
    break-after: avoid;
  }}
  h3.subsec {{
    font-size: 9.5pt;
    font-weight: 700;
    font-style: italic;
    margin: 8pt 0 3pt 0;
    break-after: avoid;
  }}
  p {{
    margin: 0 0 5.5pt 0;
    text-indent: 1em;
  }}
  p.noindent {{
    text-indent: 0;
  }}
  ol, ul {{
    margin: 3pt 0 6pt 0;
    padding-left: 16pt;
  }}
  li {{
    margin-bottom: 2.5pt;
  }}
  code {{
    font-family: "Courier New", Courier, monospace;
    font-size: 8.3pt;
    background: #f3f4f6;
    padding: 0.5pt 2pt;
    border-radius: 2pt;
  }}

  /* Span-all figures and tables */
  .span-all {{
    column-span: all;
    margin: 8pt 0 10pt 0;
    break-inside: avoid;
  }}
  .fig-block {{
    margin: 7pt 0 9pt 0;
    text-align: center;
    break-inside: avoid;
  }}
  .fig-block svg, .span-all svg {{
    width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
  }}
  .fig-cap {{
    font-size: 8.2pt;
    text-align: left;
    margin-top: 3pt;
    color: #1f2937;
  }}

  /* IEEE Tables */
  .tbl-block {{
    margin: 7pt 0 9pt 0;
    break-inside: avoid;
  }}
  .tbl-cap {{
    font-size: 8.2pt;
    text-align: center;
    text-transform: uppercase;
    margin-bottom: 3pt;
    font-weight: 600;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.7pt;
    text-align: left;
    border-top: 1.3pt solid #000;
    border-bottom: 1.3pt solid #000;
  }}
  th {{
    border-bottom: 0.8pt solid #000;
    padding: 2.5pt 4pt;
    font-weight: 700;
    background: #f9fafb;
  }}
  td {{
    padding: 2.2pt 4pt;
    border-bottom: 0.3pt solid #e5e7eb;
    vertical-align: top;
  }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}

  .ref-list {{
    font-size: 8.1pt;
    line-height: 1.25;
    padding-left: 16pt;
    text-align: left;
  }}
  .ref-list li {{
    margin-bottom: 3.5pt;
  }}
</style>
</head>
<body>

<div class="ieee-header">
  <div class="ieee-title">ConfigDrift: A Longitudinal Empirical Study and Platform for Cross-Environment Configuration Divergence in Kubernetes Projects</div>
  <div class="ieee-authors">
    <div class="author-block">
      <div class="name">1st [AUTHOR NAME]</div>
      <div class="affil">[DEPARTMENT / INSTITUTION]</div>
      <div class="email">[EMAIL]</div>
    </div>
    <div class="author-block">
      <div class="name">2nd [AUTHOR NAME]</div>
      <div class="affil">[DEPARTMENT / INSTITUTION]</div>
      <div class="email">[EMAIL]</div>
    </div>
  </div>
</div>

<div class="two-col">

  <div class="abstract-box">
    <p class="noindent"><span class="abstract-title">Abstract—</span>Cloud-native applications deployed on Kubernetes routinely maintain separate configuration artifacts for development, staging, and production environments using Helm charts and Kustomize overlays. While some cross-environment differences reflect intentional operational specialization (e.g., production replica scaling or domain routing), others may represent accidental drift, forgotten overrides, or inconsistent security constraints. Existing static linters inspect individual manifests in isolation and cannot distinguish cross-environment variation from longitudinal configuration drift. We present <strong>ConfigDrift</strong>, a 17-stage reproducible empirical research pipeline and interactive analytical platform that recovers historical Kubernetes configuration states from Git commits, normalizes Helm and Kustomize resources into canonical Abstract Syntax Trees (ASTs), tracks unique divergence signatures over time, mines candidate maintenance commits, and separates syntactic variation (<i>L</i><sub>0</sub>) and automated heuristics (<i>L</i><sub>1</sub>) from double-blind human ground truth (<i>L</i><sub>2</sub>) and temporal maintenance corroboration (<i>L</i><sub>3</sub>). Applying strict nine-criterion repository eligibility screening to three initial open-source candidates yields one fully eligible longitudinal subject, <code>stefanprodan/podinfo</code>, across an 858-day window spanning 29 calendar months (23 recovered monthly snapshots, July 2024–November 2026). Across 3,762 snapshot-level divergence observations collapsing into 164 unique divergence signatures, 163 signatures (99.4%) persisted across all 23 snapshots with 1 addition and 0 resolutions. Automated heuristics classified 93.3% of unique signatures (153/164) as requiring contextual review, underscoring that temporal persistence alone does not prove developer intentionality. Exploratory Negative Binomial regression (<i>N</i>=21, <i>K</i>=1 cluster) detected no statistically significant association between raw divergence density and subsequent maintenance counts (IRR = 0.617, <i>p</i> = 0.391), and zero observed resolution events rendered Kaplan-Meier survival estimation (<i>S</i>(<i>t</i>)=1.0) uninformative.</p>
  </div>

  <div class="keywords-box">
    <span class="keywords-title">Index Terms—</span>Configuration Management, Kubernetes, Cloud-Native Applications, Software Maintenance, Empirical Software Engineering, Infrastructure as Code, Configuration Drift.
  </div>

  <h2 class="sec">I. Introduction</h2>
  <p class="noindent">Modern cloud-native software systems rely on declarative Infrastructure as Code (IaC) and orchestration platforms—principally Kubernetes—to manage complex microservice topologies across heterogeneous deployment environments. Development, staging, and production clusters typically share a common application base while diverging in environment-specific overlays or Helm <code>values.yaml</code> overrides. Managing these parallel configuration trees introduces a fundamental engineering tension: environment parity reduces deployment surprises, yet operational specialization (such as higher production replica counts, stricter <code>securityContext</code> constraints, or distinct ingress hostnames) requires controlled differences.</p>
  <p>Over successive software releases, cross-environment configuration differences accumulate. Some differences are deliberate architectural commitments; others arise unintentionally through copy-paste edits, partial rollbacks, or unsynchronized hotfixes—a phenomenon practitioners refer to as <i>configuration drift</i>. When left unmonitored, accidental divergence can mask production-only resource omissions, weaken security postures, or trigger corrective rework.</p>
  <p>Despite extensive empirical research on IaC defects [1], [2] and single-manifest Kubernetes misconfigurations [3], [4], prior work predominantly analyzes static snapshots of individual configuration files in isolation. Little empirical evidence exists regarding (1) how cross-environment configuration divergences evolve longitudinally across Git commit histories, (2) what proportion of persistent differences are intentional versus accidental, and (3) whether divergence density correlates with subsequent software maintenance activity.</p>
  <p>To address this gap, we introduce <strong>ConfigDrift</strong>, a reproducible empirical research pipeline and interactive workbench designed to study cross-environment configuration divergence in open-source Kubernetes repositories. Crucially, ConfigDrift enforces strict methodological boundaries: it never conflates syntactic differences with software defects, never treats automated heuristics as developer intent, and never presents observational associations as causal proof. This paper makes three contributions:</p>
  <ol>
    <li><strong>Operationalized Longitudinal Methodology:</strong> A formal distinction between configuration variation, syntactic divergence (<i>L</i><sub>0</sub>), heuristic indicators (<i>L</i><sub>1</sub>), double-blind human ground truth (<i>L</i><sub>2</sub>), and temporal maintenance corroboration (<i>L</i><sub>3</sub>).</li>
    <li><strong>Reproducible 17-Stage Pipeline &amp; Platform:</strong> An open-source system combining Git snapshot recovery, Helm/Kustomize normalization, deterministic UUID5 signature tracking, DuckDB/Parquet storage, and an 11-view Streamlit workbench (verified by 141 automated tests).</li>
    <li><strong>Exploratory Empirical Case Study:</strong> A verified longitudinal evaluation of <code>stefanprodan/podinfo</code> across 23 monthly snapshots (858 days), quantifying signature collapse (3,762 observations &rarr; 164 unique signatures), chronic persistence (163/164), heuristic ambiguity (93.3%), and transparent reporting of null/uninformative inferential outcomes (<i>K</i>=1 cluster, <i>E</i>=0 resolutions).</li>
  </ol>

  <h2 class="sec">II. Background and Related Work</h2>
  <h3 class="subsec">A. Configuration Errors and IaC Defects</h3>
  <p class="noindent">Foundational empirical studies established that configuration errors are a leading cause of production outages in commercial and open-source systems [6] and that over-designed configuration spaces ("too many knobs") overwhelm operators [5]. In the IaC domain, Rahman et al. [1] synthesized existing IaC research, highlighting tooling gaps in testing and verification, and later cataloged security smells in Puppet, Chef, and Ansible scripts [2].</p>

  <h3 class="subsec">B. Kubernetes Configuration Management</h3>
  <p class="noindent">Kubernetes configurations are commonly authored using template-based package managers (Helm) or template-free overlay engines (Kustomize). Recent empirical studies have investigated security misconfigurations in open-source Kubernetes manifests [3] and developed defect taxonomies across 2,260 Kubernetes configuration scripts [4]. However, as summarized in Table I, existing studies examine single-snapshot manifests without comparing parallel environment overlays over longitudinal Git histories.</p>

  <div class="span-all">
    <div class="tbl-block">
      <div class="tbl-cap">Table I. Comparison of Related Configuration and Kubernetes Studies vs. ConfigDrift</div>
      <table>
        <thead>
          <tr><th>Study</th><th>Target Artifact</th><th>Cross-Env Diff</th><th>Longitudinal</th><th>Intent / Classification</th><th>Maintenance Linkage</th></tr>
        </thead>
        <tbody>
          <tr><td>Yin et al. (2011) [6]</td><td>System configs</td><td>No</td><td>No</td><td>Post-hoc error taxonomy</td><td>Bug reports</td></tr>
          <tr><td>Xu et al. (2015) [5]</td><td>System knobs</td><td>No</td><td>No</td><td>Usage-based analysis</td><td>No</td></tr>
          <tr><td>Rahman et al. (2019) [2]</td><td>Puppet/Chef/Ansible</td><td>No</td><td>Partial</td><td>Security smells</td><td>Defect commits</td></tr>
          <tr><td>Rahman et al. (2023) [3]</td><td>K8s manifests</td><td>No</td><td>No</td><td>Security rules (SLI-KUBE)</td><td>No</td></tr>
          <tr><td>Zhang et al. (2026) [4]</td><td>K8s scripts</td><td>No</td><td>No</td><td>15-category defect taxonomy</td><td>Bug commits</td></tr>
          <tr><td><strong>ConfigDrift (This Work)</strong></td><td><strong>Helm &amp; Kustomize</strong></td><td><strong>Yes (AST)</strong></td><td><strong>Yes (23 mos.)</strong></td><td><strong>L0–L3 Evidence Protocol</strong></td><td><strong>Temporal + AST</strong></td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <h3 class="subsec">C. Empirical Maintenance and Human Validation</h3>
  <p class="noindent">Mining Software Repositories studies frequently link static code properties to subsequent bug-fix commits. Yet keyword-based commit classification is susceptible to false positives without manual validation. ConfigDrift adopts Cohen's &kappa; [7] for double-blind inter-rater reliability and Kaplan-Meier survival estimation [8] for right-censored divergence lifecycles.</p>

  <h2 class="sec">III. Research Questions and Hypotheses</h2>
  <p class="noindent">ConfigDrift investigates four research questions (RQ1–RQ4) and five formal hypotheses (H1–H5), mapped to units of observation and analytical methods in Table II:</p>
  <ul>
    <li><strong>RQ1 (Prevalence &amp; Typology):</strong> How prevalent is configuration divergence across environments in open-source Kubernetes projects, and what categories diverge most frequently? (<i>H</i><sub>1</sub>: higher divergence density &rarr; higher maintenance frequency; <i>H</i><sub>2</sub>: resource/scaling divergences dominate.)</li>
    <li><strong>RQ2 (Intentional vs. Accidental):</strong> What proportion of observed cross-environment divergences represent intentional adaptations versus potentially accidental discrepancies? (<i>H</i><sub>3</sub>: independent reviewers achieve &kappa; &ge; 0.60.)</li>
    <li><strong>RQ3 (Maintenance Association):</strong> Is configuration divergence associated with an increased frequency of subsequent configuration maintenance events? (<i>H</i><sub>4</sub>: dev–prod divergence exhibits higher accidental rates than staging–prod.)</li>
    <li><strong>RQ4 (Survival &amp; Lifecycle):</strong> How long do configuration divergences persist across monthly snapshots before resolution or modification? (<i>H</i><sub>5</sub>: accidental divergences exhibit shorter survival times than intentional divergences.)</li>
  </ul>

  <div class="tbl-block">
    <div class="tbl-cap">Table II. Research Questions, Units, and Planned Methods</div>
    <table>
      <thead>
        <tr><th>RQ / Hyp.</th><th>Observation Unit</th><th>Required Evidence</th><th>Planned Method</th></tr>
      </thead>
      <tbody>
        <tr><td>RQ1 (H1, H2)</td><td>Snapshot obs. / Sig.</td><td>L0 AST diffs</td><td>Descr., Bootstrap CI</td></tr>
        <tr><td>RQ2 (H3)</td><td>Unique sig. (N=164)</td><td>L2 dual labels</td><td>Cohen's &kappa;, Adjudic.</td></tr>
        <tr><td>RQ3 (H4)</td><td>Snapshot panel (N=21)</td><td>L2 + Maint.</td><td>NB-GLM + offset</td></tr>
        <tr><td>RQ4 (H5)</td><td>Signature lifecycle</td><td>L2 + Resolutions</td><td>Kaplan-Meier, Cox</td></tr>
      </tbody>
    </table>
  </div>

  <h2 class="sec">IV. Research Methodology</h2>
  <h3 class="subsec">A. Research Design and Operational Definitions</h3>
  <p class="noindent">ConfigDrift employs a longitudinal, repository-based observational design (Fig. 1). We distinguish: (i) <i>configuration variation</i> (any syntactic difference across environments), (ii) <i>configuration divergence</i> (<i>L</i><sub>0</sub> AST difference on a comparable resource path), (iii) <i>intentional divergence</i> (deliberate environment-tier adaptation confirmed via <i>L</i><sub>2</sub> review), (iv) <i>potentially accidental divergence</i> (flagged by <i>L</i><sub>1</sub> heuristics), and (v) <i>confirmed accidental divergence</i> (<i>L</i><sub>2</sub>-adjudicated error or <i>L</i><sub>3</sub> corroborated fix).</p>

  <div class="fig-block">
    {_svg("fig2_methodology_workflow")}
    <div class="fig-cap"><strong>Fig. 1.</strong> End-to-end ConfigDrift empirical research methodology from repository screening to statistical synthesis.</div>
  </div>

  <h3 class="subsec">B. Repository Selection (Nine Strict Criteria)</h3>
  <p class="noindent">Candidate repositories are screened against strict non-negotiable gates without short-circuiting: <code>not_fork</code>, <code>not_archived</code>, <code>not_template_or_tutorial</code>, <code>min_stars</code> (&ge; 5), <code>has_k8s_config</code> (Helm/Kustomize), <code>min_environments</code> (&ge; 2), <code>min_contributors</code> (&ge; 3), <code>min_config_commits</code> (&ge; 50), <code>min_history_days</code> (&ge; 365 post-multi-env), and <code>min_follow_up_days</code> (&ge; 90).</p>

  <h3 class="subsec">C. Historical Data Collection and Extraction</h3>
  <p class="noindent">Git commit logs are normalized to UTC timestamps, recovering one anchor commit per calendar month. Helm charts and Kustomize overlays are rendered (with graceful YAML AST fallback when external CLI binaries are absent), unit-canonicalized (e.g., <code>1000m</code> &rarr; <code>1.0</code>, <code>1Gi</code> &rarr; 1073741824), and secret-redacted before pairwise environment comparison (Fig. 2).</p>

  <div class="fig-block">
    {_svg("fig5_detection_pipeline")}
    <div class="fig-cap"><strong>Fig. 2.</strong> Configuration rendering, unit canonicalization, secret redaction, and AST divergence detection pipeline.</div>
  </div>

  <h3 class="subsec">D. Divergence Signatures, Taxonomy, and Heuristics</h3>
  <p class="noindent">Each detected difference is assigned a deterministic UUID5 signature keyed by (<code>config_path</code>, <code>env_pair</code>, <code>resource_kind</code>, <code>resource_name</code>). Syntactic categories (<code>security</code>, <code>persistence</code>, <code>replica_scaling</code>, <code>resource_limits</code>, <code>feature_flag</code>, <code>image_version</code>, <code>unknown</code>) are kept strictly separate from <i>L</i><sub>1</sub> heuristic flags.</p>

  <h3 class="subsec">E. Maintenance Mining, Human Annotation, and Statistics</h3>
  <p class="noindent">Candidate maintenance commits are mined via word-boundary regexes and configuration file-path filters, then grouped into episodes and temporally linked to prior snapshots (Fig. 3). Double-blind human annotation (<i>L</i><sub>2</sub>) exports 164-case worksheets for two independent reviewers (Fig. 4) to compute Cohen's &kappa; [7]. Statistical analysis combines bootstrap 95% confidence intervals, Negative Binomial GLMs with log(exposure_days / window_days) offsets, and Kaplan-Meier survival curves [8].</p>

  <div class="fig-block">
    {_svg("fig9_maintenance_workflow")}
    <div class="fig-cap"><strong>Fig. 3.</strong> Candidate maintenance event detection, temporal linkage, and validation pipeline.</div>
  </div>

  <div class="fig-block">
    {_svg("fig6_annotation_workflow")}
    <div class="fig-cap"><strong>Fig. 4.</strong> Double-blind human annotation (<i>L</i><sub>2</sub>) and adjudication workflow.</div>
  </div>

  <h2 class="sec">V. System Architecture and Implementation</h2>
  <p class="noindent">ConfigDrift is organized into a four-layer modular Python architecture (Fig. 5): (1) discovery and Git snapshot recovery, (2) Helm/Kustomize rendering and canonical AST diffing, (3) <i>L</i><sub>0</sub>–<i>L</i><sub>3</sub> classification and maintenance linkage, and (4) DuckDB/Parquet analytical storage feeding a statistical engine and an 11-view Streamlit workbench (including <i>Drift Detective</i>, <i>Time Machine</i>, <i>Impact Graph</i>, and an evidence-grounded <i>Research Copilot</i>). Fig. 6 illustrates a representative multi-environment configuration comparison.</p>

  <div class="span-all">
    <div class="fig-block">
      {_svg("fig1_architecture")}
      <div class="fig-cap"><strong>Fig. 5.</strong> Layered architecture of the ConfigDrift 17-stage pipeline, DuckDB/Parquet store, and interactive analytical workbench.</div>
    </div>
  </div>

  <div class="fig-block">
    {_svg("fig3_multi_env_example")}
    <div class="fig-cap"><strong>Fig. 6.</strong> Illustrative multi-environment YAML comparison across development, staging, and production (for conceptual illustration only).</div>
  </div>

  <h2 class="sec">VI. Empirical Results</h2>
  <h3 class="subsec">A. Repository Eligibility Outcomes</h3>
  <p class="noindent">As shown in Table III and Fig. 7, only <code>stefanprodan/podinfo</code> satisfied all screening gates (3 environments, 94 configuration commits, 771 post-multi-env history days). Both <code>argoproj/argocd-example-apps</code> and <code>GoogleCloudPlatform/microservices-demo</code> were excluded for matching tutorial/example criteria and lacking &ge; 2 distinct deployment environments.</p>

  <div class="tbl-block">
    <div class="tbl-cap">Table III. Repository Eligibility Screening Outcomes</div>
    <table style="table-layout:fixed;">
      <thead>
        <tr><th style="width:46%;">Repository</th><th class="num" style="width:11%;">Envs</th><th class="num" style="width:14%;">Commits</th><th class="num" style="width:12%;">Hist.</th><th style="width:17%;">Outcome</th></tr>
      </thead>
      <tbody>
        <tr><td style="word-break:break-word;"><code>stefanprodan/podinfo</code></td><td class="num">3</td><td class="num">94</td><td class="num">771d</td><td><strong>Eligible</strong></td></tr>
        <tr><td style="word-break:break-word;"><code>argoproj/argocd-example-apps</code></td><td class="num">1</td><td class="num">45</td><td class="num">0d</td><td>Excluded</td></tr>
        <tr><td style="word-break:break-word;"><code>GoogleCloudPlatform/microservices-demo</code></td><td class="num">0</td><td class="num">54</td><td class="num">0d</td><td>Excluded</td></tr>
      </tbody>
    </table>
  </div>

  <div class="fig-block">
    {_svg("fig7_eligibility_results")}
    <div class="fig-cap"><strong>Fig. 7.</strong> Repository eligibility screening matrix across all 10 evaluated criteria.</div>
  </div>

  <h3 class="subsec">B. Prevalence, Categories, and Persistence</h3>
  <p class="noindent">Table IV summarizes the verified <code>podinfo</code> dataset across 23 recovered monthly snapshots (spanning 858.11 days across 29 calendar months, July 2024–November 2026; 6 months lacked qualifying commits). The 3,762 snapshot-level observations collapse into exactly 164 unique divergence signatures. Fig. 8 contrasts snapshot-level and signature-level distributions: <code>unknown</code> structural paths dominate (81.3% snapshot / 81.1% unique), followed by <code>security</code> (9.2% / 9.1%) and <code>persistence</code> (3.7% / 3.7%).</p>

  <div class="tbl-block">
    <div class="tbl-cap">Table IV. Empirical Dataset Characteristics (stefanprodan/podinfo)</div>
    <table>
      <thead>
        <tr><th>Dimension</th><th class="num">Verified Value</th></tr>
      </thead>
      <tbody>
        <tr><td>Observation window (UTC)</td><td class="num">2024-07-12 to 2026-11-17 (858.11 d)</td></tr>
        <tr><td>Recovered monthly snapshots</td><td class="num">23 of 29 months (6 missing)</td></tr>
        <tr><td>Snapshot-level divergence observations</td><td class="num">3,762</td></tr>
        <tr><td>Unique divergence signatures</td><td class="num">164</td></tr>
        <tr><td>Persistent signatures (all 23 snapshots)</td><td class="num">163 (99.4%)</td></tr>
        <tr><td>Introduced / resolved signatures</td><td class="num">1 introduced / 0 resolved</td></tr>
        <tr><td>Heuristic levels (L0 / L1 unique)</td><td class="num">11 (6.7%) / 153 (93.3%)</td></tr>
        <tr><td>Candidate maintenance commits (episodes)</td><td class="num">44 (35 episodes)</td></tr>
        <tr><td>Linked divergence observations</td><td class="num">757 (156 high, 601 medium)</td></tr>
        <tr><td>Human worksheets (Rev. A / B)</td><td class="num">164 rows each (0% completed)</td></tr>
        <tr><td>Automated test suite</td><td class="num">141 passing tests</td></tr>
      </tbody>
    </table>
  </div>

  <div class="fig-block">
    {_svg("fig8_divergence_distribution")}
    <div class="fig-cap"><strong>Fig. 8.</strong> Divergence category distribution at snapshot level (<i>N</i>=3,762) vs. unique signature level (<i>N</i>=164).</div>
  </div>

  <p>Longitudinal tracking (Fig. 9) reveals extreme temporal stability: 163 of 164 signatures (99.4%) persisted across all 23 snapshots, 1 signature (<code>redis.repository</code>) was introduced in October 2025, and 0 signatures were resolved. Under <i>L</i><sub>1</sub> heuristics, 153 of 164 unique signatures (93.3%) triggered contextual/ambiguous flags while 11 remained <i>L</i><sub>0</sub>-only.</p>

  <div class="fig-block">
    {_svg("fig4_historical_lifecycle")}
    <div class="fig-cap"><strong>Fig. 9.</strong> Longitudinal divergence count across 23 recovered snapshots (July 2024–November 2026), highlighting 6 missing calendar months and the October 2025 addition.</div>
  </div>

  <h3 class="subsec">C. Maintenance Linkage, Annotation, and Statistical Models</h3>
  <p class="noindent">Maintenance mining identified 44 candidate commits grouped into 35 episodes (39 routine, 2 corrective fix, 2 unrelated, 1 resource tune). Temporal linkage matched 757 of 3,762 divergence observations (156 high-confidence resource overlaps, 601 medium-confidence file overlaps, including 1 direct AST path collision on <code>redis.repository</code>). Both 164-case reviewer worksheets and the 94-row maintenance validation worksheet remain pending external human review (0 completed labels; &kappa; not yet computable).</p>
  <p>Exploratory Negative Binomial regression on the filtered panel (<i>N</i>=21, &ge; 30d follow-up, <i>K</i>=1 cluster) yielded &beta; = &minus;0.4824 (SE = 0.5623, IRR = 0.6173, <i>p</i> = 0.3909, 95% CI [0.205, 1.858]), providing no statistically significant evidence for <i>H</i><sub>1</sub>. Because zero resolution events occurred (<i>E</i>=0), the Kaplan-Meier survival function remained constant at <i>S</i>(<i>t</i>) = 1.0, rendering <i>H</i><sub>5</sub> non-estimable (Table V).</p>

  <div class="tbl-block">
    <div class="tbl-cap">Table V. Current Estimability Status of RQs and Hypotheses</div>
    <table>
      <thead>
        <tr><th>Item</th><th>Current Status</th><th>Gating Requirement</th></tr>
      </thead>
      <tbody>
        <tr><td>RQ1 (Prevalence/Typology)</td><td><strong>Estimated (Desc.)</strong></td><td>Multi-repo cohort for gen.</td></tr>
        <tr><td>RQ2 / H3 (Intent &amp; &kappa;)</td><td><strong>Pending</strong></td><td>Dual human labeling (L2)</td></tr>
        <tr><td>RQ3 / H1, H2, H4 (GLM)</td><td><strong>Exploratory (K=1)</strong></td><td>&ge; 8 repo clusters + L2</td></tr>
        <tr><td>RQ4 / H5 (Survival)</td><td><strong>Not Estimable (E=0)</strong></td><td>Resolution events + L2</td></tr>
      </tbody>
    </table>
  </div>

  <h2 class="sec">VII. Discussion</h2>
  <p class="noindent">Our empirical findings highlight two central methodological insights. First, <strong>persistence does not equal intentionality</strong>: while 99.4% of <code>podinfo</code> divergences persisted across 23 months, 93.3% remain ambiguous under static heuristics. Long-lived differences may reflect deliberate architecture or forgotten configuration debt; only <i>L</i><sub>2</sub> human ground truth can separate the two. Second, <strong>unit-of-analysis discipline is essential</strong>: naive aggregation of 3,762 repeated snapshot observations inflates sample counts by 22.9&times; relative to the 164 underlying signatures.</p>

  <h2 class="sec">VIII. Threats to Validity</h2>
  <p class="noindent"><strong>Construct Validity:</strong> <i>L</i><sub>1</sub> heuristics and keyword-based maintenance mining are noisy proxies; <i>L</i><sub>3</sub> temporal corroboration is strictly excluded from regression predictors to prevent leakage. <strong>Internal Validity:</strong> Single-cluster longitudinal autocorrelation (<i>K</i>=1) prevents eliminating confounding by release cadence. <strong>External Validity:</strong> Findings from one mature Go/Kubernetes project (<code>podinfo</code>) do not generalize to all cloud-native ecosystems. <strong>Conclusion Validity:</strong> Non-significant GLM results (<i>p</i>=0.391) and flat survival curves (<i>E</i>=0) reflect low statistical power and absence of resolution events rather than proof of no effect. <strong>Reliability:</strong> Deterministic UUID5 IDs, UTC commit timestamps, and 141 automated tests support exact computational reproducibility.</p>

  <h2 class="sec">IX. Conclusion and Future Work</h2>
  <p class="noindent">We presented ConfigDrift, a reproducible research pipeline and interactive workbench for longitudinal cross-environment configuration divergence analysis in Kubernetes. Applied to <code>stefanprodan/podinfo</code> over 858 days, ConfigDrift demonstrates that configuration divergences collapse to 164 persistent signatures (163 chronic, 1 added, 0 resolved) while exposing the limits of heuristic intent inference and single-cluster statistical power. Future work will execute double-blind human annotation (<i>L</i><sub>2</sub>), complete manual validation of the 94-commit maintenance worksheet, and expand the repository cohort to &ge; 8 eligible clusters for confirmatory multi-cluster modeling.</p>

  <h2 class="sec">References</h2>
  <ol class="ref-list">
    <li>A. Rahman, R. Mahdavi-Hezaveh, and L. Williams, "A systematic mapping study of infrastructure as code research," <i>Information and Software Technology</i>, vol. 108, pp. 65–77, 2019, doi: 10.1016/j.infsof.2018.12.004.</li>
    <li>A. Rahman, C. Parnin, and L. Williams, "The seven sins: Security smells in infrastructure as code scripts," in <i>Proc. 41st Int. Conf. Softw. Eng. (ICSE)</i>, IEEE, 2019, pp. 164–175, doi: 10.1109/ICSE.2019.00033.</li>
    <li>A. Rahman, S. I. Shamim, D. B. Bose, and R. Pandita, "Security misconfigurations in open source Kubernetes manifests: An empirical study," <i>ACM Trans. Softw. Eng. Methodol.</i>, vol. 32, no. 4, Art. 99, 2023, doi: 10.1145/3579639.</li>
    <li>Y. Zhang, U. Paul, M. d'Amorim, and A. Rahman, "Configuration defects in Kubernetes," <i>IEEE Trans. Softw. Eng.</i>, vol. 52, pp. 1125–1144, 2026, doi: 10.1109/TSE.2026.3659785.</li>
    <li>T. Xu, L. Jin, X. Fan, Y. Zhou, S. Pasupathy, and R. Talwadker, "Hey, you have given me too many knobs!: Understanding and dealing with over-designed configuration in system software," in <i>Proc. 10th Joint Meeting Found. Softw. Eng. (ESEC/FSE)</i>, ACM, 2015, pp. 307–319, doi: 10.1145/2786805.2786852.</li>
    <li>Z. Yin, X. Ma, J. Zheng, Y. Zhou, L. N. Bairavasundaram, and S. Pasupathy, "An empirical study on configuration errors in commercial and open source systems," in <i>Proc. 23rd ACM Symp. Operating Syst. Principles (SOSP)</i>, ACM, 2011, pp. 159–172, doi: 10.1145/2043556.2043572.</li>
    <li>J. Cohen, "A coefficient of agreement for nominal scales," <i>Educational and Psychological Measurement</i>, vol. 20, no. 1, pp. 37–46, 1960, doi: 10.1177/001316446002000104.</li>
    <li>E. L. Kaplan and P. Meier, "Nonparametric estimation from incomplete observations," <i>J. Amer. Statist. Assoc.</i>, vol. 53, no. 282, pp. 457–481, 1958, doi: 10.1080/01621459.1958.10501452.</li>
  </ol>

</div>
</body>
</html>
"""


def main() -> None:
    HTML_PATH.write_text(HTML_TEMPLATE, encoding="utf-8")
    subprocess.run(
        [
            CHROME,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={PDF_PATH}",
            HTML_PATH.as_uri(),
        ],
        check=True,
    )
    print(f"Built PDF: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
