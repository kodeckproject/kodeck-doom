"""One USB install of DOOM shareware for a Kodeck v0.5 N16R8."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import urllib.request
import venv

ROOT = Path(__file__).resolve().parent
PIN = "5.3.1"
FLASH_BYTES = 16 * 1024 * 1024
WAD_BYTES = 4196020
WAD_SHA = "1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771"
WAD_URL = ("https://raw.githubusercontent.com/rear16/ESP-DOOM/"
           "92bd5c3968197683041e7917e5f9e709164ba1fd/examples/Minimal/data/doom1.wad")
SEGMENTS = ((0, "bootloader.bin"), (0x8000, "partitions.bin"), (0x10000, "KodeckDoom.bin"))
WAD_OFFSET = 0x310000

def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def validate_firmware():
    meta = json.loads((ROOT / "firmware" / "manifest.json").read_text(encoding="utf-8"))
    fw = ROOT / "firmware"
    expected = {name for _, name in SEGMENTS}
    if set(meta) != expected:
        raise ValueError("Unexpected firmware manifest")
    for (_, name), cap in zip(SEGMENTS, (0x8000, 0x1000, 0x300000)):
        path = fw / name
        if not (0 < path.stat().st_size <= cap and sha(path) == meta[name]):
            raise ValueError("Invalid firmware file: " + name)
    for name in ("bootloader.bin", "KodeckDoom.bin"):
        hdr = (fw / name).read_bytes()[:24]
        if len(hdr) != 24 or hdr[0] != 0xe9 or struct.unpack_from("<H", hdr, 12)[0] != 9:
            raise ValueError("Not an ESP32-S3 image: " + name)
    entries = {}
    raw = (fw / "partitions.bin").read_bytes()
    for pos in range(0, len(raw), 32):
        magic, typ, subtype, off, size, label, flags = struct.unpack_from("<HBBII16sI", raw, pos)
        if magic != 0x50AA:
            break
        entries[label.rstrip(b"\0")] = (typ, subtype, off, size, flags)
    if (entries.get(b"app0") != (0, 0, 0x10000, 0x300000, 0)
        or entries.get(b"doomwad") != (1, 0x40, WAD_OFFSET, 0x500000, 2)
        or entries.get(b"dsave") != (1, 0x83, 0x810000, 0x100000, 0)):
        raise ValueError("Unexpected partition layout; will not flash")
    return fw

def validate_wad(path):
    if path.stat().st_size != WAD_BYTES or sha(path) != WAD_SHA:
        raise ValueError("DOOM shareware file failed size or integrity verification")
    with path.open("rb") as stream:
        magic, count, off = struct.unpack("<4sII", stream.read(12))
        if magic != b"IWAD" or not count or off < 12 or off + 16 * count != WAD_BYTES:
            raise ValueError("Invalid IWAD directory")
        stream.seek(off)
        names = set()
        for _ in range(count):
            at, size, name = struct.unpack("<II8s", stream.read(16))
            if size and (at < 12 or at + size > off):
                raise ValueError("Malformed IWAD lump")
            names.add(name.rstrip(b"\0"))
        if not {b"D_INTRO", b"D_E1M1", b"E1M1", b"E1M9", b"PLAYPAL", b"DSPISTOL"}.issubset(names):
            raise ValueError("Incomplete DOOM shareware assets")

def download_wad(directory):
    wad = directory / "doom1.wad"
    print("Downloading verified DOOM shareware data...", flush=True)
    req = urllib.request.Request(WAD_URL, headers={"User-Agent": "Kodeck-Doom-Installer/2"})
    with urllib.request.urlopen(req, timeout=30) as resp, wad.open("xb") as f:
        if not resp.geturl().startswith("https://raw.githubusercontent.com/"):
            raise ValueError("Unexpected WAD server")
        remain = WAD_BYTES + 1
        while remain:
            chunk = resp.read(min(remain, 64 * 1024))
            if not chunk:
                break
            f.write(chunk)
            remain -= len(chunk)
    validate_wad(wad)
    return wad

def setup_flasher(directory):
    env_dir = directory / "python-env"
    print("Preparing temporary USB flasher (no admin rights needed)...", flush=True)
    venv.EnvBuilder(with_pip=True).create(env_dir)
    py = env_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    subprocess.run([str(py), "-m", "pip", "--disable-pip-version-check", "install",
                    "esptool==" + PIN], check=True)
    return str(py)

def choose_port(py, specified):
    if specified:
        return specified
    out = subprocess.check_output([py, "-c",
        "import json;from serial.tools.list_ports import comports;"
        "print(json.dumps([p.device for p in comports() if p.vid==0x303A and p.pid==0x1001]))"], text=True)
    ports = json.loads(out)
    if len(ports) != 1:
        raise RuntimeError("Need exactly one ESP32-S3 USB port. Disconnect other ESP boards. "
                           "Reconnect Kodeck with Y held, or run with --port COM7.")
    port = ports[0]
    print("Detected USB port:", port, flush=True)
    return port

def transfer(py, port, baud, fw, wad, backup_root, *, update_only=False):
    env = dict(os.environ, NO_COLOR="1")
    base = [py, "-m", "esptool", "--chip", "esp32s3", "--port", port, "--baud", str(baud)]
    prefix = base + ["--before", "no-reset", "--after", "no-reset"]

    identified = subprocess.run(base + ["--after", "no-reset", "flash-id"],
                                capture_output=True, text=True, errors="replace", env=env)
    print(identified.stdout, end="", flush=True)
    print(identified.stderr, end="", flush=True)
    if identified.returncode or not re.search(r"Detected flash size:\s*16\s*MB", identified.stdout, re.I):
        raise RuntimeError("Expected ESP32-S3 with 16 MB flash. Nothing written.")

    if update_only:
        with tempfile.TemporaryDirectory(prefix="kodeck-doom-check-") as tmp:
            table = Path(tmp) / "table.bin"
            header = Path(tmp) / "wad-header.bin"
            for addr, length, path in (("0x8000", "0xc00", table), ("0x310000", "0x1000", header)):
                subprocess.run(prefix + ["read-flash", addr, length, str(path)], check=True, env=env)
            if table.read_bytes() != (fw / "partitions.bin").read_bytes() or header.read_bytes()[:4] != b"IWAD":
                raise RuntimeError("Matching DOOM layout and IWAD required. Nothing written; use the full install.")
        subprocess.run(base + ["--before", "no-reset", "--after", "hard-reset",
            "write-flash", "--flash-mode", "keep", "--flash-freq", "keep", "--flash-size", "keep",
            "0x10000", str(fw / "KodeckDoom.bin")], check=True, env=env)
        print("DOOM application updated and verified; saves, settings and WAD untouched.", flush=True)
        return
    if backup_root is not None:
        backup_root.mkdir(parents=True, exist_ok=True)
        backup = backup_root / ("kodeck-before-doom-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".bin")
        print("Backing up all 16 MiB. This may take a few minutes...", flush=True)
        subprocess.run(prefix + ["read-flash", "0x0", hex(FLASH_BYTES), str(backup)], check=True, env=env)
        if backup.stat().st_size != FLASH_BYTES:
            raise RuntimeError("Backup size mismatch. Nothing written.")
        backup.with_suffix(".bin.sha256").write_text(sha(backup) + "  " + backup.name + "\n", encoding="ascii")
        print("Backup saved:", backup, flush=True)
    write = []
    for address, name in SEGMENTS:
        write += [hex(address), str(fw / name)]
    write += [hex(WAD_OFFSET), str(wad)]
    subprocess.run(base + ["--before", "no-reset", "--after", "hard-reset",
        "write-flash", "--flash-mode", "keep", "--flash-freq", "keep", "--flash-size", "keep"] + write,
        check=True, env=env)
    print("DOOM installed and flash write verified. If necessary, unplug and reconnect without holding Y.", flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="Explicit serial port, e.g. COM7")
    parser.add_argument("--baud", type=int, default=460800)
    parser.add_argument("--self-test", action="store_true", help="Check packaged images and WAD download; do not touch USB")
    parser.add_argument("--skip-backup", action="store_true", help="For a blank board or when you already have a backup")
    parser.add_argument("--update-only", action="store_true", help="Update just the application on an existing matching DOOM installation")
    parser.add_argument("--installed-esptool", action="store_true", help="Use esptool already installed in this Python")
    a = parser.parse_args()
    if a.update_only and (a.self_test or a.skip_backup):
        parser.error("--update-only cannot be combined with --self-test or --skip-backup")
    if sys.version_info < (3, 10):
        raise RuntimeError("Install Python 3.10 or later first.")
    fw = validate_firmware()
    if a.port and os.name == "nt" and not re.fullmatch(r"COM[1-9][0-9]*", a.port, re.I):
        raise ValueError("Invalid Windows COM port")
    with tempfile.TemporaryDirectory(prefix="kodeck-doom-") as temp:
        path = Path(temp)
        wad = None if a.update_only else download_wad(path)
        if a.self_test:
            print("Firmware layout, hashes and shareware IWAD verified. USB untouched.")
            return
        py = sys.executable if a.installed_esptool else setup_flasher(path)
        print("\nThis replaces the game on Kodeck v0.5 N16R8.", flush=True)
        if a.update_only:
            print("Updating the app only. Saves, settings, WAD and partitions will not be overwritten.", flush=True)
        else:
            print("No backup will be made." if a.skip_backup else "A full flash backup will be kept.", flush=True)
        print("Close Serial Monitor. Disconnect other ESP boards. Connect Kodeck over USB with Y held; then release Y.", flush=True)
        input("Press Enter to install DOOM. Ctrl+C cancels. ")
        port = choose_port(py, a.port)
        transfer(py, port, a.baud, fw, wad, None if a.skip_backup or a.update_only else ROOT / "backups", update_only=a.update_only)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled. If flashing had started, keep the backup and retry in BOOT mode.", file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        print("\nStopped:", exc, "\nIf a backup exists, keep it. See README for recovery.", file=sys.stderr)
        sys.exit(1)
