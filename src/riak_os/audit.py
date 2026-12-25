"""Report what is implemented and what still blocks an operating-system release."""
from pathlib import Path
from .catalogue import AppCatalogue
from .gates import GateEngine
from .hardware import HardwareRegistry
from .roadmap import Roadmap


def audit_workspace(root: Path) -> dict:
    catalogue = AppCatalogue.load(root / "data" / "app_catalogue.json")
    gates = GateEngine.load(root / "config" / "acceptance_criteria.yaml")
    hardware = HardwareRegistry.load(root / "data" / "hardware_matrix.json")
    roadmap = Roadmap.load(root / "config" / "roadmap.yaml")
    return dict(
        kind="development prototype", pilot_approved=gates.pilot_approved(),
        catalogue_entries=len(catalogue.entries), release_ready_apps=len(catalogue.release_ready()),
        catalogue_problems=catalogue.validate(), tested_hardware_models=len(hardware.pilot_ready()),
        roadmap_progress=roadmap.progress(),
        available=["Interactive desktop preview", "Sandboxed notes and files", "Arithmetic calculator",
                   "Visible safety and workflow checks", "Diskless Linux VM boot test launcher"],
        remaining=[
            "Choose and build the final Linux base and native Riak desktop image",
            "Validate networking, graphics, sound, printers, suspend and recovery on named hardware",
            "Test exact native/Wine application versions and record evidence",
            "Implement and verify signed OS updates and rollback",
            "Build an independent installer and test it only on disposable virtual disks first",
            "Port and validate native Linux CyberKaribuni locking, billing and cleanup",
            "Confirm audience, reference hardware, support ownership and budget",
        ],
        release_blockers=[dict(id=gate.id, description=gate.description) for gate in gates.pilot_blockers()],
    )
