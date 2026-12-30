"""Read-only parser for mkyaffs2image output (2048-byte chunks + 64-byte spare).

Emulator system images are laid out this way: every object is a header chunk
(chunk id 0) followed by its data chunks, with packed tags in the spare area.
"""
import stat
import struct
from dataclasses import dataclass

CHUNK, SPARE = 2048, 64
FILE, SYMLINK, DIR, HARDLINK, SPECIAL = 1, 2, 3, 4, 5
ROOT_ID = 1


@dataclass
class Node:
    path: str
    kind: int
    mode: int
    uid: int
    gid: int
    data: bytes = b""
    target: str = ""


def _cstr(raw):
    return raw.split(b"\0", 1)[0].decode("utf-8")


def read(blob):
    """Return {path: Node}, paths relative to the filesystem root."""
    rec = CHUNK + SPARE
    if len(blob) % rec:
        raise ValueError("size is not a multiple of 2112: not a 2K-page yaffs2 image")
    objs, chunks = {}, {}
    for off in range(0, len(blob), rec):
        _seq, oid, cid, nbytes = struct.unpack_from("<4I", blob, off + CHUNK)
        if oid == 0xFFFFFFFF:
            continue
        if cid:
            if nbytes > CHUNK:
                raise ValueError(f"bad chunk length {nbytes} at {off:#x}")
            chunks.setdefault(oid, {})[cid] = blob[off:off + nbytes]
            continue
        h = blob[off:off + CHUNK]
        kind, parent = struct.unpack_from("<2I", h, 0)
        mode, uid, gid = struct.unpack_from("<3I", h, 268)
        size, equiv = struct.unpack_from("<2I", h, 292)
        objs[oid] = dict(kind=kind, parent=parent, name=_cstr(h[10:266]), mode=mode,
                         uid=uid, gid=gid, size=size, equiv=equiv, 
                         # mkyaffs2image leaves the alias field 0xff-filled on non-symlinks
                         alias=_cstr(h[300:460]) if kind == SYMLINK else "")

    def path_of(oid):
        parts, seen = [], set()
        while oid != ROOT_ID:
            if oid in seen or oid not in objs:
                raise ValueError(f"broken parent chain at object {oid}")
            seen.add(oid)
            name = objs[oid]["name"]
            if name in ("", ".", "..") or "/" in name:
                raise ValueError(f"unsafe name in image: {name!r}")
            parts.append(name)
            oid = objs[oid]["parent"]
        return "/".join(reversed(parts))

    def content(oid):
        o = objs[oid]
        cs = chunks.get(oid, {})
        data = b"".join(cs[i] for i in sorted(cs))
        if len(data) != o["size"] or sorted(cs) != list(range(1, len(cs) + 1)):
            raise ValueError(f"object {oid} ({o['name']}): expected {o['size']} bytes, got {len(data)}")
        return data

    out = {}
    for oid, o in objs.items():
        if oid == ROOT_ID:
            continue
        p, kind, src = path_of(oid), o["kind"], o
        data, target = b"", ""
        if kind == HARDLINK:
            src = objs[o["equiv"]]
            kind, data = FILE, content(o["equiv"])
        elif kind == FILE:
            data = content(oid)
        elif kind == SYMLINK:
            target = o["alias"]
        elif kind != DIR:
            raise ValueError(f"{p}: unsupported object type {kind}")
        out[p] = Node(p, kind, stat.S_IMODE(src["mode"]), src["uid"], src["gid"], data, target)
    return out
