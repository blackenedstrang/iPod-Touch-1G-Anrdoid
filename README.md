# Android on the iPod touch 1G

A port of Android 2.2 to the first iPod touch (iPod1,1 / N45AP), built from the
iDroid project's kernel and bootloader and Google's stock ARMv5 system image.

**Status: does not boot yet.** The Android images build and pass their checks.
The kernel and bootloader changes are written but not compiled, and nothing has
run on an emulator or an iPod. Details: [docs/plan.md](docs/plan.md).

- [spec.md](spec.md): goal, decisions, requirements, acceptance
- [docs/hardware.md](docs/hardware.md): device and driver map
- [docs/plan.md](docs/plan.md): milestones, status, next steps
- [docs/install.md](docs/install.md): procedure for a real device (not ready)

## Build

Linux x86-64 with git, curl, perl, make, gcc, scons, e2fsprogs, Python 3.9+ and
the libpng, zlib and OpenSSL headers.

    scripts/fetch.sh     # pinned sources into work/, about 1 GB
    scripts/build.sh     # images into out/

Android images only: `python3 tools/build_android.py work/sdk.zip out`.
Tests: `python3 -m unittest discover -s tests`.

## Licences

This repository is MIT, except `patches/kernel` (GPL-2.0) and
`patches/openiboot` (GPL-3.0), which modify works under those licences. No Apple
or Google binaries are included.
