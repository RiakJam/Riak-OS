from __future__ import annotations
import argparse
import sys
from pathlib import Path

from .catalogue import AppCatalogue
from .hardware import HardwareRegistry
from .gates import GateEngine
from .roadmap import Roadmap
from .reporting import requirements_matrix, status_report
from .installer_prep import InstallerPrep, PCProfile
from .memory import policy_for

CONFIG = Path("config")
DATA = Path("data")


def cmd_status(_: argparse.Namespace) -> int:
    catalogue = AppCatalogue.load(DATA / "app_catalogue.json")
    hardware = HardwareRegistry.load(DATA / "hardware_matrix.json")
    gates = GateEngine.load(CONFIG / "acceptance_criteria.yaml")
    roadmap = Roadmap.load(CONFIG / "roadmap.yaml")
    print(status_report(catalogue, hardware, gates, roadmap))
    return 0


def cmd_validate(_: argparse.Namespace) -> int:
    catalogue = AppCatalogue.load(DATA / "app_catalogue.json")
    problems = catalogue.validate()
    if problems:
        print("\n".join(f"PROBLEM: {p}" for p in problems))
        return 1
    print("Catalogue valid.")
    return 0


def cmd_matrix(_: argparse.Namespace) -> int:
    import json
    catalogue = AppCatalogue.load(DATA / "app_catalogue.json")
    print(json.dumps(requirements_matrix(catalogue), indent=2))
    return 0


def cmd_memory(args: argparse.Namespace) -> int:
    import json
    print(json.dumps(policy_for(args.ram_gb), indent=2))
    return 0


def cmd_prep(args: argparse.Namespace) -> int:
    profile = PCProfile(
        cpu_arch=args.arch,
        firmware=args.firmware,
        boot_mode=args.firmware,
        disk_layout=args.disk_layout,
        encryption=args.encrypted,
        free_space_gb=args.free_space,
        backup_on_external=args.backup_external,
        target_disk_id=args.target_disk,
        destructive_install_confirmed=args.confirm,
    )
    prep = InstallerPrep(profile)
    results = prep.run_preparation(
        image_verified=args.image_verified,
        fallback_preserved=args.fallback,
    )
    ok = True
    for r in results:
        marker = "OK " if r.ok else "FAIL"
        print(f"[{marker}] {r.step.value}")
        for m in r.messages:
            print(f"       {m}")
        ok = ok and r.ok
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="riak-os")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status").set_defaults(func=cmd_status)
    sub.add_parser("validate").set_defaults(func=cmd_validate)
    sub.add_parser("matrix").set_defaults(func=cmd_matrix)

    p_mem = sub.add_parser("memory")
    p_mem.add_argument("--ram-gb", type=float, required=True)
    p_mem.set_defaults(func=cmd_memory)

    p_prep = sub.add_parser("prep")
    p_prep.add_argument("--arch", default="x86_64")
    p_prep.add_argument("--firmware", default="uefi")
    p_prep.add_argument("--disk-layout", default="gpt")
    p_prep.add_argument("--encrypted", action="store_true")
    p_prep.add_argument("--free-space", type=int, default=40)
    p_prep.add_argument("--backup-external", action="store_true")
    p_prep.add_argument("--target-disk", default="/dev/sda")
    p_prep.add_argument("--confirm", action="store_true")
    p_prep.add_argument("--image-verified", action="store_true")
    p_prep.add_argument("--fallback", action="store_true")
    p_prep.set_defaults(func=cmd_prep)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())