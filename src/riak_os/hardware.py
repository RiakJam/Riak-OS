from __future__ import annotations
import json
from pathlib import Path
from .models import HardwareTarget


class HardwareRegistry:
    """Tracks per-model test coverage. Mirrors Section 5 of the roadmap."""

    def __init__(self, targets: list[HardwareTarget]):
        self.targets = targets

    @classmethod
    def load(cls, path: Path) -> "HardwareRegistry":
        raw = json.loads(path.read_text(encoding="utf-8"))
        return cls([HardwareTarget(**t) for t in raw])

    def save(self, path: Path) -> None:
        path.write_text(json.dumps([t.__dict__ for t in self.targets], indent=2), encoding="utf-8")

    def models_failing(self) -> list[HardwareTarget]:
        return [t for t in self.targets if not t.fully_tested()]

    def pilot_ready(self) -> list[HardwareTarget]:
        return [t for t in self.targets if t.fully_tested()]

    def recheck_after_update(self, model: str) -> None:
        """Per roadmap: recheck supported devices after kernel/graphics updates."""
        for t in self.targets:
            if t.model == model:
                t.checks = {}
                return
        raise KeyError(model)
