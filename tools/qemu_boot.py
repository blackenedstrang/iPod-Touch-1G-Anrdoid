#!/usr/bin/env python3
"""Write the files that make qemu-ios (-M iPod-Touch-1G) enter our kernel
directly: a small shim in place of iBoot, ATAGs, and blank bootrom/NOR.
Addresses and tags follow openiBoot's boot_linux(). No Apple code is used."""
import argparse
import gzip
import pathlib
import stat
import struct

from ipt1g import cpio

MACHINE = 1506  # APPLE_IPHONE, the only machine the kernel registers
RAM = 0x08000000  # where the emulator loads; the CPU sees the same RAM at 0
TAGS, KERNEL, INITRD = 0x100, 0x00800000, 0x06000000


def tag(ident, payload=b""):
    payload += b"\0" * (-len(payload) % 4)
    return struct.pack("<II", 2 + len(payload) // 4, ident) + payload


def atags(cmdline, initrd_size):
    return (
        tag(0x54410001, struct.pack("<III", 1, 4096, 0))  # CORE
        + tag(0x54410002, struct.pack("<II", 0x08000000, 0))  # MEM: size, start
        + tag(0x54420005, struct.pack("<II", INITRD, initrd_size))  # INITRD2
        + tag(0x54410009, cmdline.encode() + b"\0")  # CMDLINE
        + struct.pack("<II", 0, 0)  # NONE
    )


def shim():
    code = (
        0xE892000A,  # ldm r2, {r1, r3}
        0xE5831000,  # str r1, [r3]     -> 16-bit window, as openiBoot leaves it
        0xE3A00000,  # mov r0, #0
        0xE5921008,  # ldr r1, [r2, #8]
        0xE592300C,  # ldr r3, [r2, #12]
        0xE3A02C01,  # mov r2, #0x100   -> TAGS
        0xE12FFF13,  # bx r3
    )
    data = (0x00010300, 0x3890005C, MACHINE, KERNEL)
    # add r2, pc, #n: pc reads two instructions ahead of the first one
    code = (0xE28F2000 | (4 * len(code) - 4),) + code
    return struct.pack(f"<{len(code) + len(data)}I", *code, *data)


def touch_firmware():
    """A placeholder upload. The emulated controller checks the framing only."""
    def total(b):
        return sum(b) & 0xFFFF
    head = struct.pack(">HHH", 1, 0, 0x40)  # one word, to 0x400000 (middle-endian)
    return b"\x18\xe1\x30\x01" + head + struct.pack(">H", total(head)) + bytes(8)


def initrd(image):
    """The ramdisk plus the touch firmware, as a second archive."""
    path = "system/etc/firmware/zephyr2.bin"
    extra = {path: cpio.Entry(path, stat.S_IFREG | 0o644, touch_firmware())}
    return image + bytes(-len(image) % 4) + gzip.compress(cpio.write(extra), mtime=0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("zimage", type=pathlib.Path)
    p.add_argument("initrd", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    p.add_argument("--cmdline", required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "shim.bin").write_bytes(shim())
    ramdisk = initrd(a.initrd.read_bytes())
    (a.out / "initrd.gz").write_bytes(ramdisk)
    (a.out / "atags.bin").write_bytes(atags(a.cmdline, len(ramdisk)))
    (a.out / "bootrom.bin").write_bytes(b"\0" * 0x10000)
    nor = a.out / "nor.bin"
    if not nor.exists():
        nor.write_bytes(b"\xff" * 0x100000)
    loads = ((a.out / "atags.bin", TAGS), (a.zimage, KERNEL), (a.out / "initrd.gz", INITRD))
    print(" ".join(f"-device loader,file={f},addr={RAM + at:#x},force-raw=on" for f, at in loads))


if __name__ == "__main__":
    main()
