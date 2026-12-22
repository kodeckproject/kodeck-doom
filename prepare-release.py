"""Prepare firmware/ for the Windows installer after the documented Arduino build."""
import hashlib
import json
from pathlib import Path
import shutil
import struct

root = Path(__file__).resolve().parent
out = root / "out"
fw = root / "firmware"
files = {
    "bootloader.bin": ("KodeckDoom.ino.bootloader.bin", 0x8000, True),
    "partitions.bin": ("KodeckDoom.ino.partitions.bin", 0x1000, False),
    "KodeckDoom.bin": ("KodeckDoom.ino.bin", 0x300000, True),
}
images = {}
for target, (source, limit, esp_image) in files.items():
    data = (out / source).read_bytes()
    if not 0 < len(data) <= limit:
        raise SystemExit(f"Unexpected size: {source}")
    if esp_image and (len(data) < 24 or data[0] != 0xE9 or struct.unpack_from("<H", data, 12)[0] != 9):
        raise SystemExit(f"Not an ESP32-S3 image: {source}")
    images[target] = data
fw.mkdir(exist_ok=True)
for target, data in images.items():
    (fw / target).write_bytes(data)
(fw / "manifest.json").write_text(json.dumps({name: hashlib.sha256(data).hexdigest() for name, data in images.items()}, indent=2) + "\n", encoding="ascii")
print("Installer files prepared in firmware/. Run the installer with --self-test before packaging.")

