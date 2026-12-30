# Design

How the port works and why. Requirements are in [spec.md](spec.md); the reasons
behind discarded options are in [history.md](history.md).

## Overview

```
iBoot (Apple, patched by the jailbreak)
  └─ openiBoot              sent over USB for each start, lives in RAM only
       └─ /boot/menu.lst    iOS | Android | Console
            └─ zImage + android.img.gz      from /private/var/idroid
                 └─ Linux 2.6.32 (iDroid)
                      └─ Android init: mounts Apple's media partition at /ipod,
                         then /system, /data and /cache from image files on it
```

Nothing on the iPod is repartitioned. Android is one directory,
`/private/var/idroid`, plus `/boot/menu.lst`.

| On the iPod | What | Written by Android |
|---|---|---|
| `zImage` | Kernel | no |
| `android.img.gz` | Ramdisk: init, `init.rc`, touch and Wi-Fi firmware | no |
| `system.img` | ext2, 96 MB, read-only | no |
| `userdata.img` | ext3, 256 MB: apps and settings | yes |
| `cache.img` | ext3, 32 MB | yes |

## Build pipeline

`scripts/fetch.sh` gets every source at the version pinned in `versions.env` and
applies `patches/`. `scripts/build.sh` produces `out/`. `scripts/package.sh`
makes `release/`.

| Part | Source | Our changes |
|---|---|---|
| Kernel | iDroid `kernel_common`, 2.6.32 | `patches/kernel`, `kernel/ipodtouch1g.fragment` |
| Bootloader | openiBoot 0.3 | `patches/openiboot` |
| Android | Google SDK platform 2.2 r03 images | Edited by `tools/ipt1g/android.py` with files from `device/ipt1g` |
| `wpa_supplicant` | AOSP `android-2.2_r1` | `patches/wpa_supplicant_6`, built by `native/build.sh` against the NDK's API 8 libraries |
| Lights module, `wlan.ko` | `native/` | ours |
| Sounds | AOSP `android-2.2_r1` | none |
| Emulator | `samhenrigold/qemu-ios` | `patches/qemu-ios` |

No Android source tree is needed. `tools/ipt1g` reads the SDK's yaffs2 and cpio
images and writes ext2/ext3 directly, without root or mounting.

## Changes to Android

- `init.rc`: the MTD mounts become the loop mounts above; phone, Bluetooth and
  recovery services are disabled.
- `init.ipt1g.rc`, chosen by `androidboot.hardware=ipt1g`: Wi-Fi directories and
  services, brightness permission.
- `build.prop`: device name, 160 dpi, no phone, 16 MB app heap.
- `remove.txt`: apps that cannot work or waste memory.

## Storage: HFS+ without touching its structures

Linux can write HFS+ but not replay its journal, and marks the volume dirty when
it mounts it. Android would then get it read-only on the second start. The
`nometa` mount option (kernel/0007) writes only the data blocks of existing
files. The images are preallocated, so Android never needs more, and iPhone OS
finds its volume exactly as it left it. This requires a clean iPhone OS shutdown
after the images are copied.

Below HFS+ is Apple's flash translation layer (VFL/FTL), implemented by iDroid's
`ftl.c` and `vfl.c`. After a crash it rebuilds its tables by reading every page of
every block with no valid data, which is slow.

## Buttons

Android 2.2 needs Home, Back, Menu and Power; the iPod has two buttons. The
driver (`iphone_gpio_keys.c`, logic in `iphone_key_gesture.h`, tested on the host by
`tests/test_key_gesture.c`) reports:

| Button | Tap | Hold 0.6 s |
|---|---|---|
| Home | HOME | MENU |
| Sleep | BACK | POWER, until released |

Holding Sleep for about a second turns the screen off; longer opens the power
menu.

## Wi-Fi

Android 2.2 turns Wi-Fi on by loading `/system/lib/modules/wlan.ko`, starting the
`wpa_supplicant` service, and talking to it over a control socket. Then it starts
`dhcpcd`.

- The real driver (`libertas`) is built into the kernel, so `wlan.ko` is empty: it
  only has to appear in `/proc/modules`.
- `wpa_supplicant` uses the wireless extensions interface. Our patch adds the
  driver events Android waits for on START and STOP.
- The driver's Android commands (`RSSI`, `LINKSPEED`, ...) existed already; the
  signal reply had the wrong format (kernel/0008).
- Only password and open networks: the enterprise parts are left out.

## Sound

The stock `libaudioflinger.so` contains Google's emulator audio code. It writes
44.1 kHz 16-bit stereo to `/dev/eac` and expects nothing else. Rather than replace
that library, the kernel offers `/dev/eac` on top of its ALSA driver
(`sound/soc/iphone/iphone-eac.c`):

- The sound hardware opens at the first write and closes after 2 seconds of
  silence, because Android never says that it has finished.
- Reading returns silence at the right speed: there is no microphone.
- Volume is applied by Android's mixer.
- Both codec outputs are on, because the one wired to the jack is not documented.

## Brightness and battery

`native/lights.c` is Android's lights module. It writes
`/sys/class/backlight/iphone-bl/brightness` (0-45). The battery level is a
straight line from 3.5 V to 4.2 V, as iDroid had it.

## Sleep

iDroid's suspend told the power chip to cut the CPU's power and had no code to
come back. Ours (kernel/0010) lets Linux suspend all drivers, masks every
interrupt except the buttons and the power chip, and stops the CPU (`WFI`) until
one of them fires. RAM and clocks stay on, so sleep uses more power than under
iPhone OS. The button that woke the iPod is reported as pressed, because it may
be up again before the driver can read it.

## Emulator

`samhenrigold/qemu-ios` models this iPod for running iPhone OS. Our patch adds
what Linux and openiBoot need; its header lists the changes. Two ways to boot:

- default: a small shim enters the kernel directly, in place of iBoot
- `BOOT=openiboot`: the real openiBoot, its menu, and files read from flash

`tools/make_nand.py` writes a flash image with Apple's layout: FTL, partition
table, HFS+. Its access point can use WPA2 (`IT_WIFI_PSK`): it does a real 4-way
handshake with OpenSSL and passes data only after the driver has installed the
right keys. It can also record the sound output.
