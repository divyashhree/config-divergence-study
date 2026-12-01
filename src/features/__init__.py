"""
ConfigDrift Advanced Demonstration Features:
- Feature 1: Drift Detective (src.features.drift_detective)
- Feature 2: Time Machine (src.features.time_machine)
- Feature 3: Impact Graph (src.features.impact_graph)
- Feature 4: AI Research Copilot (src.features.copilot)
"""

from src.features.drift_detective import assess_drift_risk, filter_divergences_for_comparison
from src.features.time_machine import replay_configuration_evolution, get_commit_evolution_chain
from src.features.impact_graph import build_impact_graph, generate_svg_impact_graph
from src.features.copilot import ResearchCopilot

__all__ = [
    "assess_drift_risk",
    "filter_divergences_for_comparison",
    "replay_configuration_evolution",
    "get_commit_evolution_chain",
    "build_impact_graph",
    "generate_svg_impact_graph",
    "ResearchCopilot",
]
