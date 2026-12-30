# Status

**Android 2.2 with Wi-Fi, sound, brightness, battery and sleep works in an
emulated iPod touch 1G. Nobody has run it on a real one yet.**

| # | Milestone | Status |
|---|---|---|
| M1 | Image pipeline | done: builds from a clean clone, `e2fsck` clean, unit tests pass |
| M2 | Kernel (patches 0001-0011) | done: boots in the emulator |
| M3 | openiBoot (patches 0001-0004) | done: menu works and boots Android in the emulator |
| M4 | Android home screen, touch, buttons, saved settings, power off (A3) | done in the emulator |
| M6 | Wi-Fi (R7) | done in the emulator |
| M7 | Sound, brightness, battery, sleep (R8, R9) | done in the emulator |
| M5 | Tethered start on a real iPod (A4) | **next**: needs the device; guide and installer are ready |
| M8 | Installed, unplugged start (A5) | after M5 |

## What was tested

All in the emulator unless noted.

| Function | Test | Result |
|---|---|---|
| Start through openiBoot | Menu, two buttons, kernel and ramdisk read from flash | pass |
| Touch, buttons, apps | Taps, drags, Home/Back/Menu/Power, app drawer, Settings, Browser | pass |
| Saved settings | Changed one, powered off from the menu, started again; a saved Wi-Fi network reconnects by itself | pass |
| Wi-Fi, open network | Join, DHCP, DNS, web page | pass |
| Wi-Fi, WPA2 | Join from a cold start; keys checked by the access point; web page | pass, every time |
| Wi-Fi, wrong password | Must not connect | pass |
| Wi-Fi off and on | Four times in one session | pass |
| Sound | Played an alarm, recorded the digital output, compared with the file | pass: correlation 0.999, no gaps |
| Brightness | Slider moves the backlight value | pass |
| Battery | Level and voltage read from the power chip | pass; the scale on a real battery is untested |
| Sleep and wake | Over a minute asleep, woken by each button, unlocked, used | pass |
| Sleep while on Wi-Fi | Still connected afterwards, web page loads | pass |
| Installer | Against a simulated iPod over SSH; damaged or wrong device refused | pass |
| adb over USB (R10) | | not tested: the emulator has no USB host |
| Crash or power cut | openiBoot repaired the flash records in 573 s and started Android | the second, kernel-side repair was not waited for |

Seen once each in dozens of starts, and not again since module unloading was
enabled: Wi-Fi showed "Error" when switched on, and the home screen app crashed
right after starting. The cause was not found.

## What only a real iPod can show

- Whether openiBoot starts at all on the patched iBoot, and the display survives
  the handover
- Touch with Apple's own firmware and a real finger
- Radio: signal, range, the card's calibration
- Analogue sound: which codec output feeds the jack, and how loud
- Battery life, charging, heat
- The flash driver against worn flash with real errors

## Defects found in the upstream sources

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
| Kernel `irq.c` | Masking an interrupt had no effect (wrong register) | kernel/0010 |
| Kernel `suspend.c` | Sleep cut the CPU's power with no way back: a crash at every sleep | kernel/0010 |
| Kernel `gpio.c` | Interrupts of disabled lines were consumed, so wake-up presses were lost | kernel/0010 |
| Kernel `libertas/wext.c` | Signal strength in a form Android cannot read | kernel/0008 |
| Kernel sound | One of the two codec outputs muted | kernel/0009 |
| Kernel `pcf50633.c` | First battery reading after a minute; "not charging" when unplugged | kernel/0011 |

## Next steps

1. M5 on the real iPod, following [setup-guide.md](setup-guide.md), and record
   the results here.
2. Fix what that shows. Likely candidates: the headphone output, touch
   sensitivity, Wi-Fi calibration.
3. adb over USB, which would make every further step easier to debug.
4. Accelerometer (screen rotation): the `lis331dl` driver exists; Android needs a
   sensors module.
5. Better sleep: switch off clocks and lower the voltage while stopped.
6. M8: only after M5 has passed.

## Known limits

- After a crash or power cut both openiBoot and the kernel rebuild the flash
  tables, reading every page of every empty block: up to 10 minutes or more each.
  Starting iPhone OS once and shutting it down should avoid both.
- openiBoot's menu reads the buttons only while a cable is attached.
- Each start of Android needs a computer.
- No Google apps or Market, no screen rotation, no 3D, no WPA-Enterprise.
- Current websites mostly refuse a 2010 browser (old TLS and certificates).
- `ttyS0` stays silent after decompression; the console is on the screen.
