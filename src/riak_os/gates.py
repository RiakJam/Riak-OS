from __future__ import annotations
import yaml
from pathlib import Path
from .models import Gate, GateStatus


class GateEngine:
    """Evaluates Section 7 acceptance criteria before a public pilot."""

    def __init__(self, gates: list[Gate]):
        self.gates = gates

    @classmethod
    def load(cls, path: Path) -> "GateEngine":
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or not isinstance(raw.get("gates"), list):
            raise ValueError("Acceptance criteria must contain a gates list")
        gates = [
            Gate(
                id=g["id"],
                phase=g["phase"],
                description=g["description"],
                required_evidence=g["required_evidence"],
                status=GateStatus(g.get("status", "pending")),
                evidence_notes=g.get("evidence_notes", ""),
            )
            for g in raw["gates"]
        ]
        return cls(gates)

    def record(self, gate_id: str, status: GateStatus, notes: str = "") -> None:
        if status is GateStatus.PASS and not notes.strip():
            raise ValueError("Passing a release gate requires recorded evidence notes")
        for g in self.gates:
            if g.id == gate_id:
                g.status = status
                g.evidence_notes = notes
                return
        raise KeyError(gate_id)

    def pilot_blockers(self) -> list[Gate]:
        return [g for g in self.gates if g.status is not GateStatus.PASS or not g.evidence_notes.strip()]

    def pilot_approved(self) -> bool:
        return bool(self.gates) and not self.pilot_blockers()

    def summary(self) -> dict[str, int]:
        counts = {s.value: 0 for s in GateStatus}
        for g in self.gates:
            counts[g.status.value] += 1
        return counts
