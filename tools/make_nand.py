#!/usr/bin/env python3
"""Build a flash directory for qemu-ios holding an MBR and an HFS+ media
partition with idroid/<files>, as openiBoot and the kernel find it on an iPod.

The layout is what the iDroid kernel's vfl.c/ftl.c mount: 8 banks of 4096
blocks of 128 pages, 2048+64 bytes. No Apple data is involved."""
import argparse
import pathlib
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ipt1g import hfsplus  # noqa: E402

BANKS, BLOCKS, PPB, PAGE = 8, 4096, 128, 2048  # chip ID A514D3AD
SUBLK = BANKS * PPB
USER = 3872  # user superblocks
FIRST = BLOCKS - USER - 28 + 5  # physical block of FTL block 0 (field_4)
CTRL = USER + 20  # FTL control blocks: CTRL..CTRL+2, after 20 free ones
FREE = 0xFFFF


class Nand:
    def __init__(self, root):
        self.root = root
        for b in range(BANKS):
            (root / f"bank{b}").mkdir(parents=True)

    def raw(self, bank, page, data, spare):
        spare += b"\xff" * (64 - len(spare))
        (self.root / f"bank{bank}" / f"{page}.page").write_bytes(data.ljust(PAGE, b"\0") + spare)

    def ftl(self, block, page, data, spare):
        self.raw(page % BANKS, (block + FIRST) * PPB + page // BANKS, data, spare)


def meta(usn, kind, idx=0):
    return struct.pack("<IHBBBBBB", usn, idx, 0xFF, 0xFF, 0xFF, kind, 0xFF, 0xFF)


def vfl_context():
    c = bytearray(PAGE)
    struct.pack_into("<I3H", c, 0, 1, CTRL, CTRL + 1, CTRL + 2)
    struct.pack_into("<IHH", c, 0x0C, 0xFFFFFFF0, 0, 8)  # usnDec, active block, next page
    # The last block holds the bad-block table, so the FTL block that would live
    # there is remapped to the first reserved block. One flag covers 8 blocks.
    struct.pack_into("<HHHH", c, 0x1A, 1, 5, FIRST - 5, BLOCKS - 1)
    c[0x688:0x688 + 0x11A] = b"\xff" * 0x11A
    c[0x688 + (BLOCKS - 1) // 64] &= ~(0x80 >> ((BLOCKS - 1) // 8 % 8))
    struct.pack_into("<4HH", c, 0x7A2, 1, 2, 3, 4, 0x334)
    words = struct.unpack_from("<510I", c)
    x = (sum(words) + 0xAABBCCDD) & 0xFFFFFFFF
    y = 0xAABBCCDD
    for w in words:
        y ^= w
    struct.pack_into("<II", c, 0x7F8, x, y)
    return bytes(c)


def write_system_area(nand):
    ident = struct.pack("<I", 0x43303033)
    raw_spare = b"\0" * 64
    nand.raw(0, 0, ident, raw_spare)
    bbt = b"DEVICEINFOBBT\0\0\0".ljust(0x34, b"\0") + struct.pack("<I", BLOCKS // 8) + b"\xff" * (BLOCKS // 8)
    ctx = vfl_context()
    for bank in range(BANKS):
        nand.raw(bank, (BLOCKS - 1) * PPB, bbt, raw_spare)
        for copy in range(8):
            spare = bytearray(meta(0xFFFFFFF0, 0x80))
            spare[8] = 0
            nand.raw(bank, PPB + copy, ctx, bytes(spare))


def write_ftl_context(nand):
    page = 0
    usn = 0xFFFFFFF0

    def table(data, kind):
        nonlocal page, usn
        at = []
        for i in range(0, len(data), PAGE):
            nand.ftl(CTRL, page, data[i:i + PAGE], meta(usn, kind, i // PAGE))
            at.append(CTRL * SUBLK + page)
            page, usn = page + 1, usn - 1
        return at

    blocks = USER + 23
    maps = table(struct.pack(f"<{USER}H", *range(USER)), 0x44)
    offsets = table(b"\xff" * (SUBLK * 17 * 2), 0x45)
    erases = table(b"\1\0" * blocks, 0x46)
    reads = table(b"\0\0" * blocks, 0x49)

    c = bytearray(PAGE)
    struct.pack_into("<IIHHH", c, 0, usn, 2, 20, 0, 0)
    struct.pack_into("<20H", c, 0x0E, *range(USER, USER + 20))
    for at, pages in ((0x38, maps), (0x80, erases), (0x110, offsets), (0x320, reads)):
        struct.pack_into(f"<{len(pages)}I", c, at, *pages)
    for i in range(18):
        struct.pack_into("<IHHIHHI", c, 0x1A4 + i * 20, 0, FREE, FREE, 0, 0, 0, 1)
    struct.pack_into("<3H", c, 0x312, CTRL, CTRL + 1, CTRL + 2)
    struct.pack_into("<II", c, 0x318, CTRL * SUBLK + page, 1)  # this page; clean
    c[0x3B4:0x3C8] = b"\xff" * 20
    struct.pack_into("<II", c, 0x7F8, 0x46560001, 0xB9A9FFFE)
    nand.ftl(CTRL, page, bytes(c), meta(usn, 0x43))


def mbr(parts):
    """Sectors here are 2048-byte flash pages, as on the device."""
    s = bytearray(PAGE)
    for i, (start, count) in enumerate(parts):
        struct.pack_into("<B3sB3sII", s, 446 + 16 * i, 0, b"\xfe\xff\xff", 0xAF, b"\xfe\xff\xff", start, count)
    s[510:512] = b"\x55\xaa"
    return bytes(s)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=pathlib.Path)
    p.add_argument("files", nargs="+", type=pathlib.Path)
    p.add_argument("--menu", type=pathlib.Path, help="/boot/menu.lst for openiBoot on the system volume")
    a = p.parse_args()
    if a.out.exists():
        shutil.rmtree(a.out)
    nand = Nand(a.out)
    write_system_area(nand)
    write_ftl_context(nand)

    def user(lpn, data):
        nand.ftl(lpn // SUBLK, lpn % SUBLK, data, struct.pack("<IIBBBB", lpn, 1, 0xFF, 0x40, 0xFF, 0xFF))

    with tempfile.TemporaryFile(dir=a.out) as vol:
        size = hfsplus.build(vol, "idroid", [(f.name, f) for f in a.files])
        start = 63 + 1024  # partition 1 stands in for the iPhone OS system volume
        user(0, mbr([(63, 1024), (start, size // PAGE)]))
        vol.seek(0)
        for i in range(size // PAGE):
            user(start + i, vol.read(PAGE))
        if a.menu:
            vol.seek(0)
            vol.truncate()
            size0 = hfsplus.build(vol, "boot", [("menu.lst", a.menu)], spare_bytes=1 << 20)
            assert size0 <= 1024 * PAGE
            vol.seek(0)
            for i in range(size0 // PAGE):
                user(63 + i, vol.read(PAGE))
    print(f"{a.out}: {size >> 20} MB media partition at page {start}")


if __name__ == "__main__":
    main()
