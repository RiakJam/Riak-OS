from __future__ import annotations
import json
from pathlib import Path
from .models import AppEntry, AppCategory, CompatibilityStatus


class AppCatalogue:
    """Loads, validates, and queries the tested-application catalogue."""

    def __init__(self, entries: list[AppEntry]):
        self.entries = entries

    @classmethod
    def load(cls, path: Path) -> "AppCatalogue":
        raw = json.loads(path.read_text())
        entries = [
            AppEntry(
                name=e["name"],
                category=AppCategory(e["category"]),
                exact_version=e["exact_version"],
                status=CompatibilityStatus(e["status"]),
                approach=e["approach"],
                wine_config=e.get("wine_config"),
                known_defects=e.get("known_defects", []),
                test_task=e.get("test_task", ""),
                release_decision=e.get("release_decision", "pending"),
            )
            for e in raw
        ]
        return cls(entries)

    def save(self, path: Path) -> None:
        data = [
            {
                "name": e.name,
                "category": e.category.value,
                "exact_version": e.exact_version,
                "status": e.status.value,
                "approach": e.approach,
                "wine_config": e.wine_config,
                "known_defects": e.known_defects,
                "test_task": e.test_task,
                "release_decision": e.release_decision,
            }
            for e in self.entries
        ]
        path.write_text(json.dumps(data, indent=2))

    def by_status(self, status: CompatibilityStatus) -> list[AppEntry]:
        return [e for e in self.entries if e.status is status]

    def release_ready(self) -> list[AppEntry]:
        return [e for e in self.entries if e.is_release_ready()]

    def validate(self) -> list[str]:
        """Return list of validation problems; empty means catalogue is sound."""
        problems: list[str] = []
        seen: set[tuple[str, str]] = set()
        for e in self.entries:
            key = (e.name, e.exact_version)
            if key in seen:
                problems.append(f"duplicate entry: {e.name} {e.exact_version}")
            seen.add(key)
            if not e.exact_version:
                problems.append(f"{e.name}: missing exact version")
            if e.category is AppCategory.WINDOWS_DESKTOP and e.status is CompatibilityStatus.SUPPORTED:
                if not e.wine_config:
                    problems.append(f"{e.name}: supported Windows app lacks Wine config")
            if e.status is CompatibilityStatus.SUPPORTED and not e.test_task:
                problems.append(f"{e.name}: supported app has no task-based test")
            if e.status is CompatibilityStatus.UNTESTED and e.release_decision != "pending":
                problems.append(f"{e.name}: untested app has a release decision")
        return problems