"""Write a small HFS+ volume holding one directory of files (test NAND only)."""
import struct

BLOCK = 4096
NODE = 4096
DATE = 0xC0000000  # seconds since 1904; any valid date


def _fork(size, start, count):
    ext = [(start, count)] if count else []
    return struct.pack(">QII", size, 0, count) + b"".join(
        struct.pack(">II", *(ext[i] if i < len(ext) else (0, 0))) for i in range(8)
    )


def _name(s):
    return struct.pack(">H", len(s)) + s.encode("utf-16-be")


def _node(kind, height, records, size=NODE):
    out = bytearray(struct.pack(">IIbBHH", 0, 0, kind, height, len(records), 0))
    offs = []
    for r in records:
        offs.append(len(out))
        out += r
    offs.append(len(out))
    table = b"".join(struct.pack(">H", o) for o in reversed(offs))
    assert len(out) + len(table) <= size, "records do not fit one node"
    return bytes(out) + b"\0" * (size - len(out) - len(table)) + table


def _tree(nodes, records, max_key, attrs):
    """A B-tree file of `nodes` nodes whose only leaf (if any) is node 1."""
    has = 1 if records else 0
    head = struct.pack(">HIIIIHHIIHIBBI", has, has, len(records), has, has, NODE, max_key,
                       nodes, nodes - 1 - has, 0, nodes * NODE, 0, 0xCF if max_key > 10 else 0, attrs)
    head += b"\0" * 64
    used = bytes([0xC0 if has else 0x80])
    bitmap = used + b"\0" * (NODE - 256 - 1)
    data = _node(1, 0, [head, b"\0" * 128, bitmap])
    if has:
        data += _node(-1, 1, records)
    return data + b"\0" * (nodes * NODE - len(data))


def build(out, directory, files, spare_bytes=64 << 20):
    """files: [(name, path)]. Returns the volume size. `out` is a seekable file."""
    files = sorted(files, key=lambda f: f[0].lower())
    sizes = [p.stat().st_size for _, p in files]
    need = sum(-(-s // BLOCK) for s in sizes)
    total = need + 64 + spare_bytes // BLOCK
    alloc_blocks = -(-total // (8 * BLOCK))
    pos = 1
    alloc_at, pos = pos, pos + alloc_blocks
    ext_at, pos = pos, pos + 8
    cat_at, pos = pos, pos + 16

    perms = struct.pack(">IIBBHI", 0, 0, 0, 0, 0, 0)

    def folder(ident, valence):
        p = struct.pack(">IIBBHI", 0, 0, 0, 0, 0o40755, 1)
        return struct.pack(">HHII5I", 1, 0, valence, ident, *[DATE] * 5) + p + b"\0" * 40

    def record(parent, name, body):
        key = struct.pack(">I", parent) + _name(name)
        return (parent, name.lower()), struct.pack(">H", len(key)) + key + body

    vol, d = "Data", 16
    recs = [
        record(1, vol, folder(2, 1)),
        record(2, "", struct.pack(">HHI", 3, 0, 1) + _name(vol)),
        record(2, directory, folder(d, len(files))),
        record(d, "", struct.pack(">HHI", 3, 0, 2) + _name(directory)),
    ]
    for i, ((name, path), size) in enumerate(zip(files, sizes)):
        ident, count = d + 1 + i, -(-size // BLOCK)
        p = struct.pack(">IIBBHI", 0, 0, 0, 0, 0o100644, 1)
        body = struct.pack(">HHII5I", 2, 2, 0, ident, *[DATE] * 5) + p + b"\0" * 40
        recs.append(record(d, name, body + _fork(size, pos, count) + _fork(0, 0, 0)))
        recs.append(record(ident, "", struct.pack(">HHI", 4, 0, d) + _name(name)))
        out.seek(pos * BLOCK)
        with open(path, "rb") as f:
            while chunk := f.read(1 << 20):
                out.write(chunk)
        pos += count
    recs = [r for _, r in sorted(recs, key=lambda r: r[0])]

    bitmap = bytearray(alloc_blocks * BLOCK)
    for b in list(range(pos)) + [total - 1]:
        bitmap[b // 8] |= 0x80 >> (b % 8)
    out.seek(alloc_at * BLOCK)
    out.write(bitmap)
    out.write(_tree(8, [], 10, 2))
    out.write(_tree(16, recs, 516, 6))

    head = struct.pack(">HHI4sI", 0x482B, 4, 0x100, b"10.0", 0)
    head += struct.pack(">4I", DATE, DATE, 0, DATE)
    head += struct.pack(">IIII", len(files), 1, BLOCK, total)
    head += struct.pack(">IIII", total - pos - 1, pos, BLOCK, BLOCK)
    head += struct.pack(">IIQ", d + 1 + len(files), 1, 1) + b"\0" * 32
    head += _fork(alloc_blocks * BLOCK, alloc_at, alloc_blocks)
    head += _fork(8 * NODE, ext_at, 8) + _fork(16 * NODE, cat_at, 16) + _fork(0, 0, 0) * 2
    assert len(head) == 512
    out.seek(1024)
    out.write(head)
    out.seek(total * BLOCK - 1024)
    out.write(head)
    out.truncate(total * BLOCK)
    return total * BLOCK
