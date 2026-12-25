"""Boot the local Linux live image without attaching any host or virtual disk."""
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent.parent


def main():
    lab = ROOT / ".riak-lab"
    executable = lab / "runtime/qemu/qemu-system-x86_64.exe"
    image = lab / "downloads/alpine-virt-3.25.1-x86_64.iso"
    if not executable.is_file() or not image.is_file():
        raise SystemExit("The local QEMU runtime and Alpine live image must be prepared first.")
    logs = lab / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    command = [
        str(executable), "-name", "Riak OS development - safe Linux live boot",
        "-machine", "pc", "-accel", "tcg", "-m", "256", "-smp", "1",
        "-nodefaults", "-vga", "std", "-device", "qemu-xhci",
        "-device", "usb-kbd", "-device", "usb-tablet",
        "-drive", f"file={image},media=cdrom,readonly=on,format=raw",
        "-boot", "order=d,menu=on", "-nic", "none", "-display", "gtk",
        "-serial", f"file:{logs / 'safe-vm-serial.log'}",
        "-monitor", "none", "-no-reboot",
    ]
    with (logs / "safe-vm-output.log").open("w", encoding="utf-8") as output:
        process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.DEVNULL,
                                   stdout=output, stderr=output,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    (logs / "safe-vm.pid").write_text(str(process.pid), encoding="ascii")
    print(f"Started live VM (PID {process.pid}). Close its window to stop.")
    print("256 MB RAM; read-only live CD; no disks, shared folders, or network attached.")
    print("This is the Alpine development base, not a completed Riak OS desktop.")


if __name__ == "__main__":
    main()
