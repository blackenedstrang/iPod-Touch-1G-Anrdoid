# Setup guide: Android on an iPod touch 1G, with a Mac and a Windows PC

> **Read first.** This build boots and works in an emulated iPod touch 1G,
> through the same bootloader and files used below. **Nobody has run it on a real
> iPod yet.** You would be the first, so use an iPod whose contents you can
> afford to lose. Step 2 erases it. Steps marked *(untested)* could only be
> checked against source code or a simulated iPod.
>
> Works in the emulator: home screen, apps, touch, both buttons, saved
> settings, power off. **Does not work yet: Wi-Fi, sound, sleep.**

## Which computer does what

| Computer | Job |
|---|---|
| **Mac** | Everything that touches the iPod (steps 1-5) |
| **Windows PC** | Only if you want to build the files yourself (last section) |

The Mac is the shorter route because
[Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit), the maintained tool
for these iPods, runs on macOS (10.11 or newer) and Linux but not Windows. If
your Mac cannot see the iPod, start the PC from a Linux Mint USB stick and
follow the same steps there.

Your iPod keeps iPhone OS. Android lives in one folder next to it, and turning
the iPod off and on always brings iPhone OS back. The price: **each Android
start needs the Mac** (step 5, two commands).

**Check the iPod first.** Only the **1st generation** works: the back says
**A1213**, there are no volume buttons on the side, and the back has a black
plastic corner. Any other model: stop here.

You also need a 30-pin cable, about 450 MB free on the iPod, and
`ipod-android.tar.gz`. On a Mac with only USB-C
ports use a plain USB-C-to-A adapter, not a hub or dock.

## 1. Prepare the Mac

    xcode-select --install
    brew install libirecovery libusbmuxd     # needs Homebrew, https://brew.sh

Double-click `ipod-android.tar.gz` (Safari may have shortened it to `.tar`) in
Downloads to unpack it into the folder `ipod-android`.

## 2. Put jailbroken iPhone OS 3.1.3 on the iPod *(untested)*

**This erases the iPod.** Copy off anything you want to keep first.

Skip this step only if the iPod already runs a jailbroken 3.1.3 with OpenSSH.

1. Download Legacy iOS Kit from its
   [releases page](https://github.com/LukeZGD/Legacy-iOS-Kit/releases/tag/latest),
   unpack it, and run `bash restore.sh` in its folder.
2. Connect the iPod. Choose **Restore/Downgrade**, version **3.1.3**, and turn the
   **jailbreak** option **on**. It adds OpenSSH by itself.
3. Follow its instructions for DFU mode, wait for the restore, and activate the
   iPod if it asks (the Kit can do that too).

The restore also installs a patched boot loader. Step 5 depends on it.

## 3. Copy Android to the iPod *(tested against a simulated iPod)*

Leave the iPod on and unlocked, connected by cable. In one Terminal window:

    iproxy 2222 22

In a second one:

    cd ~/Downloads/ipod-android
    bash scripts/install_ipod.sh

The password is `alpine`. The script checks that this is the right iPod model,
takes the touch-screen firmware from the iPod itself (Apple's, so it cannot be
included), copies the files, and verifies each one. It writes only
`/private/var/idroid` and `/boot/menu.lst`. If the copy is interrupted, run it
again.

## 4. Turn the iPod off properly

Hold **Sleep**, then slide to power off. Do not skip this: Android reads the disk
as iPhone OS left it, and a clean shutdown is what finishes writing it.

## 5. Start Android *(untested; do this for every start)*

1. With the iPod off, hold **Home** and plug in the cable. Keep holding until
   the "Connect to iTunes" picture appears. If Finder or iTunes offers to restore
   the iPod, cancel.
2. On the Mac:

       cd ~/Downloads/ipod-android
       irecovery -f out/ipt_1g_openiboot.img3
       irecovery -c go

   This loads the boot menu into memory only; nothing on the iPod changes.
3. A text menu appears: `iOS`, `Android`, `Console`. Press **Sleep** once to move
   to `Android`, then **Home** to start it. Keep the cable in: the menu ignores
   the buttons without it.
4. Kernel messages scroll by, then the Android home screen appears.

| Button | Short press | Hold |
|---|---|---|
| Home | Home | Menu |
| Sleep | Back | Power menu |

**Always leave Android with hold Sleep > Power off.** The next normal start is
iPhone OS.

## 6. After the first start, please check

- Do the picture, touch and both buttons work?
- Change a setting, power off, start Android again: is it still changed?
- Does iPhone OS still start, with everything in place?

Write down what you see. If it stops, a photo of the last lines on the screen is
the most useful thing to pass on.

## If something goes wrong

| What you see | Do this |
|---|---|
| iPod frozen or black | Hold Home and Sleep together for about 10 seconds |
| Android crashed or the battery died | Start iPhone OS once and power it off normally before the next Android start. Otherwise the boot menu, and then Android, each repair the flash records first and can sit at "restore scanning" for 10 minutes or more |
| Stuck at "Connect to iTunes" | `irecovery -n` |
| Nothing happens after `irecovery -c go` | The boot loader is not patched: repeat step 2 |
| `irecovery` finds no device | Another cable or port, no hub; `irecovery -m` shows the mode |
| "no SSH connection" | Is `iproxy` running, the iPod unlocked, OpenSSH installed? Over Wi-Fi: `IPOD=192.168.x.x PORT=22 bash scripts/install_ipod.sh` |
| "could not choose the firmware" | See below |
| iPhone OS does not start | Repeat step 2 |

Choosing the touch firmware by hand: copy `iPod.mtprops` from
`/usr/share/firmware/multitouch/` on the iPod, run
`python3 tools/extract_touch_fw.py iPod.mtprops`, and pass on the list it prints.

## Remove or update

- **Remove:** `ssh -p 2222 -o HostKeyAlgorithms=+ssh-rsa root@127.0.0.1`, then delete
  `/private/var/idroid` and `/boot/menu.lst`.
- **Update:** run `bash scripts/install_ipod.sh` from the new package. Your Android
  data is kept; `--wipe` starts fresh.
- **Do not install openiBoot permanently** (its `install` command) yet. That
  rewrites the iPod's boot chip and is only sensible after step 6 passes.

## Building the files yourself, on the Windows PC

The build needs x86-64 Linux, which Windows provides. In PowerShell as
administrator: `wsl --install -d Ubuntu`, restart, open Ubuntu, then:

    sudo apt update
    sudo apt install -y git curl perl make gcc scons e2fsprogs python3 libpng-dev zlib1g-dev libssl-dev
    cd ~          # not under /mnt/c: the kernel needs a case-sensitive disk
    git clone -b claude/ecstatic-dirac-oocrah https://github.com/blackenedstrang/iPod-Touch-1G-Anrdoid.git
    cd iPod-Touch-1G-Anrdoid
    scripts/fetch.sh && scripts/build.sh && scripts/package.sh
    explorer.exe out

Copy `ipod-android.tar.gz` to the Mac (USB stick or cloud drive) and start at
step 1. It contains Google's Android files, so do not publish it. The build was
tested on Linux, not under WSL.
