# Android on the iPod touch 1G

A port of Android 2.2 to the first iPod touch (iPod1,1 / N45AP), built from the
iDroid project's kernel and bootloader and Google's stock ARMv5 system image.

**Status: works in an emulated iPod touch 1G, from the boot menu to Wi-Fi, sound
and sleep. Nobody has run it on a real iPod yet.** Details:
[docs/status.md](docs/status.md).

| Boot menu | Home screen | Wi-Fi |
|---|---|---|
| ![openiBoot menu](docs/images/emulator-openiboot.png) | ![Android 2.2 home screen](docs/images/emulator-home.png) | ![Connected to a WPA2 network](docs/images/emulator-wifi.png) |

## Install it

1. Read the **[setup guide](docs/setup-guide.md)**. It covers a Mac and a Windows
   PC, and starts with what works and what to expect.
2. Download **[ipod-android.zip](release/ipod-android.zip)**
   ([contents and licences](release/README.md)).

## Documentation

| | |
|---|---|
| [Setup guide](docs/setup-guide.md) | Installing and using it |
| [Status](docs/status.md) | What works, how it was tested, next steps |
| [Specification](docs/spec.md) | Goal, requirements, constraints |
| [Design](docs/design.md) | How it works and why |
| [History](docs/history.md) | What was tried, what failed, lessons |
| [Hardware](docs/hardware.md) | Device and driver map |
| [Development](docs/development.md) | Building, testing, changing it |
| [AGENTS.md](AGENTS.md) | Starting point for AI coding agents |

## Build

On x86-64 Linux; details in [docs/development.md](docs/development.md).

    scripts/fetch.sh && scripts/build.sh && scripts/package.sh

## Licences

This repository is MIT, except the patches, which carry the licences of what they
modify: `patches/kernel` and `patches/qemu-ios` GPL-2.0, `patches/openiboot`
GPL-3.0, `patches/wpa_supplicant_6` BSD. The licences of the programs in the zip
are listed in [release/README.md](release/README.md). No Apple software is
included.
