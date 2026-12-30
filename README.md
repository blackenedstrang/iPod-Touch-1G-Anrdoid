# Android on the iPod touch 1G

A port of Android 2.2 to the first iPod touch (iPod1,1 / N45AP), built from the
iDroid project's kernel and bootloader and Google's stock ARMv5 system image.

**Status: boots from the openiBoot menu to a usable Android home screen in an
emulated iPod touch 1G.** It has not run on a real iPod yet, and Wi-Fi, sound and
sleep do not work. Details: [docs/plan.md](docs/plan.md).

![Android 2.2 home screen on the emulated iPod](docs/images/emulator-home.png)

- [spec.md](spec.md): goal, decisions, requirements, acceptance
- [docs/hardware.md](docs/hardware.md): device and driver map
- [docs/plan.md](docs/plan.md): milestones, status, next steps
- **[docs/install.md](docs/install.md): setup guide for a Mac and a Windows PC**

## Build

Linux x86-64 with git, curl, perl, make, gcc, scons, e2fsprogs, Python 3.9+ and
the libpng, zlib and OpenSSL headers.

    scripts/fetch.sh     # pinned sources into work/, about 1 GB
    scripts/build.sh     # images into out/
    scripts/package.sh   # one file to carry to the Mac

Android images only: `python3 tools/build_android.py work/sdk.zip out`.
Tests: `python3 -m unittest discover -s tests`.

## Run in the emulator

    scripts/build_qemu.sh                   # samhenrigold/qemu-ios with our patch
    scripts/emulate.sh -display gtk         # add any QEMU options

The emulator also needs ninja, pkg-config and the glib and pixman headers. No
Apple code is used: a small shim enters the kernel in place of iBoot
(`BOOT=openiboot` runs the real bootloader instead), and `tools/make_nand.py`
writes the flash contents. The first start takes about 10
seconds longer. To discard changes made by Android, delete `work/emu/overlay`.

## Licences

This repository is MIT, except `patches/kernel` (GPL-2.0),
`patches/openiboot` (GPL-3.0) and `patches/qemu-ios` (GPL-2.0), which modify
works under those licences. No Apple or Google binaries are included.
