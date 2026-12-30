# Plan and status

Status words: **verified** (checked by running it), **written** (not compiled or
run), **open**.

| # | Milestone | Status |
|---|---|---|
| M1 | Image pipeline: SDK zip to ramdisk, system, data, cache | verified: builds, `e2fsck` clean, unit tests pass |
| M2 | Kernel patches 0001-0004 and config fragment | written: patches apply to the pinned commit, all symbols exist, tap/hold logic unit-tested on the host. **Kernel not compiled** |
| M3 | openiBoot patches 0001-0002 | written: apply to the pinned commit. **openiBoot not compiled** |
| M4 | Boot in `qemu-ios` to the launcher (acceptance A3) | open |
| M5 | Tethered boot on a real iPod (A4) | open: needs the device |
| M6 | `wpa_supplicant` for API 8, wired into `init.ipt1g.rc` (R7) | open |
| M7 | Audio and lights HALs, sleep/wake (R8, R9) | open |
| M8 | Installed, unplugged boot (A5) | open: after M5 and M6 |

## Defects found by reading the upstream sources

| Where | Problem | Fix |
|---|---|---|
| openiBoot `actions.c` | Initrd copied over low RAM and rejected by the kernel | openiboot/0001 |
| openiBoot `scons/` | Python 2 only | openiboot/0002 |
| Kernel `mach/pmu.h` | Charger-identify D+ pin defined as the D- pin (affects only the obsolete PMU driver, which we leave off) | kernel/0001 |
| Kernel `gpio.c` | Level-low interrupts use an uninitialised type | kernel/0002 |
| Kernel buttons | Two keys cannot reach HOME, BACK, MENU and POWER | kernel/0002, 0003 |
| Kernel `timeconst.pl` | Fails on perl 5.22 and later | kernel/0004 |

## Next steps for M4

1. Build with `scripts/build.sh`; fix what modern hosts still break. Expected
   trouble: `mk8900image` links prebuilt x86 archives against OpenSSL.
2. Build `qemu-system-arm` from <https://github.com/samhenrigold/qemu-ios>
   (reviewed at commit `2eba06e`).
3. Its `iboot=` option enters any image at `0x18000000`, so openiBoot can stand
   in for iBoot. `bootrom=` and a NOR image are also required; use dumps from
   your own device or the generator `devos50/qemu-ios-generate-nor`.
4. First target: kernel log on the serial port. Then the ramdisk shell, NAND
   mount, launcher, touch.
