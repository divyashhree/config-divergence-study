# ConfigDrift Human Annotation Packages

**Status:** Ready for independent reviewer annotation  
**Date:** 2026-12-10  
**Dataset:** Verified Configuration Divergence v5 (20 divergences)

---

## Package Contents

This directory contains everything needed for two independent human reviewers to annotate configuration divergences.

### Files

| File | Purpose |
|------|---------|
| **reviewer_A_worksheet.csv** | Blank annotation worksheet for Reviewer A (20 divergences) |
| **reviewer_B_worksheet.csv** | Blank annotation worksheet for Reviewer B (20 divergences) |
| **REVIEWER_INSTRUCTIONS.txt** | Complete instructions for annotation task |
| **DIVERGENCE_CONTEXT.md** | Detailed context for each of 20 divergences |
| **validate_worksheets.py** | Script to validate worksheet integrity |
| **README.md** | This file |

---

## Quick Start

### For Reviewers

1. **Open your worksheet**
   - Reviewer A: `reviewer_A_worksheet.csv`
   - Reviewer B: `reviewer_B_worksheet.csv`
   
   Open in Excel, Google Sheets, or any text editor.

2. **Read the instructions**
   - Open: `REVIEWER_INSTRUCTIONS.txt`
   - Understand classification categories
   - Review the decision tree

3. **Understand the context**
   - Open: `DIVERGENCE_CONTEXT.md`
   - For each divergence, read the context section
   - Use suggested investigation steps

4. **Annotate each divergence**
   - Row by row in your worksheet
   - Fill in: category, confidence (1-5), rationale
   - **Do NOT look at other reviewer's worksheet**
   - **Do NOT modify the divergence_id column**

5. **Submit completed worksheet**
   - Save as CSV format
   - Email to: [contact email]
   - Include your name in the email

---

## Package Structure

### Reviewer Worksheet Format

Each worksheet has the same structure:

```
divergence_id,repo_id,config_tool,environment,config_path,reviewer_id,category,confidence,rationale
argoproj/argo-cd:helm:production:0,argoproj/argo-cd,helm,production,...,reviewer_A,,,
argoproj/argo-cd:helm:2:1,argoproj/argo-cd,helm,2,...,reviewer_A,,,
...
```

**Pre-filled columns (do not modify):**
- `divergence_id`: Unique divergence identifier
- `repo_id`: GitHub repository
- `config_tool`: Helm or Kustomize
- `environment`: Target environment
- `config_path`: File path in repository
- `reviewer_id`: Identifies your responses (reviewer_A or reviewer_B)

**Columns to fill in:**
- `category`: intentional | accidental | suspicious_unconfirmed | undetermined
- `confidence`: 1-5 (integer)
- `rationale`: 1-2 sentences explaining your reasoning

### Independence Guarantees

✅ **Separate Files:** Each reviewer has their own independent worksheet  
✅ **No Cross-Contamination:** Worksheets don't contain other reviewer's responses  
✅ **Same Divergences:** Both worksheets have identical divergence IDs  
✅ **Blank Response Fields:** No pre-filled classifications or AI predictions  
✅ **Clean Ground Truth:** Only divergence context, no automated suggestions

---

## Classification Categories

### INTENTIONAL
Environment-specific configuration deliberately designed for different operational contexts.

**Signs:**
- Documented in code/commit messages
- Pattern repeats in similar configurations
- Aligns with operational requirements (replicas, resources, security)
- Deployment system contains explicit overrides

### ACCIDENTAL  
Configuration divergence from human error, incomplete updates, or oversights.

**Signs:**
- Typos or syntax errors
- Incomplete copy-paste or refactoring
- Config missing unexpectedly in one environment
- References to stale/outdated information

### SUSPICIOUS_UNCONFIRMED
Ambiguous divergence where intent could be either intentional or accidental.

**Signs:**
- Could reasonably be either classification
- Insufficient evidence to confidently classify
- Would benefit from domain expert judgment

### UNDETERMINED
Cannot classify due to insufficient information or missing context.

**Signs:**
- Corrupted or unreadable configuration
- Missing critical context
- Multiple conflicting valid interpretations

---

## Workflow Overview

1. **Context Gathering** (5-10 min per divergence)
   - Review divergence information
   - Examine repository at specified commit
   - Look for related configurations and documentation

2. **Classification** (10-20 min per divergence)
   - Apply guidelines and decision tree
   - Consider all evidence
   - Choose best-fitting category

3. **Confidence & Rationale** (5 min per divergence)
   - Rate confidence 1-5 based on evidence quality
   - Write 1-2 sentence rationale
   - Document your reasoning for adjudication if needed

**Total time:** 15-45 min per divergence (5-15 hours for all 20)

---

## Validation

Before starting, verify worksheet integrity:

```bash
python validate_worksheets.py
```

Expected output:
```
✓ Both worksheets contain same 20 divergence IDs
✓ Reviewer IDs are independent
✓ All 20 divergences ready for annotation
✓ VALIDATION COMPLETE
```

---

## Important Guidelines

### DO:
✅ Investigate each repository thoroughly  
✅ Consider all available evidence  
✅ Ask for clarification if something is unclear  
✅ Mark as UNDETERMINED if you can't classify  
✅ Be consistent with your classification logic  
✅ Document your reasoning in rationale  

### DO NOT:
❌ Look at the other reviewer's worksheet  
❌ Discuss classifications with the other reviewer (before submission)  
❌ Modify divergence_id or other pre-filled columns  
❌ Guess when uncertain (use SUSPICIOUS_UNCONFIRMED or UNDETERMINED)  
❌ Submit incomplete annotations (all 20 divergences must be classified)  
❌ Include fabricated evidence in rationale  

---

## Column Explanations

### Divergence Information (Pre-filled)

- **divergence_id**: Unique identifier combining repo, tool, environment, and sequence
- **repo_id**: GitHub repository ID (e.g., stefanprodan/podinfo)
- **config_tool**: Either "helm" or "kustomize"
- **environment**: Target environment name (prod, staging, dev, etc.)
- **config_path**: Relative path to configuration file in repository

### Your Annotation (Fill in)

- **category**: One of: intentional, accidental, suspicious_unconfirmed, undetermined
- **confidence**: Integer 1-5 where:
  - 1 = Very uncertain
  - 2 = Somewhat uncertain
  - 3 = Moderate confidence
  - 4 = Fairly confident
  - 5 = Very confident
- **rationale**: 1-2 sentences explaining why you chose this category

### Reviewer Tracking

- **reviewer_id**: Pre-filled (reviewer_A or reviewer_B)
  - Identifies your responses
  - Used for inter-rater agreement analysis
  - Do NOT modify

---

## Investigation Steps

For each divergence:

1. **Clone the repository**
   ```bash
   git clone https://github.com/[repo_id].git
   git checkout [commit_sha]
   ```

2. **Examine the configuration file**
   - Open the file specified in config_path
   - Understand the format and structure

3. **Look for related files**
   - Check same directory for other environment values
   - Look for base/overlay patterns (Kustomize)
   - Compare dev, staging, prod values

4. **Review documentation**
   - README.md or deployment docs
   - Comments in configuration files
   - Architecture documentation

5. **Check git history**
   ```bash
   git log --oneline [config_path]
   git show [commit_sha]:[config_path]
   ```

6. **Classify based on evidence**
   - Apply guidelines
   - Use decision tree
   - Document rationale

---

## Submission Instructions

### Format
- File must be CSV format
- Encoding: UTF-8
- Line endings: LF or CRLF (both accepted)

### Naming
- **Reviewer A:** `reviewer_A_worksheet.csv`
- **Reviewer B:** `reviewer_B_worksheet.csv`

### Content
- All 20 divergences must have classifications
- All categories must be one of: intentional, accidental, suspicious_unconfirmed, undetermined
- All confidence values must be 1-5
- All rationales must be present and explain reasoning

### How to Submit
1. Save completed worksheet as CSV
2. Email to: [contact email]
3. Include your name and reviewer ID in email
4. Note any divergences you found particularly difficult

### Timeline
- Task start: [date/time]
- Expected completion: [date/time]
- Hard deadline: [date/time]

---

## Quality Assurance

Your annotations will be:

✓ **Treated as ground truth** for classifier evaluation  
✓ **Inter-rater agreement analyzed** using Cohen's kappa  
✓ **Part of permanent research record** (with your reviewer ID)  
✓ **Subject to independent review** if disagreement occurs  
✓ **Never fabricated** - only your genuine classifications used  

---

## Questions & Support

**During annotation, it's OK to ask:**
- "Can I clone this repository and examine the code?"
- "Can I look at the git history?"
- "Is there an error in the divergence record?"
- "Can I mark this as UNDETERMINED?"

**During annotation, it's NOT OK to:**
- Look at other reviewer's worksheet
- Discuss classifications with other reviewer (before submission)
- Ask for classifier predictions
- Ask for example classifications

**For technical issues or questions:**
- Email: [contact email]
- Slack: [contact handle]

---

## Research Context

This annotation task is part of ConfigDrift, an empirical study of configuration divergence in Kubernetes projects.

**Research Questions:**
- How prevalent is configuration divergence?
- What proportion is intentional vs. accidental?
- Is divergence associated with maintenance effort?

**Why This Matters:**
- Configuration divergence is widespread but poorly understood
- Your independent classifications establish ground truth
- Classifier evaluation depends on quality of human annotations
- Results inform how to prevent accidental divergence in practice

**Research Integrity:**
- No fabrication of reviewer labels or agreement scores
- All synthetic results clearly marked (not in this task)
- Your genuine annotations are essential for validity
- Limitations explicitly documented

---

## Timeline Guidance

| Time | Activity |
|------|----------|
| 0-15 min | Read instructions and context overview |
| 15-30 min | Review 1-2 example divergences in detail |
| 30 min-5 hrs | Annotate remaining divergences (varies by complexity) |
| 5-6 hrs | Review your classifications for consistency |
| 6+ hrs | Submit completed worksheet |

**Recommended:** Spread over 2-3 sessions with breaks to maintain focus.

---

## Verification Checklist

Before submitting, verify:

- ☐ All 20 divergences have been classified
- ☐ All categories are valid (intentional/accidental/suspicious/undetermined)
- ☐ All confidence ratings are 1-5
- ☐ All rationales are present and explain reasoning
- ☐ Divergence IDs have NOT been modified
- ☐ File is saved as CSV
- ☐ You have NOT looked at other reviewer's worksheet
- ☐ You have NOT discussed classifications with other reviewer
- ☐ File is named correctly (reviewer_A_worksheet.csv or reviewer_B_worksheet.csv)

---

## Next Steps

1. ✅ Read REVIEWER_INSTRUCTIONS.txt completely
2. ✅ Read DIVERGENCE_CONTEXT.md for all 20 divergences
3. ✅ Run validation: `python validate_worksheets.py`
4. ✅ Begin annotation at your own pace
5. ✅ Submit completed worksheet by deadline

---

**ConfigDrift Human Annotation Package**  
Ready for Independent Reviewer Participation

Questions? Contact: [contact email]

