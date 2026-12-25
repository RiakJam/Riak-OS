from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class CompatibilityStatus(str, Enum):
    SUPPORTED = "supported"
    PARTIAL = "partial"
    UNSUPPORTED = "unsupported"
    UNTESTED = "untested"


class AppCategory(str, Enum):
    WEB_EVERYDAY = "web_everyday"
    WINDOWS_DESKTOP = "windows_desktop"
    GAMES_3D = "games_3d"
    HARDWARE_TOOLS = "hardware_tools"
    UNSUPPORTED_WINDOWS = "unsupported_windows"


class MemoryTier(str, Enum):
    BELOW_2GB = "below_2gb"
    TWO_GB = "2gb"
    FOUR_GB_PLUS = "4gb_plus"
    HEAVY = "heavy"


class GateStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    PENDING = "pending"


@dataclass
class AppEntry:
    """One row of the supported-app catalogue. Exact version required."""
    name: str
    category: AppCategory
    exact_version: str
    status: CompatibilityStatus
    approach: str                    # e.g. "native", "wine-profile-v2"
    wine_config: Optional[str] = None
    known_defects: list[str] = field(default_factory=list)
    test_task: str = ""              # representative user task, not just launch
    release_decision: str = "pending"
    test_evidence: list[str] = field(default_factory=list)

    def is_release_ready(self) -> bool:
        return (
            self.status in (CompatibilityStatus.SUPPORTED, CompatibilityStatus.PARTIAL)
            and bool(self.exact_version)
            and bool(self.test_task)
            and bool(self.release_decision) and self.release_decision != "pending"
            and bool(self.test_evidence)
        )


@dataclass
class HardwareTarget:
    model: str
    cpu: str
    gpu: str
    ram_gb: int
    storage: str                     # "ssd" | "hdd"
    firmware: str                    # "uefi" | "legacy"
    disk_layout: str
    checks: dict[str, bool] = field(default_factory=dict)

    REQUIRED_CHECKS = (
        "wifi", "ethernet", "graphics", "sound", "printer", "webcam",
        "usb_storage", "display_scaling", "multi_monitor", "suspend", "restart",
    )

    def missing_checks(self) -> list[str]:
        return [c for c in self.REQUIRED_CHECKS if not self.checks.get(c, False)]

    def fully_tested(self) -> bool:
        return not self.missing_checks()


@dataclass
class Gate:
    id: str
    phase: str
    description: str
    required_evidence: list[str]
    status: GateStatus = GateStatus.PENDING
    evidence_notes: str = ""


@dataclass
class Phase:
    number: int
    name: str
    window: str                      # e.g. "Weeks 1-3", "Months 1-2"
    deliverable: str
    gate: str
    status: str = "not_started"
