from __future__ import annotations
import json
from pathlib import Path
from .models import AppEntry, AppCategory, CompatibilityStatus


class AppCatalogue:
    """Loads, validates, and queries the tested-application catalogue."""

    def __init__(self, entries: list[AppEntry], evidence_root: Path | None = None):
        self.entries = entries
        self.evidence_root = evidence_root.resolve() if evidence_root else None

    @classmethod
    def load(cls, path: Path) -> "AppCatalogue":
        raw = json.loads(path.read_text(encoding="utf-8"))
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
                test_evidence=e.get("test_evidence", []),
            )
            for e in raw
        ]
        return cls(entries, path.resolve().parent.parent)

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
                "test_evidence": e.test_evidence,
            }
            for e in self.entries
        ]
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def by_status(self, status: CompatibilityStatus) -> list[AppEntry]:
        return [e for e in self.entries if e.status is status]

    def release_ready(self) -> list[AppEntry]:
        return [e for e in self.entries if e.is_release_ready() and not self.evidence_problems(e)]

    def evidence_problems(self, entry: AppEntry) -> list[str]:
        if entry.status not in (CompatibilityStatus.SUPPORTED, CompatibilityStatus.PARTIAL):
            return []
        if not entry.test_evidence:
            return [f"{entry.name}: compatibility claim has no recorded test evidence"]
        problems = []
        for reference in entry.test_evidence:
            try:
                if not self.evidence_root or not isinstance(reference, str):
                    raise ValueError("no evidence workspace")
                path = (self.evidence_root / reference).resolve()
                if not path.is_relative_to(self.evidence_root):
                    raise ValueError("evidence escapes workspace")
                record = json.loads(path.read_text(encoding="utf-8"))
                if (record.get("app") != entry.name or record.get("exact_version") != entry.exact_version
                        or record.get("task") != entry.test_task or record.get("passed") is not True
                        or record.get("platform") != "linux" or not record.get("hardware")
                        or not record.get("run_at")):
                    raise ValueError("test does not establish this Linux compatibility claim")
            except (OSError, ValueError, TypeError, AttributeError):
                problems.append(f"{entry.name}: missing or invalid test evidence: {reference}")
        return problems

    def validate(self) -> list[str]:
        """Return list of validation problems; empty means catalogue is sound."""
        problems: list[str] = []
        seen: set[tuple[str, str]] = set()
        for e in self.entries:
            problems.extend(self.evidence_problems(e))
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
