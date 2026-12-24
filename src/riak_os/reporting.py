from __future__ import annotations
from .catalogue import AppCatalogue
from .hardware import HardwareRegistry
from .gates import GateEngine
from .roadmap import Roadmap


def requirements_matrix(catalogue: AppCatalogue) -> list[dict]:
    """Next deliverable: task → version → compatibility → release decision."""
    return [
        {
            "app": e.name,
            "category": e.category.value,
            "exact_version": e.exact_version,
            "status": e.status.value,
            "test_task": e.test_task or "MISSING",
            "release_decision": e.release_decision,
            "known_defects": e.known_defects,
        }
        for e in catalogue.entries
    ]


def status_report(
    catalogue: AppCatalogue,
    hardware: HardwareRegistry,
    gates: GateEngine,
    roadmap: Roadmap,
) -> str:
    lines = ["# Riak OS — Status Report", ""]
    lines.append(f"Roadmap progress: {roadmap.progress():.0%}")
    current = roadmap.current()
    lines.append(f"Current phase: {current.name if current else 'all complete'}")
    lines.append("")
    lines.append(f"Catalogue entries: {len(catalogue.entries)}")
    lines.append(f"Release-ready apps: {len(catalogue.release_ready())}")
    lines.append(f"Catalogue problems: {len(catalogue.validate())}")
    lines.append("")
    lines.append(f"Hardware models failing checks: {len(hardware.models_failing())}")
    lines.append(f"Pilot-ready models: {len(hardware.pilot_ready())}")
    lines.append("")
    lines.append(f"Gate summary: {gates.summary()}")
    lines.append(f"Pilot approved: {gates.pilot_approved()}")
    for blocker in gates.pilot_blockers():
        lines.append(f"  - BLOCKER {blocker.id}: {blocker.description}")
    return "\n".join(lines)