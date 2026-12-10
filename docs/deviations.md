# Deviations from Research Protocol

## SEART Discovery Pre-filter

### Protocol Statement
The ConfigDrift research protocol specified **SEART** (Software Engineering Article Reference Tracker) as a pre-filter for candidate repository discovery to ensure reproducibility and transparent eligibility criteria.

### Implementation Reality
The actual implementation uses **GitHub Search API** directly, without SEART involvement.

**Rationale:** SEART requires institutional access and manual query registration. GitHub Search API is freely available, standardized, and immediately accessible. The tradeoff is that GitHub Search results are not static; queries run at different times may return different candidates. However, this is mitigated by explicitly recording:
- Search query strings
- Result counts at discovery time
- Full eligibility log with exclusion reasons for each candidate
- Exact eligibility criteria as implemented

### Eligibility Criteria (Protocol vs Implementation)

The protocol defines ten criteria: not a fork, not archived, not a tutorial,
at least 5 stars, Kubernetes configuration present, at least two environments,
at least three contributors, at least 50 configuration commits, at least one
year of history after the first multi-environment commit, and at least 90 days
of follow-up.

The implementation of the candidate filter applied only the name/description
tutorial exclusion and recorded stars. It did **not** verify environment count,
contributors, configuration commits, history length, or follow-up. Therefore
criteria 5-10 were not applied to the 23 new candidates.

Only `stefanprodan/podinfo` has a completed pipeline run that establishes three
environments and both Helm and Kustomize configuration. The earlier statement
that "nine criteria are identically applied" was incorrect and is withdrawn.

### Discovery Record

**Location:** `data/raw_candidates.json` and
`data/eligibility_assessment_full.csv`.

These files record candidate metadata and a name-based filter. They are a
discovery trace, not a complete eligibility assessment.

### Comparison to Protocol

| Aspect | Protocol (SEART) | Implementation (GitHub API) |
|--------|---|---|
| **Traceability** | SEART ID | Query strings and candidate metadata |
| **Reproducibility** | Requires SEART registration | Live GitHub queries; results drift over time |
| **Access** | Institutional | Public API; token required for higher limits |
| **Timeliness** | Deferred to SEART | Real-time |

### Impact Assessment

- **SEART deviation:** discovery uses the GitHub Search API, not SEART.
- **Eligibility deviation:** the full ten-criterion assessment was not run on
  the new candidates; the "24 eligible" claim is withdrawn.
- **Pilot data:** unaffected. `podinfo` has a complete run.
- **Cohort gate:** 1 verified cluster, below the 8-cluster threshold.
- **Credential exposure:** a token was hard-coded in two scripts; it was removed
  from the working tree and must be revoked and rotated.

---

## Other Deviations

None documented. All other protocol elements (evidence ladder, history mining rule, maintenance mining, panel construction, statistical methods) were implemented as specified.
