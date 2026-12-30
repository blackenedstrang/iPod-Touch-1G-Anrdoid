"""Run with: python3 -m unittest discover -s tests (needs e2fsprogs)."""
import gzip
import os
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import extract_touch_fw as touch  # noqa: E402
from ipt1g import android, cpio, extfs, yaffs2  # noqa: E402

DEVICE = ROOT / "device/ipt1g"
INIT_RC = """on init
    mount yaffs2 mtd@system /system
    mount yaffs2 mtd@system /system ro remount
    mount yaffs2 mtd@userdata /data nosuid nodev
    mount yaffs2 mtd@cache /cache nosuid nodev
service ril-daemon /system/bin/rild
    user root
"""


def yaffs_obj(oid, kind, name, parent=1, data=b"", target="", mode=0o644, uid=0, gid=0, equiv=0):
    h = bytearray(b"\xff" * 2048)
    struct.pack_into("<2I", h, 0, kind, parent)
    h[10:266] = name.encode().ljust(256, b"\0")
    struct.pack_into("<3I", h, 268, mode, uid, gid)
    struct.pack_into("<2I", h, 292, len(data) if kind == yaffs2.FILE else 0xFFFFFFFF, equiv)
    if target:
        h[300:460] = target.encode().ljust(160, b"\0")

    def chunk(body, cid, n):
        return bytes(body).ljust(2048, b"\xff") + struct.pack("<4I", 0x1000, oid, cid, n).ljust(64, b"\xff")

    out = chunk(h, 0, 0xFFFF)
    for i in range(0, len(data), 2048):
        out += chunk(data[i:i + 2048], i // 2048 + 1, len(data[i:i + 2048]))
    return out


class Cpio(unittest.TestCase):
    def test_roundtrip(self):
        e = {"a": cpio.Entry("a", stat.S_IFREG | 0o644, b"xyz", 1, 2), "d": cpio.Entry("d", stat.S_IFDIR | 0o755)}
        self.assertEqual(cpio.read(cpio.write(e)), e)

    def test_rejects_traversal(self):
        with self.assertRaises(ValueError):
            cpio.read(cpio.write([cpio.Entry("../x", stat.S_IFREG)]))


class Yaffs(unittest.TestCase):
    def test_tree(self):
        big = os.urandom(5000)
        img = (yaffs_obj(1, yaffs2.DIR, "") + yaffs_obj(257, yaffs2.DIR, "bin", mode=0o755)
               + yaffs_obj(258, yaffs2.FILE, "sh", 257, big, mode=0o755, gid=2000)
               + yaffs_obj(259, yaffs2.SYMLINK, "ls", 257, target="toolbox")
               + yaffs_obj(260, yaffs2.HARDLINK, "sh2", equiv=258))
        n = yaffs2.read(img)
        self.assertEqual((n["bin/sh"].data, n["bin/sh"].gid, n["bin/sh"].mode), (big, 2000, 0o755))
        self.assertEqual(n["bin/ls"].target, "toolbox")
        self.assertEqual(n["sh2"].data, big)

    def test_truncated_file_is_an_error(self):
        img = yaffs_obj(1, yaffs2.DIR, "") + yaffs_obj(257, yaffs2.FILE, "f", data=b"a" * 4000)
        with self.assertRaises(ValueError):
            yaffs2.read(img[:-2112])


class Android(unittest.TestCase):
    def test_init_rc(self):
        rc = android.patch_init_rc(INIT_RC)
        self.assertNotIn("yaffs2", rc)
        self.assertEqual(rc.count("/system ro"), 1)
        self.assertLess(rc.index("hfsplus"), rc.index("loop@"))
        self.assertIn("rild\n    disabled", rc)

    def test_init_rc_without_mounts_is_an_error(self):
        with self.assertRaises(ValueError):
            android.patch_init_rc("on init\n")

    def test_props(self):
        self.assertEqual(android.patch_props("a=1\nb=2\n", "# c\nb=3\nc=4\n"), "a=1\nb=3\nc=4\n")

    def test_ramdisk_serves_firmware_before_system_is_mounted(self):
        stock = {"init.rc": cpio.Entry("init.rc", stat.S_IFREG | 0o750, INIT_RC.encode())}
        rd = android.build_ramdisk(stock, DEVICE, {"zephyr2.bin": b"fw"})
        self.assertEqual(rd["etc"].data, b"/system/etc")
        self.assertEqual(rd["system/etc/firmware/zephyr2.bin"].data, b"fw")

    def test_menu_lst_is_safe_for_openiboot(self):
        # 0.3 aborts the menu on any failing line and drops an unterminated last one.
        text = (DEVICE / "menu.lst").read_text()
        self.assertTrue(text.endswith("\n"))
        for line in text.splitlines():
            self.assertRegex(line, r"^(title|auto|machine_id|kernel|initrd)\b")
        self.assertIn(f"androidboot.hardware=ipt1g", text)


class TouchFirmware(unittest.TestCase):
    PLIST = {"A": {"Constructed Firmware": b"old", "Version": "0x0026"},
             "B": {"Constructed Firmware": b"new", "Version": "0x0033"}}

    def test_picks_the_1g_entry(self):
        self.assertEqual(touch.pick(list(touch.find(self.PLIST))), b"new")
        keyed = {"0x0033": {"Constructed Firmware": b"k"}, "0x0049": {"Constructed Firmware": b"x"}}
        self.assertEqual(touch.pick(list(touch.find(keyed))), b"k")
        self.assertEqual(touch.pick(list(touch.find(self.PLIST)), "/A/Constructed Firmware"), b"old")

    def test_ambiguous_is_an_error(self):
        blobs = list(touch.find({"A": {"Constructed Firmware": b"a"}, "B": {"Constructed Firmware": b"b"}}))
        self.assertRaises(LookupError, touch.pick, blobs)

    def test_added_archive_follows_the_ramdisk(self):
        out = touch.add_to_ramdisk(gzip.compress(b"base"), b"fw")
        self.assertTrue(out.startswith(gzip.compress(b"base")[:4]))
        second = gzip.decompress(out[out.rindex(b"\x1f\x8b\x08"):])
        self.assertEqual(cpio.read(second)[touch.TARGET].data, b"fw")


class ExtFs(unittest.TestCase):
    def test_ownership_and_modes(self):
        nodes = {"d": yaffs2.Node("d", yaffs2.DIR, 0o771, 1000, 1000),
                 "d/f": yaffs2.Node("d/f", yaffs2.FILE, 0o640, 0, 2000, b"hi")}
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, "x.img")
            extfs.make(p, 8, "x", nodes, journal=True)

            def dbg(cmd):
                return subprocess.run(["debugfs", "-R", cmd, str(p)], capture_output=True, text=True).stdout

            self.assertRegex(dbg("stat /d"), r"Mode:\s+0771")
            self.assertRegex(dbg("stat /d/f"), r"Mode:\s+0640[\s\S]*Group:\s+2000")
            self.assertEqual(dbg("cat /d/f"), "hi")


if __name__ == "__main__":
    unittest.main()
