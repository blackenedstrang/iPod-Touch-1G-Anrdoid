#!/usr/bin/env python3
"""Build the iPod touch 1G Android images from Google's Android 2.2 SDK platform.

Writes android.img.gz (ramdisk), system.img, userdata.img, cache.img, menu.lst
and SHA256SUMS. Everything is derived from the stock package plus device/ipt1g.
"""
import argparse
import gzip
import hashlib
import io
import sys
import zipfile
from pathlib import Path

from ipt1g import android, cpio, extfs, yaffs2

ROOT = Path(__file__).resolve().parent.parent
SDK_SHA1 = "231262c63eefdff8fd0386e9ccfefeb27a8f9202"  # android-2.2_r03-linux.zip
WIFI_FW = ("sd8686.bin", "sd8686_helper.bin")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sdk_zip", type=Path, help="android-2.2_r03-linux.zip")
    ap.add_argument("out", type=Path)
    ap.add_argument("--touch-firmware", type=Path, help="zephyr2.bin from your own iPod (tools/extract_touch_fw.py)")
    ap.add_argument("--wifi-firmware", type=Path, help="directory with " + " and ".join(WIFI_FW))
    ap.add_argument("--native", type=Path, help="directory with " + ", ".join(android.NATIVE))
    ap.add_argument("--sounds", type=Path, help="AOSP's data/sounds")
    ap.add_argument("--system-mb", type=int, default=96)
    ap.add_argument("--data-mb", type=int, default=256)
    ap.add_argument("--cache-mb", type=int, default=32)
    a = ap.parse_args()

    blob = a.sdk_zip.read_bytes()
    if hashlib.sha1(blob).hexdigest() != SDK_SHA1:
        sys.exit(f"{a.sdk_zip}: not the expected android-2.2_r03-linux.zip")
    z = zipfile.ZipFile(io.BytesIO(blob))
    img = {Path(n).name: n for n in z.namelist() if "/images/" in n}

    firmware = {}
    if a.touch_firmware:
        firmware["zephyr2.bin"] = a.touch_firmware.read_bytes()
    if a.wifi_firmware:
        firmware.update({f: (a.wifi_firmware / f).read_bytes() for f in WIFI_FW})
    native = {n: (a.native / n).read_bytes() for n in android.NATIVE} if a.native else {}
    for what, given in (("touch", a.touch_firmware), ("Wi-Fi", a.wifi_firmware and a.native)):
        if not given:
            print(f"warning: no {what} firmware: {what} will not work with these images", file=sys.stderr)

    device = ROOT / "device/ipt1g"
    a.out.mkdir(parents=True, exist_ok=True)
    rd = android.build_ramdisk(cpio.read(gzip.decompress(z.read(img["ramdisk.img"]))), device, firmware)
    (a.out / "android.img.gz").write_bytes(gzip.compress(cpio.write(rd), 9, mtime=0))
    system = android.build_system(yaffs2.read(z.read(img["system.img"])), device, firmware, native, a.sounds)
    extfs.make(a.out / "system.img", a.system_mb, "system", system)
    data = yaffs2.read(z.read(img["userdata.img"]))
    extfs.make(a.out / "userdata.img", a.data_mb, "userdata", data, journal=True)
    extfs.make(a.out / "cache.img", a.cache_mb, "cache", journal=True)
    (a.out / "menu.lst").write_bytes((device / "menu.lst").read_bytes())

    names = ("android.img.gz", "system.img", "userdata.img", "cache.img", "menu.lst")
    (a.out / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256((a.out / n).read_bytes()).hexdigest()}  {n}\n" for n in names))
    for n in names:
        print(f"{(a.out / n).stat().st_size:>12}  {n}")


if __name__ == "__main__":
    main()
