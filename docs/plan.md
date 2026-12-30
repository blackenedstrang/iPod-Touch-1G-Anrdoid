# Plan and status

Status words: **verified** (checked by running it), **written** (not compiled or
run), **open**.

| # | Milestone | Status |
|---|---|---|
| M1 | Image pipeline: SDK zip to ramdisk, system, data, cache | verified: builds, `e2fsck` clean, unit tests pass |
| M2 | Kernel patches 0001-0007 and config fragment | verified: compiles from a clean fetch and boots in the emulator; tap/hold logic unit-tested on the host |
| M3 | openiBoot patches 0001-0004 | verified: built from a clean fetch, shows its menu and boots Android in the emulator |
| M4 | Boot in `qemu-ios` to the launcher (acceptance A3) | verified through openiBoot: launcher, touch, both buttons, power off, and a setting that survives shutdown. The Wi-Fi chip registers as `wlan0` |
| M5 | Tethered boot on a real iPod (A4) | open: needs the device. Guide and installer are ready (`install.md`); the installer passes against a simulated iPod |
| M6 | `wpa_supplicant` for API 8, wired into `init.ipt1g.rc` (R7) | open |
| M7 | Audio and lights HALs, sleep/wake (R8, R9) | open |
| M8 | Installed, unplugged boot (A5) | open: after M5 and M6 |

## Defects found by reading the upstream sources

| Where | Problem | Fix |
|---|---|---|
| openiBoot `actions.c` | Initrd copied over low RAM and rejected by the kernel | openiboot/0001 |
| openiBoot `tasks.c` with gcc 4.6 | One-byte enums misplace the interrupt lock count; hangs at the first flash read | openiboot/0002 |
| openiBoot `util.c`, `scripting.c` | A quoted last argument keeps stale characters, so the ramdisk is not found; line table one entry short | openiboot/0003 |
| openiBoot `syscfg.c` | Without NOR calibration data the touch tag overwrites the kernel | openiboot/0004 |
| Kernel `hfsplus` | Marks the volume dirty, then mounts it read-only on the second boot | kernel/0007 |
| openiBoot build | Python 2 SCons, flags gcc 4.6 rejects, non-PIE archives | openiboot/0002 |
| Kernel `mach/pmu.h` | Charger-identify D+ pin defined as the D- pin (affects only the obsolete PMU driver, which we leave off) | kernel/0001 |
| Kernel `gpio.c` | Level-low interrupts use an uninitialised type | kernel/0002 |
| Kernel buttons | Two keys cannot reach HOME, BACK, MENU and POWER | kernel/0002, 0003 |
| Kernel `rtc-pcf50633.c` | Does not compile without the clock-offset option; with it, the year is decoded twice (2026 reads as 2020) | config fragment, kernel/0005 |
| Kernel `timer.c` | The tick only works if openiBoot has set up the timer | kernel/0006 |
| Kernel `timeconst.pl` | Fails on perl 5.22 and later | kernel/0004 |

## Next steps

1. M5 on the real iPod, following `install.md`.
2. M6: `wpa_supplicant`. Android 2.2 cannot join any network without it.
3. M7: audio HAL, lights HAL, sleep.

Known and accepted for now:

- After a crash or power cut both openiBoot and the kernel rebuild the flash
  tables by reading every page of every empty block. On a mostly empty flash
  that took openiBoot 573 s in the emulator, and the kernel then repeats it,
  because openiBoot does not save its result. Starting iPhone OS once should
  avoid both.
- openiBoot's menu reads the buttons only while a cable is attached.
- `ttyS0` stays silent after decompression; the console is on the screen.

The emulator lacked several things Linux and openiBoot use;
`patches/qemu-ios/0001` lists them. Its flash always reports good ECC, so it
proves nothing about real wear.
