# ConfigDrift IEEE Paper Review Report

**Date:** 2026-11-26  
**Manuscript:** [`paper/ConfigDrift_IEEE_Paper.tex`](paper/ConfigDrift_IEEE_Paper.tex) & [`paper/ConfigDrift_IEEE_Paper.pdf`](paper/ConfigDrift_IEEE_Paper.pdf)  
**Traceability:** [`paper/EVIDENCE_TRACEABILITY.md`](paper/EVIDENCE_TRACEABILITY.md)

---

## 1. Sections Completed
- **Title, Abstract, Index Terms** (with `[AUTHOR NAME]`, `[DEPARTMENT / INSTITUTION]`, `[EMAIL]` placeholders)
- **I. Introduction** (cloud-native multi-environment tension, research gap, 3 concrete contributions)
- **II. Background and Related Work** (IaC defects, Kubernetes configuration management, MSR & human validation, Table I comparison)
- **III. Research Questions and Hypotheses** (RQ1–RQ4, H1–H5, Table II RQ-to-method mapping)
- **IV. Research Methodology** (Operational definitions, 9 strict eligibility gates, UTC Git snapshot recovery, Helm/Kustomize normalization, deterministic UUID5 signatures, $L_0$–$L_3$ evidence ladder, maintenance mining, double-blind annotation, statistical modeling)
- **V. System Architecture and Implementation** (4-layer architecture, DuckDB/Parquet store, 11-view Streamlit workbench)
- **VI. Empirical Results** (Repository eligibility outcomes, prevalence, categories, 858-day persistence, maintenance linkage, exploratory GLM, survival analysis)
- **VII. Discussion** (Persistence vs. intentionality, unit-of-analysis discipline)
- **VIII. Threats to Validity** (Construct, internal, external, conclusion validity, reliability)
- **IX. Conclusion and Future Work** (Summary + concrete next empirical milestones)
- **References** (8 verified IEEE/ACM/JASA/EPM citations with DOIs)

---

## 2. Figures and Tables Generated

### Vector Figures (`paper/figures/`, each in `.svg` and `.pdf`)
1. `fig1_architecture` — ConfigDrift 4-layer system architecture
2. `fig2_methodology_workflow` — End-to-end empirical research methodology
3. `fig3_multi_env_example` — Illustrative multi-environment YAML comparison (explicitly labeled `[ILLUSTRATIVE EXAMPLE]`)
4. `fig4_historical_lifecycle` — Longitudinal divergence count across 23 recovered snapshots (Jul 2024–Nov 2026) with 6 missing months and Oct 2025 addition
5. `fig5_detection_pipeline` — Rendering, unit canonicalization, secret redaction, and AST diffing pipeline
6. `fig6_annotation_workflow` — Double-blind human annotation ($L_2$) and adjudication workflow
7. `fig7_eligibility_results` — 10-gate repository eligibility screening matrix across 3 candidates
8. `fig8_divergence_distribution` — Snapshot-level ($N=3{,}762$) vs. unique signature-level ($N=164$) category distribution
9. `fig9_maintenance_workflow` — Candidate maintenance mining, temporal linkage, and validation workflow

*Note on Fig. 10 (Dashboard Screenshot):* Deliberately omitted per policy ("Do not generate fake screenshots") because no captured browser screenshot file was present in the repository.

### Tables (`paper/tables/`)
1. `table1_related_work.tex` — Related work comparison vs. ConfigDrift
2. `table2_rq_mapping.tex` — RQ/Hypothesis-to-method mapping
3. `table3_eligibility.tex` — Repository eligibility screening outcomes
4. `table4_dataset.tex` — Verified `stefanprodan/podinfo` dataset characteristics
5. `table5_feasibility.tex` — Current estimability status of RQs and hypotheses

---

## 3. References Verified
All 8 bibliography entries in `paper/references.bib` were independently verified with authors, venue, year, and DOI:
1. Rahman, Mahdavi-Hezaveh, Williams (2019), *IST*, `10.1016/j.infsof.2018.12.004`
2. Rahman, Parnin, Williams (2019), *ICSE*, `10.1109/ICSE.2019.00033`
3. Rahman, Shamim, Bose, Pandita (2023), *ACM TOSEM*, `10.1145/3579639`
4. Zhang, Paul, d'Amorim, Rahman (2026), *IEEE TSE*, `10.1109/TSE.2026.3659785`
5. Xu et al. (2015), *ESEC/FSE*, `10.1145/2786805.2786852`
6. Yin et al. (2011), *SOSP*, `10.1145/2043556.2043572`
7. Cohen (1960), *EPM*, `10.1177/001316446002000104`
8. Kaplan & Meier (1958), *JASA*, `10.1080/01621459.1958.10501452`

---

## 4. Results Independently Reproduced
- Repository screening: 3 assessed, 1 eligible (`stefanprodan/podinfo`) via `data/processed/eligibility_assessment.csv`.
- Observation window: 23 monthly snapshots across 29 calendar months (858.11 UTC days, Jul 2024–Nov 2026, 6 missing months) via `snapshots.csv` and `rq1_descriptive.json`.
- Divergence collapse & persistence: 3,762 snapshot observations $\to$ 164 unique signatures; 163 persisted all 23 snapshots, 1 added (`redis.repository`), 0 resolved via `lifecycle.csv`.
- Heuristic ambiguity: 153/164 unique signatures (93.3%) at $L_1$, 11 at $L_0$.
- Linkage & maintenance: 44 candidate commits (35 episodes), 757 linked observations (156 high, 601 medium, 1 direct AST match) via `maintenance_events.csv` and `linkage.csv`.
- Exploratory Negative Binomial GLM ($N=21, K=1$): $\text{IRR}=0.6173, p=0.3909$ via `rq3_association.json`.
- Survival analysis ($N=164, E=0$): $S(t)=1.0$ via `rq4_survival.json`.
- Automated tests: **141/141 passing**.

---

## 5. Results Remaining Preliminary / Pending Human Input
- **RQ2 / $H_3$ (Intentionality & Cohen's $\kappa$):** 164-case worksheets for Reviewer A and Reviewer B are 0% completed.
- **Maintenance Validation:** 94-row blinded worksheet (`maintenance_validation_with_baseline.csv`) is 0% completed; precision/recall not yet measured.
- **RQ3 / $H_1, H_2, H_4$ (Confirmatory GLM):** Currently $K=1$ cluster; requires $\ge 8$ eligible repositories + $L_2$ labels.
- **RQ4 / $H_5$ (Survival Comparison):** Non-estimable due to $E=0$ resolution events and missing $L_2$ labels.

---

## 6. Methodological Limitations & Omitted Claims
- **Deliberately Omitted Claims:**
  - Did *not* claim persistence proves intentionality.
  - Did *not* claim $S(t)=1.0$ proves divergences are permanently unresolvable.
  - Did *not* claim ConfigDrift is the "first" or "only" configuration drift approach.
  - Did *not* report precision/recall for maintenance mining or Cohen's $\kappa$ for human annotation (both pending).
  - Did *not* include a fake dashboard screenshot for Figure 10.
- **Compilation Note:** `pdflatex` is not installed on the local machine; therefore, `paper/ConfigDrift_IEEE_Paper.pdf` was compiled from a two-column IEEE HTML/CSS mirror via headless Google Chrome (`paper/build_paper_pdf.py`), while `paper/ConfigDrift_IEEE_Paper.tex` and `paper/references.bib` are provided ready for standard `pdflatex`/`bibtex` compilation.

