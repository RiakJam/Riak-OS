"""Download and extract a local, diskless VM runtime. Installs no Windows product."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import Request, urlopen
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from riak_os.sandbox import lab_directory


def read_url(url: str) -> bytes:
    with urlopen(Request(url, headers={"User-Agent": "Riak-OS-Development-Lab/0.1"}), timeout=45) as response:
        return response.read()


def download(url: str, target: Path, algorithm="sha256", expected=None):
    if target.exists() and expected and hashlib.new(algorithm, target.read_bytes()).hexdigest() == expected:
        print("Cached and verified:", target.name, flush=True)
        return target
    print("Downloading", url, flush=True)
    temporary = target.with_suffix(target.suffix + ".partial")
    digest = hashlib.new(algorithm)
    total = 0
    try:
        with urlopen(Request(url, headers={"User-Agent": "Riak-OS-Development-Lab/0.1"}), timeout=45) as response, temporary.open("wb") as output:
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > 512 * 1024 * 1024:
                    raise ValueError("Download exceeds the runtime limit")
                digest.update(chunk)
                output.write(chunk)
        if expected and digest.hexdigest() != expected:
            raise ValueError("Checksum mismatch: " + target.name)
        temporary.replace(target)
        print("Downloaded", target.name, total, "bytes", flush=True)
        return target
    finally:
        temporary.unlink(missing_ok=True)


def main():
    if os.name != "nt":
        raise SystemExit("This helper prepares the Windows VM runtime only")
    lab = lab_directory(ROOT)
    downloads = lab / "downloads"
    downloads.mkdir(exist_ok=True)
    runtime = lab / "runtime"
    runtime.mkdir(exist_ok=True)
    index = read_url("https://qemu.weilnetz.de/w64/").decode()
    name = sorted(set(re.findall(r'qemu-w64-setup-\d{8}\.exe', index)))[-1]
    qemu_url = "https://qemu.weilnetz.de/w64/" + name
    checksum = read_url(qemu_url.replace(".exe", ".sha512")).decode().split()[0]
    if not re.fullmatch(r"[0-9a-f]{128}", checksum):
        raise ValueError("Invalid QEMU checksum manifest")
    installer = download(qemu_url, downloads / name, "sha512", checksum)
    releases_url = "https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/x86_64/"
    releases = yaml.safe_load(read_url(releases_url + "latest-releases.yaml"))
    image = next(item for item in releases if item.get("file", "").startswith("alpine-virt-")
                 and item["file"].endswith(".iso"))
    image_url = releases_url + image["file"]
    image_checksum = read_url(image_url + ".sha256").decode().split()[0]
    if not re.fullmatch(r"[0-9a-f]{64}", image_checksum):
        raise ValueError("Invalid Alpine checksum manifest")
    iso = download(image_url, downloads / image["file"], "sha256", image_checksum)
    seven_page = read_url("https://www.7-zip.org/download.html").decode()
    full_url = re.search(r'https://github.com/ip7z/7zip/releases/download/[^" ]+/7z\d+-x64\.exe', seven_page).group()
    small_url = re.search(r'https://github.com/ip7z/7zip/releases/download/[^" ]+/7zr\.exe', seven_page).group()
    full = download(full_url, downloads / full_url.rsplit("/", 1)[-1])
    small = download(small_url, downloads / "7zr.exe")
    unpacker = runtime / "7zip"
    unpacker.mkdir(exist_ok=True)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.run([str(small), "x", str(full), "-o" + str(unpacker), "-y"], check=True, creationflags=flags)
    seven = unpacker / "7z.exe"
    if not seven.exists():
        raise RuntimeError("The official 7-Zip archive did not contain the extraction tool")
    qemu = runtime / "qemu"
    qemu.mkdir(exist_ok=True)
    subprocess.run([str(seven), "x", str(installer), "-o" + str(qemu), "-y", "-r",
                    "qemu-system-x86_64.exe", "*.dll", "share/*"], check=True, creationflags=flags)
    executable = qemu / "qemu-system-x86_64.exe"
    version = subprocess.run([str(executable), "--version"], check=True, capture_output=True,
                             text=True, creationflags=flags).stdout.splitlines()[0]
    files = {path.relative_to(lab).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
             for path in qemu.rglob("*") if path.is_file()}
    files[iso.relative_to(lab).as_posix()] = image_checksum
    info = dict(schema_version=1, qemu_version=version, qemu_source=qemu_url,
                qemu_installer_sha512=checksum, image_source=image_url,
                image_version=image.get("version"), image_sha256=image_checksum,
                qemu=executable.relative_to(lab).as_posix(), iso=iso.relative_to(lab).as_posix(),
                checksum_source=image_url + ".sha256", files=files)
    (runtime / "manifest.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print("VM runtime ready:", version, image["file"], flush=True)


if __name__ == "__main__":
    main()
