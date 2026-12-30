# Spec: Android on the iPod touch 1G

Input for implementation. Facts here were read from the pinned sources in
`versions.env` unless marked *(assumed)*. Related: [design.md](design.md) (how
it is built), [status.md](status.md) (progress), [hardware.md](hardware.md)
(device facts), [history.md](history.md) (what was tried).

## Goal

An unmodified-hardware iPod touch 1G (iPod1,1 / N45AP) cold-boots to a menu,
starts Android from its own flash, and is usable: display, touch, buttons,
persistent data, Wi-Fi, sound, battery and sleep. iPhone OS stays bootable.

## Decisions

| Topic | Choice | Why |
|---|---|---|
| Android version | 2.2 (API 8, FRF91) | Google still ships an ARMv5TE `armeabi` build of it, which an ARM1176 can run. 2.3.3 also parses with our tools but needs more RAM and flash. Android 4.0 and later need ARMv7. |
| Userspace source | Google's SDK platform `android-2.2_r03`, checked by SHA-1 | No 2010 AOSP build environment needed. What it lacks is built in `native/` or taken from AOSP. |
| Kernel | iDroid `kernel_common`, `android-2.6.32-iphone` | The only tree found with S5L8900 NAND/FTL, Zephyr2 touch, SDIO, PMU and an `IPODTOUCH_1G` option. iDroid's 3.0 branch is marked "most likely broken" by its author. |
| Bootloader | openiBoot 0.3, N45 target | Menu, HFS+ loading, and it leaves iPhone OS bootable. |
| Storage | ext2/ext3 images in `/private/var/idroid`, loop-mounted | No repartitioning; uninstalling is deleting a directory. Android 2.2 `init` supports `loop@` mounts. |
| Modern Android/Linux | Rejected | No mainline S5L8900 support; 128 MB RAM; ARMv6. |

## Requirements

Must:

- **R1 Boot.** openiBoot loads `zImage` and `android.img.gz` from the media
  partition and enters the kernel with machine ID 1506.
- **R2 Coexistence.** iPhone OS still boots from the menu. No step may write
  NOR or repartition NAND before the same build has booted tethered.
- **R3 Storage.** `/system` read-only, `/data` and `/cache` survive a clean reboot.
- **R4 Display.** Launcher at 320x480, RGB565, software GL.
- **R5 Touch.** Single and multi-touch over the full panel.
- **R6 Buttons.** Home tap = HOME, hold = MENU; Sleep tap = BACK, hold = POWER.
- **R7 Wi-Fi.** Open and WPA2 (password) networks joined from Settings.

Should:

- **R8 Audio** through the headphone jack.
- **R9 Backlight, battery, sleep/wake.** The iPod sleeps when the screen is off
  and wakes by either button.
- **R10 adb over USB.**

Out of scope: Google apps, camera, Bluetooth and GPS (no hardware), 3D
acceleration (no open driver for the MBX), WPA-Enterprise Wi-Fi.

## Constraints that shape the code

1. **Machine ID.** openiBoot 0.3 passes 3558 for the iPod; the kernel only
   registers `APPLE_IPHONE` (1506). `menu.lst` sets `machine_id 1506`.
2. **Initrd address.** openiBoot 0.3 loads it at `0x08000000` on S5L8900. RAM is
   128 MB at 0, aliased at `0x08000000`, so that is outside `ATAG_MEM` and lands
   on low memory. Earlier releases used `0x06000000`; we restore it.
3. **TLS.** Froyo's libc and linker read the thread pointer at `0xffff0ff0`. The
   kernel must keep storing it there (iDroid's does). Any other kernel used with
   this userspace needs the same.
4. **Firmware timing.** The touch driver asks for `zephyr2.bin` before `/system`
   is mounted, so the ramdisk carries `/system/etc/firmware` too.
5. **HFS+.** Linux cannot replay the volume's journal and must not change its
   structures. Our `nometa` mount option (kernel/0007) writes file data only;
   images are preallocated, so that is enough. iPhone OS must have been shut
   down cleanly after the images were copied.
6. **menu.lst.** openiBoot's parser stops at the first failing line and drops a
   last line without a newline: no comments, no blank lines, final newline.
7. **Sleep.** Nothing can resume the CPU once the PMU cuts its power, so sleep
   must keep it powered.
8. **Apple files.** Touch firmware comes from the owner's device. It is never
   committed or distributed.

## Acceptance

| Level | Environment | Passes when |
|---|---|---|
| A1 | Host | Unit tests pass; images build and pass `e2fsck` |
| A2 | Host | Kernel and openiBoot build with the pinned toolchain |
| A3 | `qemu-ios`, `-M iPod-Touch-1G` | Launcher drawn; tap opens an app; a setting survives a reboot; WPA2 join and web page; sound recorded without gaps; sleep and wake |
| A4 | iPod touch 1G, tethered | R1-R6 on hardware, and iPhone OS still boots |
| A5 | iPod touch 1G, installed | R1-R7 after an unplugged cold boot |

Only A4 and A5 meet the goal. A3 is evidence, not proof: the emulator has no
analogue audio, real radio, power draw or NAND errors.
