# History: what was tried, what failed, what was learned

For whoever continues this, person or AI agent. All work so far was done in one
Linux cloud container on 30 December 2026 by an AI coding agent (Claude Code),
without access to an iPod. Current state: [status.md](status.md).

## How it went

1. **Research.** Looked for prior art: openiBoot, iDroid, the `qemu-ios`
   emulator. Found that iDroid's 2.6.32 kernel already has an iPod touch 1G option
   and drivers for everything important, but no maintained build.
2. **Design.** Chose stock Android 2.2 images over building Android, and image
   files on Apple's partition over repartitioning.
3. **Images and patches**, with host-side unit tests.
4. **Builds** of kernel and openiBoot with current tools: a series of small fixes.
5. **Emulator.** Taught it what Linux needs. First Android home screen.
6. **Real boot chain.** Replaced the shortcut with the real openiBoot. This found
   four bugs that would have stopped a real iPod.
7. **Installer and guide**, tested against a simulated iPod over SSH.
8. **Wi-Fi, sound, brightness, sleep.** Built what Android's image lacks, fixed the
   kernel, extended the emulator to test them.

## Options rejected

| Option | Why not |
|---|---|
| Android 4 or later | Needs ARMv7; this CPU is ARMv6 |
| Android 2.3.3 | Our tools can read its images, but it needs more RAM and flash |
| iDroid's 3.0 kernel | Its author marked it "most likely broken" |
| Current mainline Linux | No support for the S5L8900 |
| Building Android from source | Needs a 2010 build environment; the SDK's images are the same code |
| Repartitioning the flash | Risky and hard to undo |
| Installing openiBoot permanently | Rewrites the boot chip; not before a tethered start works |
| Loading `libertas` as a real module | It works built in; Android only checks that a module named `wlan` is loaded |
| A new Android audio library | Replaces a stock library to do what under 200 lines in the kernel do |
| iDroid's prebuilt `wpa_supplicant` and lights code | Binaries for a different Android version; built ours from pinned source |

## Failures and fixes

### Building

| Problem | Cause | Fix |
|---|---|---|
| Kernel stops in `rtc-pcf50633.c` | Code nobody had compiled for this chip | Config option, kernel/0005 |
| Kernel stops in `timeconst.pl` | Perl 5.22 | kernel/0004 |
| openiBoot's build scripts fail | Written for Python 2 | openiboot/0002 |
| openiBoot hangs at the first flash read | gcc 4.6 makes enums one byte; an interrupt counter is misplaced | openiboot/0002 |
| NDK r8e took too long to unpack | 467 MB | r5b (44 MB) has the same API 8 libraries. Unpack all its platforms: API 8 is links into older ones |
| `wpa_supplicant` crashes in Android's linker | This toolchain's default layout leaves the program headers out of memory | Own linker script in `native/build.sh` |

### Starting in the emulator

| Problem | Cause | Fix |
|---|---|---|
| Kernel silent after decompression | RAM only at `0x08000000` in the emulator; Linux needs it at 0 | Emulator patch |
| Flash image not accepted | Our generator put the last FTL block and the bad-block table in the same place | Remap the block, as real devices do |
| Garbled or doubled picture | Window format 16-bit against 32-bit. Came back later when the display code changed and the boot shim still set the wrong window | `tools/qemu_boot.py` sets window 2, as openiBoot does |
| Taps ignored | iDroid ignores contacts of strength 100 or less; the emulator sent exactly 100 | Emulator sends more |
| Home button ignored in every app | We had removed `SdkSetup.apk`, which marks the device as set up | Kept it; see `remove.txt` |
| Volume read-only on the second start | HFS+ marked dirty | `nometa`, kernel/0007 |

### openiBoot

| Problem | Cause | Fix |
|---|---|---|
| Menu ignores buttons | It reads them only with a cable attached | Documented; in the emulator "plug in" USB |
| `android.img.gzz".` not found | Quoted last argument keeps stale characters | openiboot/0003 |
| Kernel overwritten by zeros or noise | Ramdisk address; and a 258 KB touch tag copied from an empty boot chip | openiboot/0001, 0004 |

### Wi-Fi

| Problem | Cause | Fix |
|---|---|---|
| Directories missing | `on post-fs` in `init.ipt1g.rc` runs before `/data` is ready | Moved to `on boot` |
| Wi-Fi "Failed to unload" | Kernel without module unloading | `CONFIG_MODULE_UNLOAD=y` |
| Emulator would not build with user networking | It wants a patched libslirp from a host this environment blocks | TAP interface instead: `scripts/testnet.sh` |

### Sleep

| Problem | Cause | Fix |
|---|---|---|
| iDroid's suspend | Cuts the CPU's power; nothing can resume | Stop the CPU instead |
| Never woke | Endless interrupt: masking wrote zeros to a register that ignores them | `VICINTENCLEAR` |
| Woke and fell asleep again | The press was consumed while the button driver was still suspended | Leave it pending |
| Still fell asleep | The button was up again before it was read | Report the button that caused the wake |
| Black screenshots after waking | No fault: the lock screen turns off after 5 seconds | Look sooner |

### Installer and guide

- The first installer did not check the model; it now refuses anything but iPod1,1.
- Touch firmware is Apple's and cannot be included. It is taken from the owner's
  iPod during installation; the tool picks the right entry by its header.
- `Legacy iOS Kit` has no Windows version. The older Windows tools (redsn0w 0.9.3
  and 0.9.4) list 3.1.3 for this iPod, but nobody here could confirm them on
  current Windows, so the guide uses a Linux USB stick on a PC.

## Unresolved

- Two faults seen once each (Wi-Fi "Error", Launcher crash); see
  [status.md](status.md).
- After a power cut the kernel repeats openiBoot's 10-minute flash repair. The
  test was stopped before it finished, so whether the last changes survive a
  crash is unknown.

## Lessons for testing

- Never stop the emulator with changes you want to keep: power Android off first,
  or the next start spends minutes repairing the flash. `tools/emu.py` discards
  changes by default.
- Read the emulated serial port all the time. A full socket stops the whole
  emulator, which looks like a hanging bootloader.
- Do not type into the emulated serial port before the shell is up or while
  Android sleeps; it then interrupts for ever.
- Android turns the screen off after a minute. A black screenshot usually means
  that.
- Sleep begins up to a minute after the screen goes off.
- Open screens with `am start` instead of tapping through menus: early taps get
  lost while the home screen is still loading.
- Check a build from a clean clone. A working copy hides missing files.
- Some upstream kernel files have CRLF line endings. Editors that change them make
  unreadable patches.
