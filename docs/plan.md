# Plan and status

Status words: **verified** (checked by running it), **written** (not compiled or
run), **open**.

| # | Milestone | Status |
|---|---|---|
| M1 | Image pipeline: SDK zip to ramdisk, system, data, cache | verified: builds, `e2fsck` clean, unit tests pass |
| M2 | Kernel patches 0001-0006 and config fragment | verified: compiles from a clean fetch and boots in the emulator; tap/hold logic unit-tested on the host |
| M3 | openiBoot patches 0001-0002 | verified: `ipt_1g_openiboot.img3` compiles from a clean fetch. Not booted |
| M4 | Boot in `qemu-ios` to the launcher (acceptance A3) | partly verified: flash, HFS+, loop mounts, init, launcher and display work. Touch, buttons, Wi-Fi and the serial console do not yet, or are untested |
| M5 | Tethered boot on a real iPod (A4) | open: needs the device |
| M6 | `wpa_supplicant` for API 8, wired into `init.ipt1g.rc` (R7) | open |
| M7 | Audio and lights HALs, sleep/wake (R8, R9) | open |
| M8 | Installed, unplugged boot (A5) | open: after M5 and M6 |

## Defects found by reading the upstream sources

| Where | Problem | Fix |
|---|---|---|
| openiBoot `actions.c` | Initrd copied over low RAM and rejected by the kernel | openiboot/0001 |
| openiBoot build | Python 2 SCons, flags gcc 4.6 rejects, non-PIE archives | openiboot/0002 |
| Kernel `mach/pmu.h` | Charger-identify D+ pin defined as the D- pin (affects only the obsolete PMU driver, which we leave off) | kernel/0001 |
| Kernel `gpio.c` | Level-low interrupts use an uninitialised type | kernel/0002 |
| Kernel buttons | Two keys cannot reach HOME, BACK, MENU and POWER | kernel/0002, 0003 |
| Kernel `rtc-pcf50633.c` | Does not compile without the clock-offset option; with it, the year is decoded twice (2026 reads as 2020) | config fragment, kernel/0005 |
| Kernel `timer.c` | The tick only works if openiBoot has set up the timer | kernel/0006 |
| Kernel `timeconst.pl` | Fails on perl 5.22 and later | kernel/0004 |

## Next steps for M4

1. Touch (needs a placeholder firmware upload), then the two buttons.
2. SDIO: every command times out, so Wi-Fi is absent.
3. Serial console: `ttyS0` registers but stays silent after decompression.
4. Boot openiBoot itself in the emulator instead of the shim.

The emulator lacked several things Linux uses; `patches/qemu-ios/0001` lists
them. Its flash always reports good ECC, so it proves nothing about real wear.
