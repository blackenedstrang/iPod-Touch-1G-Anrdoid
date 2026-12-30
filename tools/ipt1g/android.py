"""Turn the stock Android SDK images into an iPod touch 1G userspace."""
import re
import stat

from .cpio import Entry
from .yaffs2 import DIR, FILE, SYMLINK, Node

# iOS mounts its media partition at /private/var; Android sees it at /ipod.
HOST_DIR = "/ipod/idroid"
MOUNTS = {
    "system": f"mount ext2 loop@{HOST_DIR}/system.img /system ro",
    "userdata": f"mount ext3 loop@{HOST_DIR}/userdata.img /data nosuid nodev",
    "cache": f"mount ext3 loop@{HOST_DIR}/cache.img /cache nosuid nodev",
}
# "nometa" is ours (patches/kernel/0007): write file data only, never change the
# volume's own structures. The images are preallocated, so that is enough.
MEDIA_MOUNT = "mount hfsplus /dev/block/nand0p2 /ipod noatime nometa"
DISABLED_SERVICES = ("ril-daemon", "dbus", "flash_recovery")


def patch_init_rc(text):
    """Replace the MTD mounts and keep phone/Bluetooth daemons from starting."""
    out, seen = [], set()
    for line in text.splitlines():
        m = re.match(r"\s*mount yaffs2 mtd@(\w+) \S+(.*)$", line)
        if m:
            name = m[1]
            if name in seen:  # the "ro remount" of /system
                continue
            if not seen:
                out.append(f"    {MEDIA_MOUNT}")
            seen.add(name)
            out.append(f"    {MOUNTS[name]}")
            continue
        out.append(line)
        m = re.match(r"service (\S+) ", line)
        if m and m[1] in DISABLED_SERVICES:
            out.append("    disabled")
    if seen != set(MOUNTS):
        raise ValueError(f"init.rc: expected yaffs2 mounts {sorted(MOUNTS)}, found {sorted(seen)}")
    return "\n".join(out) + "\n"


def patch_props(text, overrides):
    """Set key=value pairs in place; append the ones that are missing."""
    todo = dict(l.split("=", 1) for l in overrides.splitlines() if l and not l.startswith("#"))
    out = []
    for line in text.splitlines():
        key = line.split("=", 1)[0]
        if "=" in line and key in todo:
            line = f"{key}={todo.pop(key)}"
        out.append(line)
    return "\n".join(out + [f"{k}={v}" for k, v in todo.items()]) + "\n"


def build_ramdisk(entries, device, firmware):
    """entries: cpio dict of the stock ramdisk. firmware: {name: bytes}."""
    e = dict(entries)
    e.pop("init.goldfish.rc", None)
    e["init.rc"] = Entry("init.rc", e["init.rc"].mode,
                         patch_init_rc(e["init.rc"].data.decode()).encode())
    e["init.ipt1g.rc"] = Entry("init.ipt1g.rc", stat.S_IFREG | 0o750,
                               (device / "init.ipt1g.rc").read_bytes())
    e["ipod"] = Entry("ipod", stat.S_IFDIR | 0o755)
    # init serves firmware from /etc/firmware, and the touch driver asks before
    # /system is mounted: provide the path in the ramdisk as well.
    e["etc"] = Entry("etc", stat.S_IFLNK | 0o777, b"/system/etc")
    for d in ("system/etc", "system/etc/firmware"):
        e[d] = Entry(d, stat.S_IFDIR | 0o755)
    for name, data in firmware.items():
        p = f"system/etc/firmware/{name}"
        e[p] = Entry(p, stat.S_IFREG | 0o644, data)
    return e


# Programs the SDK image lacks (native/), and where they go.
NATIVE = {
    "wpa_supplicant": ("bin/wpa_supplicant", 0o755),
    "wpa_supplicant.conf": ("etc/wifi/wpa_supplicant.conf", 0o644),
    "dhcpcd.conf": ("etc/dhcpcd/dhcpcd.conf", 0o644),
    "wlan.ko": ("lib/modules/wlan.ko", 0o644),
    "lights.ipt1g.so": ("lib/hw/lights.ipt1g.so", 0o644),
}


# From AOSP's data/sounds; the SDK image's settings refer to the first eight.
SOUNDS = {
    "ui": ("effects/Effect_Tick", "effects/KeypressStandard", "effects/KeypressSpacebar", "effects/KeypressDelete",
           "effects/KeypressReturn", "effects/LowBattery", "effects/Lock", "effects/Unlock"),
    "alarms": ("Alarm_Classic", "Alarm_Beep_01", "Alarm_Beep_02", "Alarm_Beep_03", "Alarm_Buzzer"),
    "notifications": ("newwavelabs/OnTheHunt", "F1_New_SMS", "notifications/moonbeam", "notifications/pixiedust",
                      "notifications/Heaven"),
}


def build_system(nodes, device, firmware, native=None, sounds=None):
    n = dict(nodes)
    for line in (device / "remove.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            n.pop(line, None)

    def put(path, data, mode=0o644):
        n[path] = Node(path, FILE, mode, 0, 0, data)

    prop = n["build.prop"]
    put("build.prop", patch_props(prop.data.decode(),
                                  (device / "build.prop.overrides").read_text()).encode(), prop.mode)
    put("usr/keylayout/gpio-keys.kl", (device / "gpio-keys.kl").read_bytes())
    n.setdefault("etc/firmware", Node("etc/firmware", DIR, 0o755, 0, 0))
    for name, data in firmware.items():
        put(f"etc/firmware/{name}", data)
    for name, data in (native or {}).items():
        path, mode = NATIVE[name]
        parent = path.rsplit("/", 1)[0]
        n.setdefault(parent, Node(parent, DIR, 0o755, 0, 0))
        put(path, data, mode)
    for kind, names in SOUNDS.items() if sounds else ():
        n.setdefault(f"media/audio/{kind}", Node(f"media/audio/{kind}", DIR, 0o755, 0, 0))
        for name in names:
            put(f"media/audio/{kind}/{name.rsplit('/', 1)[-1]}.ogg", (sounds / f"{name}.ogg").read_bytes())
    return n


__all__ = ["build_ramdisk", "build_system", "patch_init_rc", "patch_props", "DIR", "FILE", "SYMLINK"]
