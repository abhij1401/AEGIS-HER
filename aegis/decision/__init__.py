"""
AEGIS-HER Decision Layer

Responsible for:
- Context filtering
- Severity assessment
- Repeated suspicious behaviour tracking
- Multimodal prediction fusion
"""

__all__ = [
    "ContextFilter",
    "BenignActivityType",
    "SeverityRules",
    "StalkerTracker",
    "MultimodalFusion",
]


def __getattr__(name):
    if name in ("ContextFilter", "BenignActivityType"):
        from .context_filter import ContextFilter, BenignActivityType
        return {
            "ContextFilter": ContextFilter,
            "BenignActivityType": BenignActivityType,
        }[name]

    if name == "SeverityRules":
        from .severity_rules import SeverityRules
        return SeverityRules

    if name == "StalkerTracker":
        from .stalker_tracker import StalkerTracker
        return StalkerTracker

    if name == "MultimodalFusion":
        from .fusion_engine import MultimodalFusion
        return MultimodalFusion

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")