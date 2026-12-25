from __future__ import annotations
import yaml
from pathlib import Path
from .models import Phase


class Roadmap:
    """Section 6 phases with gates. 9–15 month indicative plan."""

    def __init__(self, phases: list[Phase]):
        self.phases = phases

    @classmethod
    def load(cls, path: Path) -> "Roadmap":
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return cls([Phase(**p) for p in raw["phases"]])

    def advance(self, phase_number: int) -> None:
        for p in self.phases:
            if p.number == phase_number:
                p.status = "in_progress"
                return
        raise KeyError(phase_number)

    def complete(self, phase_number: int) -> None:
        for p in self.phases:
            if p.number == phase_number:
                p.status = "complete"
                return
        raise KeyError(phase_number)

    def current(self) -> Phase | None:
        for p in self.phases:
            if p.status != "complete":
                return p
        return None

    def progress(self) -> float:
        done = sum(1 for p in self.phases if p.status == "complete")
        return done / len(self.phases) if self.phases else 0.0
