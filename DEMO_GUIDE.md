# ConfigDrift — Live Demonstration Guide

**Version:** Final | **Date:** 2026-11-26  
**Dashboard URL:** `http://localhost:8501`  
**Launch Command:** `cd config-divergence-study && source .venv/bin/activate && streamlit run dashboard/app.py`

---

## Overview: What Makes ConfigDrift Novel

ConfigDrift is a **fully automated, longitudinal research platform** that answers a question practitioners care about but have never systematically measured:

> *Do Kubernetes configuration differences between environments — staging vs. production — stay there permanently, and are they linked to future maintenance problems?*

**What it does that no existing tool does:**
1. Recovers actual configuration states at every historical Git commit automatically — no manual snapshot collection
2. Computes a longitudinal divergence lifecycle — which differences appeared, persisted, or resolved over time
3. Provides explainable risk classifications for each difference (security, resource limits, scaling, networking)
4. Links divergence records temporally to maintenance commits using a time-window evidence model
5. Presents an interactive research exploration platform with four unique analytical lenses

**The empirical answer from Podinfo (exploratory):** 163 of 164 configuration divergences persisted unchanged across all 23 monthly snapshots — a flat survival curve. Zero were resolved. Maintenance association was not statistically significant in this single-repository case study.

---

## Recommended Presentation Order (5–7 minutes)

```
1. Research Overview tab          (60 sec)  — establish what the system did
2. Repository Explorer tab        (30 sec)  — show eligibility evidence
3. Drift Detective tab            (90 sec)  — most visually impressive feature
4. Time Machine tab               (60 sec)  — the longitudinal story
5. Impact Graph tab               (45 sec)  — structural relationships
6. Research Copilot tab           (60 sec)  — Q&A demo
7. Statistical Results tab        (30 sec)  — scientific honesty moment
```

---

## Tab-by-Tab Demonstration Script

---

### 1. 📊 Research Overview (60 seconds)

**What to show:**
- The 17-stage pipeline completion indicators (green badges per stage)
- Key metric cards: 3,762 divergences, 23 snapshots, 164 lifecycle signatures, 44 maintenance commits

**What to say:**
> "ConfigDrift ran a 17-stage automated research pipeline against the full 858-day Git history of `stefanprodan/podinfo` — a production-grade Kubernetes reference implementation. Every result you'll see was computed from actual Git commits, not synthetic data."

**Talking point:** Highlight the run timestamp and that the pipeline is fully reproducible with `python run_pipeline.py`.

---

### 2. 🏛️ Repository Explorer (30 seconds)

**What to show:**
- The 9-criterion eligibility table
- That `stefanprodan/podinfo` passes all 9 criteria
- The exclusion reasons for other candidates

**What to say:**
> "We applied strict eligibility criteria — not every Helm/Kustomize project qualifies. Podinfo was the one repository that passed all nine gates including minimum history length, multiple distinct environments, and active maintenance."

---

### 3. 🕵️ Drift Detective (90 seconds) ⭐ Primary Demo Feature

**Setup (before presenting):**
- Select run: `20261125T195415_924fed` from sidebar if not auto-selected
- Repository: `stefanprodan/podinfo` (auto-populated)
- Environment pair: select `production` + `staging`
- Snapshot: "All Snapshots"

**What to show:**
1. The five risk metric cards at the top (Critical / High / Medium / Low / Specialization)
2. Open the **first expander** — show side-by-side YAML values
3. Point to the Root Cause explanation, Potential Consequences, and Recommended Action sections
4. Scroll to show at least 3 different expanders with different risk levels

**What to say:**
> "This is the Configuration Drift Detective. For each configuration difference between production and staging, it performs rule-based explainable risk assessment. It tells you *what* differs, *why it matters operationally*, what *could go wrong*, and *what to do about it*. This is what a senior DevOps engineer would manually review — now automated."

**Key numbers to cite:**
- 1,150 production::staging differences across the observation window
- 1,150 development::production differences
- Risk breakdown shows majority are MEDIUM (structural config discrepancies) or OPERATIONAL_SPECIALIZATION (expected env-tier differences)

**Anticipated question:** *"Are all of these bugs?"*  
**Answer:** "No — OPERATIONAL_SPECIALIZATION means the difference is expected (e.g., different replica counts for production scale). The research question is distinguishing those from genuinely accidental discrepancies — that's what the human annotation protocol is designed to determine."

---

### 4. ⏳ Time Machine (60 seconds)

**Setup:**
- Baseline Snapshot (T₁): select the **first** in the list
- Comparison Snapshot (T₂): select the **last** in the list

**What to show:**
1. The five metric cards: T1=163, T2=164, Newly Introduced=1, Resolved=0, Persistent=163
2. Click the **Persistent** sub-tab and scroll through the 163 chronic records
3. Click the **Commit Timeline** sub-tab to show the 67-entry chronological record

**What to say:**
> "The Time Machine replays the full configuration history between any two snapshots. The result for Podinfo across its entire 858-day history: 163 divergences were there on day one and are still there today. One new divergence appeared. Zero were ever resolved. This is what chronic configuration drift looks like in a real production project."

**Key scientific note to mention:**
> "This flat survival curve — zero resolution events — means traditional survival analysis cannot estimate a resolution-time distribution. We document this transparently as a limitation rather than fabricating a result."

---

### 5. 🕸️ Impact Graph (45 seconds)

**Setup:**
- Keep "All Resources" selected or choose `podinfo` from the resource filter
- Adjust slider to 25 nodes if the graph looks cluttered

**What to show:**
1. Node count (66) and edge count (191) metrics
2. The SVG graph — point out color-coded node types
3. Click "Edge Types" expander to show the evidence taxonomy

**What to say:**
> "The Impact Graph shows the structural topology of configuration drift. Purple nodes are environment overlays, blue are Kubernetes resources, orange are divergence signatures, and green are correlated maintenance commits. Edges are labeled by relationship type — direct path match, resource overlap, or temporal association — so you can distinguish strong evidence from inferred relationships."

**Talking point:** "We deliberately avoid claiming edges represent causal relationships — they represent structural co-occurrence and temporal proximity within a defined window."

---

### 6. 🤖 Research Copilot (60 seconds)

**Demo sequence:**

1. Click **"📊 Categories"** button  
   *Expected answer:* Distribution of divergence categories — resource limits, security, replica scaling, metadata across 3,762 observations

2. Click **"⏳ Persistence"** button  
   *Expected answer:* 163/164 signatures persisted unchanged, S(t)=1.0, zero resolution events, 858-day observation window

3. Click **"⚠️ Causality & H1"** button  
   *Expected answer:* H1 not supported — GLM IRR=1.035, p=0.953, non-significant, single-repository limitation

4. Type: **"What are the methodological limitations?"**  
   *Expected answer:* Single-repository cluster, non-confirmatory, pending human annotation, zero resolution events

**What to say:**
> "The Research Copilot answers empirical questions directly from the pipeline's computed outputs. Notice what it *doesn't* do: it won't claim causation, won't fabricate annotation results, and explicitly surfaces the statistical boundaries of every answer. This is evidence-grounded AI assistance, not a chatbot."

**Key guardrail to demonstrate:** Ask "Is divergence causing maintenance problems?" — the Copilot will answer that the data shows an association test (IRR=1.035) that is not statistically significant, and explicitly state this cannot establish causation.

---

### 7. 📈 Statistical Results (30 seconds)

**What to show:**
- GLM regression output: IRR=1.035, p=0.953, 95% CI [0.326, 3.289]
- The survival analysis section showing S(t) = 1.0

**What to say:**
> "Scientific honesty is built into the platform. The GLM result is non-significant — we report that plainly. The survival curve is flat — we document that zero resolution events make it uninformative. Research software that can only report positive results is not trustworthy."

---

## Copilot Q&A Reference Card

Use these during the demo or Q&A period. All answers are grounded in actual Podinfo data.

| Question | Key Answer Points |
|----------|------------------|
| "Why do staging and production environments diverge?" | 1,150 divergences across env pair; security context, Redis persistence, PodSecurity differences; intentionality undetermined — pending L2 annotation |
| "What categories are most prevalent?" | Resource limits, security context, replica scaling, metadata; computed from 3,762 snapshot observations |
| "How long do divergences persist?" | 163/164 persisted all 23 snapshots; S(t)=1.0; median resolution time cannot be estimated with zero events |
| "Is divergence causally linked to bug fixes?" | H1 not supported: IRR=1.035, p=0.953; non-significant; correlation ≠ causation; single-repo limitation |
| "What are the main limitations?" | Single repository, K=1 cluster, non-confirmatory, pending human annotation, zero resolution events, 6 missing months |
| "What is the evidence taxonomy?" | L0=syntactic diff, L1=heuristic flag, L2=human label (pending), L3=maintenance corroboration |

---

## Important Empirical Findings to Highlight

| Finding | Value | Significance |
|---------|-------|-------------|
| Observation window | 858 days | Real longitudinal Git history |
| Monthly snapshots recovered | 23 of 29 calendar months | 6 months lacked qualifying commits |
| Total divergence observations | 3,762 | Across all snapshot × env-pair combinations |
| Unique divergence signatures | 164 | Distinct configuration paths that differ |
| Chronic persistence | 163/164 (99.4%) | Present in every snapshot |
| Resolution events | 0 | Zero configurations were synchronized |
| New introductions | 1 | One new divergence appeared across 858 days |
| Maintenance commits | 44 | Mined from Git log via keyword classification |
| Maintenance episodes | 35 | After deduplication |
| GLM IRR | 1.035 | Negligible effect size |
| GLM p-value | 0.953 | Non-significant |
| Human annotation | Pending | 164-case worksheets prepared |

---

## Scientific Distinctions to Maintain Throughout

> These are non-negotiable — do not let the demo imply otherwise:

- ✅ ConfigDrift is a **fully implemented and tested research platform**
- ✅ The empirical study is an **exploratory single-repository case study** (not confirmatory)
- ✅ **Human annotation is pending** — no Cohen's κ is available
- ✅ **Zero resolution events** — survival analysis is uninformative, not "shows long persistence"
- ✅ Maintenance linkage is **temporal association**, not causation
- ✅ One repository is **insufficient for confirmatory cross-repository inference**
- ✅ The 93.3% "ambiguous" heuristic rate reflects honest automated classification uncertainty

---

## Fallback Plan for Live Demo Failures

| Component | Failure | Fallback |
|-----------|---------|----------|
| Dashboard won't start | Port conflict or venv issue | Run `lsof -i :8501`, kill process; re-run `streamlit run dashboard/app.py --server.port 8502` |
| Tabs fail to load data | Wrong run selected in sidebar | Manually select run `20261125T195415_924fed` from the sidebar dropdown |
| Drift Detective shows 0 results | Wrong env pair selected | Ensure multiselect shows both `production` AND `staging` (not just one) |
| Time Machine shows wrong counts | Wrong snapshot order | Ensure T₁ is the first entry and T₂ is the last entry in both dropdowns |
| Impact Graph is blank | Filter too narrow | Reset resource filter to "All Resources", set slider to 25 |
| Copilot gives empty answer | Unknown query | Use preset buttons — they are tested and guaranteed to route correctly |
| Dashboard crashes entirely | Runtime exception | Show `RESEARCH_PAPER.md` and `SCIENTIFIC_CONSISTENCY_AUDIT.md` as paper artifacts |
| Network/browser issue | Can't reach localhost | Show screenshots prepared ahead of time (take them before the demo) |

---

## Pre-Demo Checklist

Run these before presenting:

```bash
# 1. Confirm tests pass
cd /Users/keerthiv.c/Desktop/config-divergence-study
.venv/bin/pytest tests/ -q           # expect: 141 passed

# 2. Launch dashboard
source .venv/bin/activate
streamlit run dashboard/app.py

# 3. Verify in browser
# Open http://localhost:8501
# Select run: 20261125T195415_924fed
# Tab 3: set env pair = production + staging
# Tab 4: set T1 = first snap, T2 = last snap
# Tab 6: click each preset button once to warm up

# 4. Have these files ready to show if needed
open RESEARCH_PAPER.md
open SCIENTIFIC_CONSISTENCY_AUDIT.md
```

---

## Technical Architecture (60-second explanation)

```
Git Repository (stefanprodan/podinfo)
         ↓  git log → checkout at each commit
   17-Stage Research Pipeline
         ↓
   ┌─────────────────────────────────────┐
   │  Snapshots (23 monthly checkpoints) │
   │  Divergences (3,762 observations)   │
   │  Maintenance Events (44 commits)    │
   │  Linkage (temporal association)     │
   │  Lifecycle (164 signatures)         │
   └─────────────────────────────────────┘
         ↓  DuckDB + CSV + Parquet
   Streamlit Dashboard (11 tabs)
         ├── 🕵️ Drift Detective   (rule-based explainable risk)
         ├── ⏳ Time Machine       (longitudinal evolution)
         ├── 🕸️ Impact Graph      (dependency network)
         └── 🤖 Research Copilot  (evidence-grounded Q&A)
```

---

*ConfigDrift — Empirical Research Platform for Cloud-Native Configuration Divergence Studies*  
*Workspace: `/Users/keerthiv.c/Desktop/config-divergence-study`*
