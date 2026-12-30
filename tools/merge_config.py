#!/usr/bin/env python3
"""Merge a kernel config fragment into a defconfig, checking symbols exist.

usage: merge_config.py KERNEL_TREE BASE_DEFCONFIG FRAGMENT OUTPUT
       merge_config.py --check FINAL_CONFIG FRAGMENT

--check fails if "make oldconfig" dropped an option the fragment asks for.
"""
import re
import sys
from pathlib import Path

LINE = re.compile(r"^(?:CONFIG_(\w+)=(.*)|# CONFIG_(\w+) is not set)$")


def parse(text):
    out = {}
    for line in text.splitlines():
        m = LINE.match(line.strip())
        if m:
            out[m[1] or m[3]] = m[2] if m[1] else None
    return out


def kconfig_symbols(tree):
    syms = set()
    for f in Path(tree).rglob("Kconfig*"):
        if f.is_file():
            syms.update(re.findall(r"^\s*(?:menu)?config\s+(\w+)", f.read_text(errors="replace"), re.M))
    return syms


def main(tree, base, fragment, output):
    frag = parse(Path(fragment).read_text())
    unknown = sorted(set(frag) - kconfig_symbols(tree))
    if unknown:
        sys.exit("unknown symbols in fragment: " + ", ".join(unknown))
    merged = {**parse(Path(base).read_text()), **frag}
    Path(output).write_text("".join(
        f"CONFIG_{k}={v}\n" if v is not None else f"# CONFIG_{k} is not set\n"
        for k, v in merged.items()))
    print(f"{output}: {len(merged)} symbols, {len(frag)} from fragment")


def check(final, fragment):
    have = parse(Path(final).read_text())
    lost = [k for k, v in parse(Path(fragment).read_text()).items() if have.get(k) != v]
    if lost:
        sys.exit("not honoured by Kconfig: " + ", ".join(lost))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--check":
        sys.exit(check(*sys.argv[2:]))
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
