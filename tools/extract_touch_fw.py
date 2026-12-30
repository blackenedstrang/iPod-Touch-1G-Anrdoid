#!/usr/bin/env python3
"""Take the multitouch firmware from an iPod touch 1G's own iPhone OS files.

usage: extract_touch_fw.py PLIST                       list the firmware in PLIST
       extract_touch_fw.py PLIST android.img.gz [KEY]  add it to the ramdisk
       extract_touch_fw.py PLIST zephyr2.bin [KEY]     write it to a file

PLIST is the multitouch driver's property list copied from your iPod: iPhone OS
3.x has /usr/share/firmware/multitouch/iPod.mtprops. Without KEY the entry
marked 0x0033, the iPod touch 1G's, is used. The firmware is Apple's: do not
commit or redistribute it, nor a ramdisk that holds it.
"""
import gzip
import hashlib
import plistlib
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ipt1g import cpio  # noqa: E402

VERSION = 0x33
TARGET = "system/etc/firmware/zephyr2.bin"


def _marks(value):
    if isinstance(value, str):
        try:
            return int(value, 16) == VERSION
        except ValueError:
            return False
    return value == VERSION and not isinstance(value, bool)


def find(obj, path="", marked=False):
    """Yield (key path, firmware, whether it carries the 1G's version)."""
    if isinstance(obj, dict):
        here = marked or any(_marks(v) for v in obj.values())
        for k, v in obj.items():
            if k == "Constructed Firmware" and isinstance(v, bytes):
                yield f"{path}/{k}", v, here
            else:
                yield from find(v, f"{path}/{k}", marked or _marks(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from find(v, f"{path}/{i}", marked)


def pick(blobs, key=None):
    if key:
        found = [b for k, b, _ in blobs if k == key]
    else:
        found = [b for _, b, marked in blobs if marked]
        if len(blobs) == 1:
            found = [blobs[0][1]]
    if len(set(found)) != 1:
        raise LookupError("no single matching entry; list them and pass KEY")
    return found[0]


def add_to_ramdisk(image, firmware):
    """The kernel unpacks concatenated archives in turn; the last file wins."""
    entry = cpio.Entry(TARGET, stat.S_IFREG | 0o644, firmware)
    return image + bytes(-len(image) % 4) + gzip.compress(cpio.write({TARGET: entry}), mtime=0)


def main(argv):
    if not 1 <= len(argv) <= 3:
        sys.exit(__doc__)
    blobs = list(find(plistlib.loads(Path(argv[0]).read_bytes())))
    if not blobs:
        sys.exit(f"{argv[0]}: no 'Constructed Firmware' entry")
    if len(argv) == 1:
        for k, v, marked in blobs:
            print(f"{len(v):>7}  {hashlib.sha256(v).hexdigest()[:16]}  {'*' if marked else ' '} {k}")
        return
    try:
        firmware = pick(blobs, *argv[2:])
    except LookupError as e:
        sys.exit(f"{argv[0]}: {e}")
    out = Path(argv[1])
    if out.name.endswith(".img.gz"):
        out.write_bytes(add_to_ramdisk(out.read_bytes(), firmware))
    else:
        out.write_bytes(firmware)
    print(f"{out}: added {len(firmware)} bytes of touch firmware")


if __name__ == "__main__":
    main(sys.argv[1:])
