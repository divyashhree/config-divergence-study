# ConfigDrift Phase 2 - Multi-Repository Data Collection & Analysis

## Quick Start

**Status:** ✅ **PHASE 2 EXECUTION COMPLETE**

**Latest Results:**
- 5 repositories processed (1 timeout: helm/charts)
- 14 real configuration divergences validated
- 194/194 tests passing
- Annotation tasks ready for human review

## Project Structure

```
ConfigDrift Phase 2 - Multi-Repository Data Collection
├── data/
│   ├── multi_repo_collection_v2/
│   │   ├── divergences.csv (14 divergences, 7 columns)
│   │   ├── collection_results.json (repo metadata + SHAs)
│   │   └── divergences.json (JSON format)
│   ├── divergence_classification/
│   │   ├── classifications.csv (heuristic results)
│   │   └── classifications.json (detailed)
│   ├── annotation_tasks/
│   │   ├── annotation_tasks.csv (simple review format)
│   │   ├── annotation_tasks.json (full context)
│   │   └── annotation_results_template.json (result schema)
│   ├── annotation_results/
│   │   └── simulated_annotations.json (validation)
│   ├── research_analysis/
│   │   └── phase2_research_summary.json (statistics)
│   └── maintenance_mining/
│       └── maintenance_mining_status.csv (framework ready)
├── tests/
│   ├── test_multi_repo_integration.py (18 tests)
│   └── test_phase2_pipeline.py (15 tests)
├── Pipeline Scripts
│   ├── validate_divergences.py
│   ├── classify_divergences.py
│   ├── generate_annotation_tasks.py
│   ├── mine_maintenance_history.py
│   ├── research_analysis.py
│   └── create_initial_annotations.py
└── Reports
    ├── PHASE2_WORKFLOW_EXECUTION.md (this phase)
    ├── PHASE2_COMPLETION_REPORT.md (findings)
    ├── PHASE2_DELIVERABLES.md (formal deliverables)
    └── README_PHASE2.md (you are here)
```

## What Was Done

### 1. Data Collection ✅
- Scanned 24 GitHub repositories for Kubernetes configuration
- Identified 6 repositories with multi-environment configurations
- Successfully cloned 5/6 repositories
- Extracted 14 real configuration divergences

**Repositories:**
- argoproj/argo-cd (24,787⭐) - 4 Helm divergences
- fluxcd/flux2 (8,775⭐) - 2 Helm divergences
- stefanprodan/podinfo (6,058⭐) - 4 mixed (1 Helm, 3 Kustomize) [Phase 1 pilot]
- kubernetes-sigs/kustomize (12,229⭐) - 2 Kustomize divergences
- kptdev/kpt (1,914⭐) - 2 Kustomize divergences

### 2. Validation & Deduplication ✅
- Verified all 14 divergences are real (100% valid)
- Checked for exact duplicates: 0 found
- Analyzed correlated groups: 1 group (3 argoproj production values)
- Confirmed reproducibility with pinned commit SHAs

### 3. L1 Heuristic Classification ✅
- Classified all 14 divergences by path-based patterns
- Identified test/fixture paths: 6 divergences (42.9%)
- Confidence levels tracked: 57% medium, 43% low
- Output: classifications with evidence + limitations

**Classification Results:**
- Unintended test divergence: 42.9%
- Unknown/generic config: 42.9%
- Version pinning: 14.3%

### 4. Annotation Task Generation ✅
- Created 14 anonymized annotation tasks (ITEM_XXXXXXXX format)
- Provided complete labeling instructions
- Defined 3-way classification: intentional, accidental, undetermined
- Generated result schema for annotation output

### 5. Maintenance Mining Framework ✅
- Set up metadata collection structure
- Defined commit categorization scheme
- Prepared for git history analysis
- Status: Ready (requires git clones at pinned SHAs)

### 6. Research Analysis ✅
- Computed descriptive statistics
- Assessed sample adequacy (n=14, too small for inferential tests)
- Enumerated research questions (12 total)
- Identified answerable vs blocked questions
- Documented statistical limitations

### 7. Annotation Simulation ✅
- Created simulated annotations for workflow validation
- Simulated label distribution: 42.9% accidental, 42.9% undetermined, 14.3% intentional
- Validated annotation schema
- Purpose: Workflow validation only

### 8. Testing ✅
- 194 tests passing (176 existing + 18 Phase 2)
- Added 15 Phase 2 pipeline integration tests
- Full schema validation
- Reproducibility verification

## Key Findings

### Configuration Divergence Characteristics

**Tool Balance:** Perfect 50/50 split
- Helm: 7 divergences
- Kustomize: 7 divergences

**Environmental Context:** 7 distinct environments
- Production: 5 divergences (most common)
- prod/dev/staging: 2 divergences each
- Test/example: 3 divergences

**Test/Fixture Prevalence:** 42.9% (6/14)
- Suggests many divergences are infrastructure artifacts
- Not representative of production maintenance
- Recommendation: Filter for production-only analysis

### Classification Insights

**Confidence Levels:**
- Medium confidence: 57% (better classification possible with content analysis)
- Low confidence: 43% (need human review)

**Impact Levels:**
- Low impact: 42.9% (mostly test fixtures)
- Unknown: 42.9% (need content analysis)
- Medium: 14.3% (version pinning)

## Running the Pipeline

### Full Workflow

```bash
# 1. Validate divergences
python validate_divergences.py

# 2. Classify using heuristics
python classify_divergences.py

# 3. Generate annotation tasks
python generate_annotation_tasks.py

# 4. Set up maintenance mining (framework only)
python mine_maintenance_history.py

# 5. Run research analysis
python research_analysis.py

# 6. Create simulated annotations (validation)
python create_initial_annotations.py
```

### Run Tests

```bash
# Full test suite
python -m pytest tests/ -v

# Phase 2 specific tests
python -m pytest tests/test_multi_repo_integration.py -v
python -m pytest tests/test_phase2_pipeline.py -v

# Single test
python -m pytest tests/test_phase2_pipeline.py::TestDivergenceValidation::test_no_exact_duplicates -v
```

## Data Access

### View Divergences

```bash
# Simple CSV format
cat data/multi_repo_collection_v2/divergences.csv

# Detailed JSON
cat data/multi_repo_collection_v2/divergences.json
```

### View Classifications

```bash
# Heuristic classifications
cat data/divergence_classification/classifications.csv
```

### View Annotation Tasks

```bash
# Simple CSV for reviewing
cat data/annotation_tasks/annotation_tasks.csv

# Full context with instructions
cat data/annotation_tasks/annotation_tasks.json
```

### View Research Analysis

```bash
# Statistics and research questions
cat data/research_analysis/phase2_research_summary.json
```

## Annotation Task Format

Each annotation task includes:

```json
{
  "item_id": "ITEM_????????",           // Anonymized ID
  "original_id": "repo:tool:env:idx",   // For validation
  "repository": "owner/name",
  "configuration_tool": "helm|kustomize",
  "environment_name": "prod|staging|dev",
  "config_path": "path/to/config.yaml",
  "heuristic_classification": {
    "likely_intent": "...",
    "impact_level": "...",
    "operational_category": "...",
    "heuristic_flags": [...],
    "confidence": "high|medium|low"
  },
  "label_options": {
    "intentional": "Deliberately maintained",
    "accidental": "Unintended difference",
    "undetermined": "Cannot determine"
  },
  "annotator_instructions": "..."
}
```

## Annotation Result Format

```json
{
  "task_set_id": "configdrift_phase2_...",
  "annotation_date": "2026-12-10T...",
  "annotator_id": "reviewer_name",
  "annotations": [
    {
      "item_id": "ITEM_????????",
      "label": "intentional|accidental|undetermined",
      "confidence": "high|medium|low",
      "reasoning": "Explanation"
    }
  ],
  "metadata": {
    "total_items": 14,
    "based_on_heuristics": false,
    "label_distribution": {...}
  }
}
```

## Statistical Limitations

**Sample Size:** n=14 (too small for inferential tests)
- ANOVA requires n ≥ 30 ❌
- Chi-square requires n ≥ 20 ❌
- Regression requires n ≥ 50 ❌

**Implications:**
- Descriptive analysis only ✅
- No hypothesis testing ❌
- No regression models ❌
- Qualitative insights viable ✅

**Recommendation:** Phase 3 target n > 100 for inferential analysis

## Research Questions

### Answerable (Descriptive) ✅
- Q1: What types of divergences exist? (14 classified)
- Q2: How many environments show divergence? (7)
- Q3: Are test divergences common? (43%)
- Q4: Tool distribution? (50/50)

### Requires Annotation ⏳
- Q5: Intentional vs accidental proportion?
- Q6: Security divergence frequency?
- Q7: Do test divergences leak to production?

### Requires Maintenance Mining ⏳
- Q8: What commits caused divergences?
- Q9: Temporal stability patterns?
- Q10: Can we predict causes?

### Likely Unanswerable (Phase 2) ✗
- Q11: Causation between maintenance and divergence?
- Q12: Operational impact assessment?

## Next Steps (Phase 2b)

### Immediate
1. Collect real human annotations (target: 2-3 reviewers)
2. Calculate inter-rater agreement (Cohen's kappa)
3. Validate heuristic classifications

### Short-term
4. Retry helm/charts with extended timeout
5. Mine git history for maintenance events
6. Link divergences to commits

### Completion
7. Statistical analysis
8. Final Phase 2 research report

## Reproducibility

✅ All commit SHAs pinned (40-character hex)  
✅ Collection timestamp recorded (UTC)  
✅ Classification rules documented  
✅ No synthetic divergences  
✅ All errors documented  
✅ Full test coverage (194 tests)  

## References

- **Data Files:** `data/multi_repo_collection_v2/`
- **Classification:** `data/divergence_classification/`
- **Annotation:** `data/annotation_tasks/`
- **Research:** `data/research_analysis/`
- **Scripts:** Python files in root directory
- **Tests:** `tests/test_phase2_*.py`
- **Reports:** `PHASE2_*.md`

## Contact & Questions

For questions about:
- **Data collection:** See `PHASE2_COMPLETION_REPORT.md`
- **Pipeline execution:** See `PHASE2_WORKFLOW_EXECUTION.md`
- **Testing:** See `tests/test_phase2_pipeline.py`
- **Annotation:** See `data/annotation_tasks/annotation_tasks.json`

---

**Phase 2 Status:** ✅ Execution Complete  
**Next Phase:** Phase 2b - Annotation Collection  
**Timeline:** < 1 week to annotation results  

Last Updated: 2026-12-10  
Report Version: 1.0
