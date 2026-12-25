from __future__ import annotations
from .models import MemoryTier
import math

TIER_RULES = {
    MemoryTier.BELOW_2GB: {
        "scope": "special-purpose / very limited tasks",
        "position": "research only; no modern Windows-app coverage promise",
    },
    MemoryTier.TWO_GB: {
        "scope": "light tasks, few windows, carefully selected apps",
        "position": "prototype target; publish minimum only after hardware tests",
    },
    MemoryTier.FOUR_GB_PLUS: {
        "scope": "browser + office multitasking baseline",
        "position": "primary pilot configuration, subject to measurement",
    },
    MemoryTier.HEAVY: {
        "scope": "large browser sessions, modern games, video, design",
        "position": "follow tested app requirements even though Riak is lightweight",
    },
}


def classify(ram_gb: float) -> MemoryTier:
    if not math.isfinite(ram_gb) or ram_gb <= 0:
        raise ValueError("RAM must be a positive finite number")
    if ram_gb < 2:
        return MemoryTier.BELOW_2GB
    if ram_gb < 4:
        return MemoryTier.TWO_GB
    return MemoryTier.FOUR_GB_PLUS


def policy_for(ram_gb: float) -> dict:
    tier = classify(ram_gb)
    return {"tier": tier.value, **TIER_RULES[tier]}


def can_publish_minimum(measured_tests_passed: bool) -> bool:
    """Roadmap: publish a 2 GB minimum only after hardware tests."""
    return measured_tests_passed
