# How to Complete Expert Adjudication

This guide explains how to use the evidence reports to make documented adjudication decisions for the 5 disputed cases.

## Files You Need

1. **ADJUDICATION_EVIDENCE_REPORT.md** — Primary evidence document (read completely first)
2. **adjudication_worksheet.csv** — Where you will record your decisions
3. **adjudication_evidence.json** — Machine-readable reference (optional)

## Decision Framework

Each disputed case has two conflicting reviewer assessments. Your task is NOT to pick a winner, but to:

1. **Examine missing evidence** (using reproducible git commands provided)
2. **Apply consistent logic** across all 5 cases
3. **Document your reasoning** with specific evidence cited
4. **Record your decision** in the worksheet

### The Four Categories

You must choose one of these for each case:

- **intentional** — The divergence represents deliberate, expected configuration variation (file exists and is maintained for its stated purpose)
- **accidental** — The divergence is unintended, likely copy-pasted or misconfigured (file should not exist in its current form)
- **suspicious_unconfirmed** — The divergence shows signs of unintended drift, but cannot be confirmed without more investigation
- **undetermined** — Insufficient evidence to classify; mark for future research

## Step-by-Step Adjudication Process

### Step 1: Understand the Conflict (5 minutes per case)

Read the case summary in **ADJUDICATION_EVIDENCE_REPORT.md**:

- Reviewer A assessment and confidence
- Reviewer B assessment and confidence
- Structural context (paths, repos)
- Why they disagree

Example for Case 1:
- **Reviewer A:** "Example path; therefore production-specific config is intentional"
- **Reviewer B:** "Production naming is unclear in example context"

### Step 2: Identify HIGH-Priority Evidence (depends on case)

Each case has 5 evidence gaps. The report marks which are **HIGH priority**.

**For Cases 1, 4–5 (argo-cd example, podinfo prod):**
- **HIGH:** File content — does it show realistic production settings or placeholders?

**For Cases 2–3 (testdata fixtures):**
- **HIGH:** Adjacent test code — how is this fixture used in tests?

### Step 3: Gather the Missing Evidence

Use the reproducible commands provided in the report's "Investigation Steps" section.

**Example: To investigate Case 2:**

```bash
cd /tmp/argo-cd
git clone https://github.com/argoproj/argo-cd.git
cd argo-cd

# View the actual fixture file
git show a2e21e537948b5091480bce4f76f88b554b00856:util/helm/testdata/dependency/values-production.yaml

# Find test code that uses it
git grep -n "values-production" a2e21e537948b5091480bce4f76f88b554b00856 -- "util/helm/*.go"
```

### Step 4: Apply Consistent Logic

Use these decision rules consistently across all cases:

**For test fixtures with "production" naming (Cases 2–3):**

- If the fixture is loaded by test code and used to test production scenarios → **intentional**
- If the fixture looks copy-pasted from real production without modification → **suspicious_unconfirmed**
- If unclear whether it's a test scenario or accidental copy → **suspicious_unconfirmed** or **undetermined**

**For example configurations with "production" naming (Case 1):**

- If the example file has related variants (dev, staging) → **intentional** (design pattern)
- If the example lacks explanation or variant files → **suspicious_unconfirmed**

**For demo app production configurations (Cases 4–5):**

- If the config is unrealistic for real production (e.g., single replica, no persistence) → likely **intentional** (demo)
- If the config is production-grade (redundancy, resource limits, monitoring) → likely **intentional** (real setup or reference)
- If the purpose of the demo app is unclear → **suspicious_unconfirmed**

### Step 5: Document Your Rationale

For each case, write 1–2 sentences explaining your decision in the **adjudicator_rationale** column.

**Good rationale examples:**

- ✓ "Fixture is loaded by TestHelm dependency test; production naming is intentional for testing production scenarios."
- ✓ "Example demonstrates production patterns with accompanying development variants (values-dev, values-staging); intentional design."
- ✗ "Reviewer A is probably right." (too vague, no evidence cited)
- ✗ "It's in testdata so it's definitely accidental." (inference without examining test code)

### Step 6: Fill the Worksheet

Open **adjudication_worksheet.csv** and fill in:

- **adjudicator_category** — Your decision (intentional / accidental / suspicious_unconfirmed / undetermined)
- **adjudicator_rationale** — 1–2 sentence explanation with evidence reference

Format example:

```
divergence_id,reviewer_a_category,reviewer_a_confidence,...,adjudicator_category,adjudicator_rationale
argoproj/argo-cd:helm:production:0,intentional,4,...,intentional,Example includes production naming alongside dev/staging variants; intended to demonstrate production patterns in ApplicationSet documentation.
```

### Step 7: Review for Consistency

After filling all 5 cases, review your decisions:

- Do similar patterns get consistent classifications?
- For Cases 4–5 (podinfo duplicates), are they identical? (They should be—same file)
- Did you cite specific evidence for each decision?
- Could another expert reasonably agree/disagree based on your rationale?

## Conflict Resolution Principles

If you're unsure between two categories:

1. **Prioritize actual evidence over naming conventions**
   - File content > filename
   - Test code integration > "testdata" in path
   - Commit history > guessing intent

2. **When evidence is unclear, prefer suspicious_unconfirmed over speculation**
   - Don't infer intent without data
   - Mark for future research if truly ambiguous

3. **Be transparent about uncertainty**
   - Use "undetermined" if you lack critical evidence
   - Explain what evidence is missing
   - Recommend follow-up investigation

4. **Maintain consistency across similar cases**
   - If two cases have identical structure, justify any difference
   - Establish clear rules for testdata fixtures, examples, demo apps

## Special Cases

### Cases 4 & 5: Duplicate Divergence IDs

Both records point to `stefanprodan/podinfo:...:charts/podinfo/values-prod.yaml:1846c91`

- Same repository, commit, path
- Likely result of different collection/indexing runs
- **Adjudicate both identically** (same file = same decision)
- Note in rationale: "Same file; see Case 4"

### Cases 2 & 3: Similar Test Fixtures

Both are `util/helm/testdata/*/values-production.yaml` in argo-cd

- Different purposes (dependency testing vs Redis testing)
- May warrant different decisions if test usage differs
- Document why they differ (if they do)

## Checklist Before Submitting

- [ ] Read ADJUDICATION_EVIDENCE_REPORT.md completely
- [ ] For HIGH-priority evidence items, gathered actual git data
- [ ] Made consistent decisions across similar cases
- [ ] Each rationale cites specific evidence (file content, test code, commit message, etc.)
- [ ] No category marked "undetermined" unless genuinely insufficient evidence
- [ ] Reviewed all 5 cases for internal consistency
- [ ] Saved adjudication_worksheet.csv with all fields filled
- [ ] Preserved original reviewer submissions (do not edit them)

## After Adjudication

Once you've completed the worksheet:

1. Save the file: `data/submission_processing/adjudication_worksheet.csv`
2. Notify the research team that adjudication is complete
3. Phase 3 consensus-building will:
   - Import Reviewer A & B submissions
   - Load your adjudication decisions
   - Build final consensus labels (15 unanimous + 5 adjudicated)
   - Export versioned consensus dataset with provenance

## Questions & Guidance

**Q: What if the evidence is genuinely contradictory?**
A: Mark as "suspicious_unconfirmed" and explain the contradiction in your rationale. Document what additional evidence would resolve it.

**Q: Can I change my mind between cases?**
A: Yes, but document why. If Case 2 and Case 3 are very similar but you classify them differently, explain your reasoning in both rationales.

**Q: What if I think both reviewers are wrong?**
A: Use "accidental" or "undetermined" as appropriate, cite your evidence, and note where both reviewers' assessments missed key information.

**Q: How confident should I be?**
A: You're documenting expert judgment with evidence. If your evidence clearly supports a decision, be confident and cite it. If evidence is marginal, explain the ambiguity and consider "suspicious_unconfirmed" or "undetermined."

