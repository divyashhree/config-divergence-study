# ConfigDrift Labelling Protocol — History Mining

## Objective

Extract **intentional** vs **accidental** labels from repository history using explicit evidence in commits, PRs, and issues. Labels apply only to divergence points first observed **on or before the snapshot date** (predictor label).

## Evidence Hierarchy

### Level: Intentional

**Rule:** A divergence is intentional **if and only if:**

1. The introducing commit (first commit to touch the divergence source files) explicitly created a separate environment-specific configuration file (e.g., `values-prod.yaml`, `overlays/production/`) AND
2. The divergence point's key-value pair **differs between environments at that commit**, AND
3. The commit message or file header comments indicate multi-environment intent (e.g., "introduce prod values", "separate prod configuration")

**Evidence requirement:** Commit URL + exact quoted phrase (≤15 words)

**Example:** Commit `5281c2d9a8e1a10bf5e3de3813d63b4b86d66e11` to `stefanprodan/podinfo` with message "chart: introduce prod values" and file header "Prod values for podinfo" → `hpa.enabled` and `redis.enabled` are intentional (they differ in the new prod file).

**Null hypothesis:** A key present in both files but with different values has no intent signal unless the introducing commit message makes multi-environment adaptation explicit.

### Level: Accidental

**Rule:** A divergence is accidental **if and only if:**

1. A later commit (after the snapshot date) **resolves** the divergence (environments become equal on that path), AND
2. The resolving commit's message or PR description explicitly labels the original divergence as a mistake, sync fix, or omission (keywords: "fix", "sync", "typo", "forgotten", "missed", "revert", "consistent")

**Evidence requirement:** Resolving commit URL + exact quoted phrase (≤15 words); the phrase must explicitly name the fix

**Example:** A divergence persists through snapshot T; commit `abc123` after T contains PR title "fix: synchronize prod configuration" and message "forgot to apply prod replica count override in dev" → accidental.

**Null hypothesis:** Persistence alone does not imply intentionality or accident.

### Level: Undetermined

If neither intentional nor accidental evidence is found by the cutoff date, the label is **undetermined**.

## Snapshot-Date Cutoff

**Predictor labels use evidence dated on or before the snapshot date.**

- Example: Snapshot 2024-07-12. Evidence from commits on/before 2024-07-12 can establish intent.
- Later evidence (validation label): Commits after 2024-07-12 showing resolution can corroborate the intent label but are not used for prediction to avoid data leakage.

## Application to ConfigDrift Pilot

**Repository:** `stefanprodan/podinfo`  
**Snapshots:** 23 monthly snapshots from 2024-07 to 2026-11  
**Divergence items mined:** 164 unique signatures  

### Results

| Label | Count | Evidence |
|-------|-------|----------|
| `intentional` | 2 | Commit `5281c2d9a8e1a10bf5e3de3813d63b4b86d66e11` intro'd prod values file; `hpa.enabled` and `redis.enabled` differ at that commit |
| `accidental` | 0 | No later commit explicitly fixes a divergence with intent language |
| `undetermined` | 162 | No explicit intro-commit or resolution evidence |

### Not Labelled

**Reason:** 162 out of 164 items have no explicit intent or resolution evidence in git history. These are genuinely ambiguous without human domain review or heuristic signals.

## Validation Gate

**Publication threshold:** ≥20 items per positive class (intentional or accidental).

**Current status:** 2 intentional, 0 accidental → **Gate not met.**

Additional labels cannot be generated from history mining without relaxing the evidence rule. Human annotation or heuristic signals would be required.

## Related Work

This protocol aligns with Kalliamvakou et al. (2014), who mined developer intent from commit messages and pull request descriptions in software repositories.

## Files

- Input: `data/labels/history_search_log.csv` (commit search results per divergence)
- Output: `data/labels/history_labels.csv` (164 rows with label, evidence_url, evidence_phrase, evidence_date, source_type=history_mined)
