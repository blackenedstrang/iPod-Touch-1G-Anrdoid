"""Create ext2/ext3 images Linux 2.6.32 can mount, without needing root."""
import os
import subprocess
import tempfile
from pathlib import Path

from .yaffs2 import DIR, SYMLINK

# Only features the 2.6.32 drivers know.
FEATURES = "none,filetype,sparse_super,large_file"


def _run(*cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} failed: {r.stderr.strip()}")
    return r


def make(path, size_mb, label, nodes=None, journal=False):
    path = Path(path)
    path.unlink(missing_ok=True)
    feats = FEATURES + (",has_journal" if journal else "")
    base = ["mke2fs", "-q", "-F", "-t", "ext3" if journal else "ext2", "-O", feats, "-I", "128",
            "-b", "4096", "-m", "0", "-L", label, "-E", "root_owner=0:0"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp, "root")
        root.mkdir()
        fixes = []
        for rel in sorted(nodes or {}):
            n, dst = nodes[rel], root / rel
            if n.kind == DIR:
                dst.mkdir(mode=0o755)
            elif n.kind == SYMLINK:
                os.symlink(n.target, dst)
            else:
                dst.write_bytes(n.data)
            if any(c.isspace() or c == '"' for c in rel):
                raise ValueError(f"unsupported character in {rel!r}")
            fmt = {DIR: 0o040000, SYMLINK: 0o120000}.get(n.kind, 0o100000)
            perm = 0o777 if n.kind == SYMLINK else n.mode
            fixes += [f"set_inode_field /{rel} uid {n.uid}", f"set_inode_field /{rel} gid {n.gid}",
                      f"set_inode_field /{rel} mode 0{fmt | perm:o}"]
        _run(*base, "-d", str(root), str(path), f"{size_mb}M")
        if fixes:
            script = Path(tmp, "fix")
            script.write_text("\n".join(fixes) + "\n")
            r = _run("debugfs", "-w", "-f", str(script), str(path))
            errors = [l for l in r.stderr.splitlines() if not l.startswith("debugfs ")]
            if errors:
                raise RuntimeError("debugfs: " + "; ".join(errors[:3]))
    _run("e2fsck", "-fn", str(path))
