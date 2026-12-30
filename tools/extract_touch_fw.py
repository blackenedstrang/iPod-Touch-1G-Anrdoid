#!/usr/bin/env python3
"""Extract the multitouch firmware from an iPod touch's own iPhone OS files.

usage: extract_touch_fw.py PLIST            list the firmware blobs in PLIST
       extract_touch_fw.py PLIST KEY OUT    write one blob (normally zephyr2.bin)

PLIST is a property list of the multitouch driver copied from your device, such
as AppleMultitouchSPI.kext/Info.plist or a .mtprops file. The firmware is
Apple's: do not commit or redistribute it.
"""
import hashlib
import plistlib
import sys
from pathlib import Path


def find(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}/{k}"
            if k == "Constructed Firmware" and isinstance(v, bytes):
                yield p, v
            else:
                yield from find(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from find(v, f"{path}/{i}")


def main(argv):
    if len(argv) not in (1, 3):
        sys.exit(__doc__)
    blobs = dict(find(plistlib.loads(Path(argv[0]).read_bytes())))
    if not blobs:
        sys.exit(f"{argv[0]}: no 'Constructed Firmware' entry")
    if len(argv) == 1:
        for k, v in blobs.items():
            print(f"{len(v):>7}  {hashlib.sha256(v).hexdigest()[:16]}  {k}")
        return
    if argv[1] not in blobs:
        sys.exit(f"no such key: {argv[1]}")
    Path(argv[2]).write_bytes(blobs[argv[1]])


if __name__ == "__main__":
    main(sys.argv[1:])
