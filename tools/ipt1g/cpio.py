"""Minimal reader/writer for the SVR4 "newc" cpio format used by initramfs images."""
import stat
from dataclasses import dataclass

MAGIC = b"070701"


@dataclass
class Entry:
    name: str
    mode: int
    data: bytes = b""
    uid: int = 0
    gid: int = 0
    rmajor: int = 0
    rminor: int = 0


def _pad(n):
    return -n % 4


def read(blob):
    """Return {name: Entry} for a decompressed newc archive."""
    out, pos = {}, 0
    while True:
        if blob[pos:pos + 6] != MAGIC:
            raise ValueError(f"bad cpio magic at offset {pos}")
        f = [int(blob[pos + 6 + 8 * i:pos + 14 + 8 * i], 16) for i in range(13)]
        _ino, mode, uid, gid, _nlink, _mtime, size, _dmaj, _dmin, rmaj, rmin, nsize, _chk = f
        pos += 110
        name = blob[pos:pos + nsize - 1].decode("utf-8")
        pos += nsize
        pos += _pad(pos)
        if name == "TRAILER!!!":
            return out
        data = blob[pos:pos + size]
        if len(data) != size:
            raise ValueError(f"truncated cpio entry {name!r}")
        pos += size
        pos += _pad(pos)
        name = name.lstrip("/")
        if ".." in name.split("/"):
            raise ValueError(f"unsafe path in archive: {name!r}")
        if name not in ("", "."):
            out[name] = Entry(name, mode, data, uid, gid, rmaj, rmin)


def write(entries):
    """Serialise entries (dict or iterable of Entry). Output is deterministic."""
    items = list(entries.values()) if isinstance(entries, dict) else list(entries)
    items.sort(key=lambda e: e.name)
    out = bytearray()

    def emit(e, ino):
        name = e.name.encode() + b"\0"
        nlink = 2 if stat.S_ISDIR(e.mode) else 1
        fields = (ino, e.mode, e.uid, e.gid, nlink, 0, len(e.data), 0, 0,
                  e.rmajor, e.rminor, len(name), 0)
        out.extend(MAGIC + b"".join(b"%08x" % v for v in fields) + name)
        out.extend(b"\0" * _pad(len(out)))
        out.extend(e.data)
        out.extend(b"\0" * _pad(len(out)))

    for i, e in enumerate(items, 1):
        emit(e, i)
    emit(Entry("TRAILER!!!", 0), 0)
    out.extend(b"\0" * (-len(out) % 512))
    return bytes(out)
