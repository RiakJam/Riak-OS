from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum


class PrepStep(str, Enum):
    OPEN_SETUP = "open_setup"
    CHECK_PC = "check_pc"
    BACKUP_AND_CHOOSE = "backup_and_choose"
    PREPARE_INSTALLER = "prepare_installer"


@dataclass
class PrepResult:
    step: PrepStep
    ok: bool
    messages: list[str] = field(default_factory=list)


@dataclass
class PCProfile:
    cpu_arch: str                    # must be x86_64
    firmware: str                    # "uefi" | "legacy"
    boot_mode: str
    disk_layout: str
    encryption: bool
    free_space_gb: int
    backup_on_external: bool
    target_disk_id: str
    destructive_install_confirmed: bool = False


class InstallerPrep:
    """Implements the preparation gate. Never deletes partitions."""

    REQUIRED_ARCH = "x86_64"
    MIN_FREE_SPACE_GB = 20
    SUPPORTED_FIRMWARE = ("uefi", "legacy")

    def __init__(self, profile: PCProfile):
        self.profile = profile

    def check_pc(self) -> PrepResult:
        msgs, ok = [], True
        p = self.profile
        if p.cpu_arch != self.REQUIRED_ARCH:
            ok = False
            msgs.append(f"unsupported arch {p.cpu_arch}; x86_64 required")
        if p.firmware not in self.SUPPORTED_FIRMWARE:
            ok = False
            msgs.append(f"unsupported firmware {p.firmware}")
        if p.boot_mode != p.firmware:
            ok = False
            msgs.append("boot mode does not match selected firmware")
        if p.disk_layout not in ("gpt", "mbr"):
            ok = False
            msgs.append("unknown disk layout")
        if p.firmware == "uefi" and p.disk_layout != "gpt":
            ok = False
            msgs.append("UEFI prototype installation requires a GPT target")
        if p.encryption:
            msgs.append("encrypted disk detected: full backup required before proceed")
        if p.free_space_gb < self.MIN_FREE_SPACE_GB:
            ok = False
            msgs.append("insufficient space for staged installer/recovery")
        return PrepResult(PrepStep.CHECK_PC, ok, msgs)

    def backup_and_choose(self) -> PrepResult:
        msgs, ok = [], True
        p = self.profile
        if not p.backup_on_external:
            ok = False
            msgs.append("backup must be stored outside the target disk")
        if not p.target_disk_id:
            ok = False
            msgs.append("no target disk selected")
        if not p.destructive_install_confirmed:
            ok = False
            msgs.append("explicit destructive-install confirmation required")
        msgs.append(f"selected target: {p.target_disk_id} — unrelated drives must not be touched")
        return PrepResult(PrepStep.BACKUP_AND_CHOOSE, ok, msgs)

    def prepare_installer(self, image_verified: bool, fallback_preserved: bool) -> PrepResult:
        msgs, ok = [], True
        if not image_verified:
            ok = False
            msgs.append("image verification failed; do not modify boot configuration")
        if not fallback_preserved:
            ok = False
            msgs.append("a usable fallback must be preserved until installation starts")
        if ok:
            msgs.append("Preparation conditions supplied by the caller are satisfied; this simulation stages no files and changes no boot settings.")
        return PrepResult(PrepStep.PREPARE_INSTALLER, ok, msgs)

    def run_preparation(self, image_verified: bool, fallback_preserved: bool) -> list[PrepResult]:
        """Run steps 1–4 only. Rebooting/replacement is out of scope here."""
        results = [PrepResult(PrepStep.OPEN_SETUP, True,
            ["Read-only preparation simulation. Administrator privileges are neither requested nor verified."])]
        for step, operation in ((PrepStep.CHECK_PC, self.check_pc),
                (PrepStep.BACKUP_AND_CHOOSE, self.backup_and_choose),
                (PrepStep.PREPARE_INSTALLER, lambda: self.prepare_installer(image_verified, fallback_preserved))):
            if not results[-1].ok:
                results.append(PrepResult(step, False, ["Skipped because an earlier preparation check failed."]))
            else:
                results.append(operation())
        return results
