# Setup guide: Android on an iPod touch 1G, from a Mac or a Windows PC

## What this is, and what to expect

This puts **Android 2.2** (from 2010) on the first iPod touch, next to iPhone OS.
Android lives in one folder on the iPod. Turning the iPod off and on always brings
back iPhone OS, and **each start of Android needs a computer** (step 5, a minute).

**It has never run on a real iPod.** You would be the first. Everything below was
developed and tested in one day by an AI agent (Claude Code) with an *emulated*
iPod touch 1G, a program that imitates the hardware. So use an iPod whose contents
you can lose, and expect that something may need fixing after the first try.

| | |
|---|---|
| **Works in the emulator** | Boot menu, home screen, apps, touch, both buttons, Wi-Fi with password (WPA2) and web pages, sound, brightness, battery display, sleep and wake, saved settings, power off |
| **Checked only against a simulated iPod** | The installer in step 3 |
| **Not tested by us at all** | Steps 2 and 5 on real hardware; charging; battery life; connecting to Android over USB |
| **Will not work** | Google Play and Google apps, screen rotation, 3D games, company Wi-Fi with user names. No camera, microphone, speaker or Bluetooth: the iPod has none |
| **Expect** | Slow, with 128 MB of memory. Most of today's websites refuse such an old browser; simple ones work. Sleep uses more battery than iPhone OS does |

**What an emulator cannot show:** real radio reception, how loud the headphones
are, touch with a real finger, worn flash memory. These are the likeliest trouble
spots.

**Made with:** Google's Android 2.2 system, the iDroid project's Linux kernel and
openiBoot boot menu (both from about 2010, with 15 fixes), and Google's Wi-Fi
program. The jailbreak tool is Legacy iOS Kit.

**Is it risky?** Step 2 erases the iPod. Nothing here changes the boot chip, so a
failed start should be cured by a restart or by repeating step 2.

## Before you start

**Check the iPod.** Only the **1st generation** works: **A1213** on the back, no
volume buttons, a black plastic corner on the back. Otherwise stop here.

Tick off the list. Skip what you already have.

| Need | Mac | Windows PC | Skip if |
|---|---|---|---|
| 30-pin USB cable, straight into the computer | yes | yes | |
| 450 MB free on the iPod | yes | yes | |
| [ipod-android.zip](../release/ipod-android.zip) (use the download button) | yes | yes | |
| Plain USB-C-to-A adapter, not a hub | if only USB-C ports | if only USB-C ports | |
| USB stick, 8 GB, will be erased | no | yes | you have a Linux Mint or Ubuntu stick |
| Xcode command line tools | yes | no | `xcode-select -p` prints a folder |
| Homebrew | yes | no | `brew --version` prints a version |
| `irecovery` and `iproxy` | yes | yes | `irecovery -V` and `iproxy -h` both answer |
| Legacy iOS Kit | yes | yes | the iPod already has a jailbroken **3.1.3** with **OpenSSH** |

## 1. Prepare the computer

Do **1a or 1b**. After that, all steps are the same on both.

### 1a. Mac

macOS 10.11 or newer. In Terminal, leaving out what you have:

    xcode-select --install
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    brew install libirecovery libusbmuxd

### 1b. Windows PC

The jailbreak tool does not run on Windows. Start the PC from a USB stick with
Linux Mint instead. Windows stays installed and unchanged.

1. In Windows, download [Linux Mint](https://linuxmint.com/download.php)
   (Cinnamon) and [Rufus](https://rufus.ie).
2. In Rufus choose the stick and the Mint file. Set **Persistent partition size**
   to about 4 GB, so that your files stay on the stick. Press **Start**.
3. Restart the PC from the stick: usually F12, F2, F10 or Esc right after switching
   on, then choose the USB stick. Take **Start Linux Mint**. Do **not** use "Install
   Linux Mint" on its desktop.
4. Connect to Wi-Fi, open Terminal and run:

       sudo apt update
       sudo apt install -y irecovery libusbmuxd-tools usbmuxd unzip python3

From now on, "the computer" means Linux Mint on this PC. Use the stick again for
each start of Android.

### Both

Download `ipod-android.zip` to **Downloads**. In Terminal:

    cd ~/Downloads
    unzip -o ipod-android.zip

## 2. Put jailbroken iPhone OS 3.1.3 on the iPod

**This erases the iPod.** Copy off anything you want to keep.

*Skip it if the iPod already runs a jailbroken 3.1.3 with OpenSSH.* If step 5 then
fails, come back and do it: it also installs the patched boot loader that step 5
needs, and other jailbreaks may not.

1. Download [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit/releases/tag/latest)
   and unpack it. In Terminal, type `bash ` (with a space), drag the file
   `restore.sh` into the window, and press Enter.
2. Connect the iPod. Choose **Restore/Downgrade**, version **3.1.3**, and turn the
   **jailbreak** option **on**. It adds OpenSSH by itself.
3. Follow its instructions for DFU mode, wait, and activate the iPod if it asks
   (the Kit can do that too).

## 3. Copy Android to the iPod

Leave the iPod on, unlocked and connected. In one Terminal window, and leave it
open:

    iproxy 2222 22

In a second one:

    cd ~/Downloads/ipod-android
    bash scripts/install_ipod.sh

The password is `alpine`; nothing appears while you type it. The script checks the
iPod model, takes the touch-screen firmware from the iPod itself (it is Apple's, so
we cannot include it), copies the files and verifies them. If it is interrupted, run
it again.

## 4. Turn the iPod off properly

Hold **Sleep**, then slide to power off. Do not skip this: it finishes writing the
files.

## 5. Start Android (every time)

1. With the iPod off, hold **Home** and plug in the cable. Keep holding until
   "Connect to iTunes" appears. If the Mac offers to restore the iPod, cancel.
2. In Terminal (on Linux Mint, put `sudo ` before each `irecovery`):

       cd ~/Downloads/ipod-android
       irecovery -f out/ipt_1g_openiboot.img3
       irecovery -c go

3. A text menu appears: `iOS`, `Android`, `Console`. Press **Sleep** once to move to
   `Android`, then **Home** to start it. Keep the cable in: the menu ignores the
   buttons without it.
4. Text scrolls by, then the Android home screen appears. In the emulator this took
   under a minute; the iPod may need longer.

## 6. Using Android

| Button | Tap | Hold about 1 second | Hold longer |
|---|---|---|---|
| Home | Home, or wake up | Menu | |
| Sleep | Back, or wake up | Screen off | Power menu |

- **Unlock:** drag the green lock to the right.
- **Wi-Fi:** Settings > Wireless & networks > Wi-Fi settings. After typing the
  password, tap Sleep once to hide the keyboard, then **Connect**.
- **Volume:** Settings > Sound. For the first try keep the **headphones off your
  ears**: the loudness is unknown.
- **Always leave with Sleep held > Power off.** The next normal start is iPhone OS.

## 7. Please report

Copy this list into a new
[issue](https://github.com/blackenedstrang/iPod-Touch-1G-Anrdoid/issues) with "yes",
"no" or a note. If it stops somewhere, add a photo of the last lines on the screen.

    Boot menu appears:
    Android home screen appears, after how long:
    Picture and colours right:
    Touch works everywhere:
    Home and Sleep buttons:
    Wi-Fi finds networks / connects / opens http://example.com:
    Sound in the headphones, too quiet or too loud:
    Screen off, then on again after 2 minutes:
    Battery level plausible / charges:
    A changed setting survives power off:
    iPhone OS still starts, everything there:

## If something goes wrong

| What you see | Do this |
|---|---|
| iPod frozen or black | Hold Home and Sleep together for about 10 seconds. It starts iPhone OS |
| Android crashed or the battery died | Start iPhone OS once and power it off normally before the next Android start. Otherwise both the menu and Android repair the flash first, 10 minutes or more each |
| Stuck at "Connect to iTunes" | `irecovery -n` |
| Nothing happens after `irecovery -c go` | The boot loader is not patched: do step 2 |
| `irecovery` finds no device | Another cable or port, no hub. On Linux Mint: did you use `sudo`? `irecovery -m` shows the mode |
| "no SSH connection" | Is `iproxy` running, the iPod unlocked, OpenSSH installed? Over Wi-Fi instead: `IPOD=192.168.x.x PORT=22 bash scripts/install_ipod.sh` |
| "could not choose the firmware" | Copy `/usr/share/firmware/multitouch/iPod.mtprops` from the iPod, run `python3 tools/extract_touch_fw.py iPod.mtprops`, and report what it prints |
| Wi-Fi shows "Error" | Switch it off and on once more |
| iPhone OS does not start | Repeat step 2 |

## Remove or update

- **Remove:** with `iproxy` running,
  `ssh -p 2222 -o HostKeyAlgorithms=+ssh-rsa -o KexAlgorithms=+diffie-hellman-group14-sha1 root@127.0.0.1`,
  then `rm -r /private/var/idroid /boot/menu.lst`.
- **Update:** unpack the new zip and repeat steps 3-5. Your Android data stays;
  `bash scripts/install_ipod.sh --wipe` starts fresh.
- **Do not** use openiBoot's own `install` command. It rewrites the boot chip.

To build or change it yourself: [development.md](development.md).
