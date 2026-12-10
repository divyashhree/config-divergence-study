"""
Evidence-Based Annotation Guidelines for Configuration Divergence Classification

Defines semantic categories for configuration divergences based on intent and evidence.
"""

from enum import Enum
from dataclasses import dataclass
from typing import List, Optional


class DivergenceCategory(Enum):
    """Primary divergence classification categories."""
    
    INTENTIONAL = "intentional"
    """
    Configuration divergence deliberately designed for the specific environment.
    
    Indicators:
    - Environment-specific logic (prod vs staging secrets, replicas, resources)
    - Explicit configuration overrides documented in deployment system
    - Values differ based on operational requirements (performance, security)
    - Pattern repeats across multiple similar environments
    - Code or commit message references environment-specific intent
    
    Examples:
    - Production: 3 replicas, staging: 1 replica (helm values override)
    - Production: external DB, staging: in-cluster DB (kustomize patch)
    - Production: TLS enabled, dev: disabled (intentional for testing)
    """
    
    ACCIDENTAL = "accidental"
    """
    Configuration divergence caused by human error, incomplete updates, or oversight.
    
    Indicators:
    - Values appear inconsistent across environments without clear reason
    - Suggests missed synchronization or partial deployment
    - Looks like copy-paste error or incomplete refactoring
    - Appears to violate design intent based on other evidence
    - Likely unintended based on repository patterns
    
    Examples:
    - Hardcoded IP address in one env, variable in another
    - Missing configuration in one environment that all others have
    - Typo or formatting inconsistency that breaks parsing
    - Stale reference to old version/endpoint in one config
    """
    
    SUSPICIOUS_UNCONFIRMED = "suspicious_unconfirmed"
    """
    Configuration divergence that may be intentional or accidental, insufficient evidence.
    
    Indicators:
    - Ambiguous or unclear intent from code/commit message
    - Could reasonably be either intentional or accidental
    - Insufficient context to determine root cause
    - Would require domain expert or deployment team confirmation
    - Pattern is unusual but not definitively right/wrong
    
    Examples:
    - Divergent logging levels across environments (unclear if intentional)
    - Different timeout values (may be tuned per environment or oversight)
    - Conditional configuration that may be incomplete or intentional
    """
    
    UNDETERMINED = "undetermined"
    """
    Cannot classify into other categories due to missing information or ambiguity.
    
    Indicators:
    - Insufficient information to make confident classification
    - Configuration files not accessible or corrupted
    - Multiple conflicting indicators
    - Requires external information not available in dataset
    - Genuine ambiguity that classification guidelines cannot resolve
    
    Examples:
    - Divergence with corrupted configuration file
    - Multiple valid interpretations with equal evidence
    - Would require cluster access to fully understand
    """


@dataclass
class AnnotationGuideline:
    """Single annotation guideline with examples and decision criteria."""
    
    category: DivergenceCategory
    name: str
    definition: str
    indicators: List[str]
    positive_examples: List[str]
    negative_examples: List[str]
    ambiguity_handling: str
    decision_tree: List[str]


# Comprehensive annotation guidelines
ANNOTATION_GUIDELINES = {
    DivergenceCategory.INTENTIONAL: AnnotationGuideline(
        category=DivergenceCategory.INTENTIONAL,
        name="Intentional Environment-Specific Divergence",
        definition="Configuration deliberately designed to differ based on environment requirements",
        indicators=[
            "Values differ based on documented environment requirements",
            "Deployment system contains explicit overrides or patches for this environment",
            "Pattern repeats: same divergence type appears in multiple similar env pairs",
            "Commit message or code comments reference environment-specific intent",
            "Values align with known operational differences (replicas, resources, security)",
        ],
        positive_examples=[
            "Production: 3 replicas, Staging: 1 (kustomize replica patches)",
            "Prod: external database, Dev: embedded H2 database (spring profiles)",
            "Production: TLS enabled, Dev: disabled (security profile)",
            "Prod: 2GB memory limit, Dev: 512MB (resource constraints)",
            "Prod: cloudflare CDN, Staging: direct endpoint (helm values)",
        ],
        negative_examples=[
            "Random string values differ across envs (likely typo)",
            "Same config present in some envs, missing in others unexpectedly",
            "Outdated version reference in one env, current in others",
        ],
        ambiguity_handling=(
            "If documented in code/commit, classify as INTENTIONAL. "
            "If pattern repeats elsewhere, classify as INTENTIONAL. "
            "Otherwise use SUSPICIOUS_UNCONFIRMED."
        ),
        decision_tree=[
            "Is there explicit override/patch documentation? YES → INTENTIONAL",
            "Does commit message mention environment-specific logic? YES → INTENTIONAL",
            "Does this divergence type repeat in similar env pairs? YES → INTENTIONAL",
            "Are values clearly aligned with operational requirements? YES → INTENTIONAL",
            "Otherwise → SUSPICIOUS_UNCONFIRMED",
        ]
    ),
    
    DivergenceCategory.ACCIDENTAL: AnnotationGuideline(
        category=DivergenceCategory.ACCIDENTAL,
        name="Accidental Configuration Drift",
        definition="Configuration divergence resulting from human error, incomplete updates, or oversights",
        indicators=[
            "Values appear inconsistent without clear operational reason",
            "Suggests missed synchronization or incomplete deployment",
            "Resembles copy-paste error or incomplete refactoring",
            "Contradicts evident design intent from other configs",
            "Pattern is unusual and doesn't repeat elsewhere",
        ],
        positive_examples=[
            "Hardcoded IP 192.168.1.1 in Prod, variable $DB_HOST in Staging",
            "Config present in Staging/Prod, absent in Dev (incomplete migration)",
            "Version '1.2.3' in Prod, 'latest' in Dev, '1.0' in Staging (inconsistent)",
            "Typo: 'postgreSQL' in one env, 'postgresql' in another (copy-paste)",
            "Old endpoint URL in Staging, updated URL everywhere else",
        ],
        negative_examples=[
            "Prod has 3 replicas, Dev has 1 (this is intentional scaling)",
            "Security settings differ between envs (intentional security posture)",
        ],
        ambiguity_handling=(
            "Look for signs of oversight: missing configs, typos, stale references. "
            "If pattern suggests incomplete update/sync, classify ACCIDENTAL. "
            "If ambiguous between accidental and intentional, use SUSPICIOUS_UNCONFIRMED."
        ),
        decision_tree=[
            "Is there clear evidence of typo or syntax error? YES → ACCIDENTAL",
            "Does this look like incomplete/partial update? YES → ACCIDENTAL",
            "Is config present in some envs but missing in others unexpectedly? YES → ACCIDENTAL",
            "Does value reference old/outdated information? YES → ACCIDENTAL",
            "Otherwise → SUSPICIOUS_UNCONFIRMED",
        ]
    ),
    
    DivergenceCategory.SUSPICIOUS_UNCONFIRMED: AnnotationGuideline(
        category=DivergenceCategory.SUSPICIOUS_UNCONFIRMED,
        name="Suspicious But Unconfirmed",
        definition="Divergence with ambiguous or unclear intent that could be either intentional or accidental",
        indicators=[
            "Could reasonably be justified as either intentional or accidental",
            "Insufficient evidence to confidently classify",
            "Might be intentional tuning or might be an oversight",
            "Could be legitimate configuration variation or configuration drift",
        ],
        positive_examples=[
            "Different logging levels across environments (may be tuned or oversight)",
            "Timeout values differ (may be intentional tuning or accidental)",
            "Cache TTL differs (may be environment-specific or forgotten)",
            "Conditional configuration that might be incomplete or intentional",
        ],
        negative_examples=[
            "Clear evidence of copy-paste error (classify as ACCIDENTAL)",
            "Explicit documentation of environment-specific intent (classify as INTENTIONAL)",
        ],
        ambiguity_handling=(
            "When in doubt between INTENTIONAL and ACCIDENTAL, use SUSPICIOUS_UNCONFIRMED. "
            "Flag for adjudication or domain expert review if needed."
        ),
        decision_tree=[
            "Is classification clearly INTENTIONAL or ACCIDENTAL? YES → use that",
            "Otherwise → SUSPICIOUS_UNCONFIRMED",
        ]
    ),
    
    DivergenceCategory.UNDETERMINED: AnnotationGuideline(
        category=DivergenceCategory.UNDETERMINED,
        name="Undetermined",
        definition="Cannot classify due to missing information, corruption, or irresolvable ambiguity",
        indicators=[
            "Configuration files not accessible or corrupted",
            "Insufficient metadata to make determination",
            "Multiple conflicting indicators with no clear resolution path",
            "Would require external information (cluster access, team confirmation)",
        ],
        positive_examples=[
            "File is corrupted or unreadable",
            "Configuration references external systems not documented",
            "Requires knowing specific business requirements to classify",
        ],
        negative_examples=[
            "Any divergence with sufficient evidence to classify into other categories",
        ],
        ambiguity_handling=(
            "UNDETERMINED is a last resort. Use only when other categories "
            "cannot possibly apply. Flag for review if possible."
        ),
        decision_tree=[
            "Can you determine if configuration exists and is readable? NO → UNDETERMINED",
            "Can you apply any other decision tree? NO → UNDETERMINED",
            "Otherwise → try other categories",
        ]
    ),
}


# Decision support
DECISION_QUESTIONS = [
    "Is there explicit documentation of environment-specific intent (commit message, config comments, kustomize patches)?",
    "Does this divergence type repeat across similar environment pairs elsewhere in the same repository?",
    "Could this be a typo, copy-paste error, or incomplete update?",
    "Are the divergent values aligned with known operational requirements (replicas, resources, security, performance)?",
    "Is the configuration present in some environments but unexpectedly missing in others?",
    "Could this divergence be justified as intentional tuning or is it clearly an oversight?",
]


def get_guideline(category: DivergenceCategory) -> AnnotationGuideline:
    """Get guideline for a category."""
    return ANNOTATION_GUIDELINES.get(category)


def get_category_names() -> List[str]:
    """Get all category names for display."""
    return [c.value for c in DivergenceCategory]


def describe_category(category: DivergenceCategory) -> str:
    """Get human-readable description of category."""
    guideline = get_guideline(category)
    if guideline:
        return guideline.definition
    return ""
