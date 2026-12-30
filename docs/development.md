# Development guide

How to build, test and change this project on your own machine. Read
[spec.md](spec.md), [design.md](design.md), [status.md](status.md) and
[history.md](history.md) first; together they are the full context.

## Machine

The build needs **x86-64 Linux** (Ubuntu 24.04 was used), 10 GB of disk.

- **Windows:** WSL2. In PowerShell as administrator: `wsl --install -d Ubuntu`,
  restart, open Ubuntu.
- **Mac:** an x86-64 Ubuntu virtual machine or container. The pinned ARM compiler
  is an x86-64 Linux program, so on Apple silicon use
  `docker run --platform linux/amd64 -it ubuntu:24.04`.

Neither has been tried; the project was built on plain Linux. Keep the clone inside
the Linux file system, not on `/mnt/c` or a shared Mac folder: the kernel needs
file names that differ only in case.

    sudo apt update
    sudo apt install -y git curl perl make gcc g++ scons e2fsprogs python3 \
        libpng-dev zlib1g-dev libssl-dev bzip2 unzip zip
    git clone https://github.com/blackenedstrang/iPod-Touch-1G-Anrdoid.git
    cd iPod-Touch-1G-Anrdoid

## Build

    scripts/fetch.sh      # pinned sources into work/, about 1 GB of downloads
    scripts/build.sh      # out/
    scripts/package.sh    # release/ipod-android.zip

Only the Android images, without a compiler:
`python3 tools/build_android.py work/sdk.zip out`.

## Test

    python3 -m unittest discover -s tests

Emulator (also needs `ninja-build pkg-config libglib2.0-dev libpixman-1-dev
python3-venv`):

    scripts/build_qemu.sh
    scripts/emulate.sh -display gtk          # by hand
    tools/emu.py boot tap:160,450 wait:5 shot:apps    # scripted; see --help

With a network, sound and WPA2:

    sudo scripts/testnet.sh                  # in another terminal; needs dnsmasq
    sudo tools/emu.py --net iptap --password secret123 --wav out.wav \
        boot "sh:am start -n com.android.settings/.wifi.WifiSettings" wait:8 shot:wifi

In the emulator's window the Home button is Meta+Shift+H and Sleep is Meta+L.
`BOOT=openiboot scripts/emulate.sh -monitor stdio` starts the real bootloader; its
menu needs `qom-set /machine usb-attached on` in the monitor.

Before publishing a change, build from a fresh clone and repeat the tests in
[status.md](status.md) that it could affect.

## Change something

| To change | Edit | Then |
|---|---|---|
| Android settings, services | `device/ipt1g/` | `scripts/build.sh` |
| Wi-Fi programs, lights | `native/` | `scripts/build.sh` |
| Kernel options | `kernel/ipodtouch1g.fragment` | `scripts/build.sh` |
| Kernel, openiBoot, emulator code | the clone in `work/` | save it as a patch, see below |
| Source versions | `versions.env` | `scripts/fetch.sh` |

`scripts/fetch.sh` resets `work/` and applies `patches/<name>/*.patch` in order.
Save your own changes as a patch **before** running it again. To make a new kernel
patch: run `scripts/fetch.sh`, then `git -C work/kernel add -A` (not a commit) to
mark the starting point, edit, and

    (echo "what and why"; echo; git -C work/kernel diff) > patches/kernel/0012-name.patch

## Map

| Path | Content |
|---|---|
| `docs/` | Everything written down |
| `release/` | The package for users |
| `device/ipt1g/` | Files and lists that turn stock Android into this one |
| `native/` | Programs the SDK image lacks |
| `kernel/`, `patches/` | Changes to upstream sources |
| `scripts/` | Fetch, build, package, emulator, installer |
| `tools/` | Image readers and writers, firmware extractor, emulator driver |
| `tests/` | Unit tests |
| `work/`, `out/` | Not in git: sources and build results |

## Rules

- Never commit Apple files: firmware, iBoot, `iPod.mtprops`.
- Never write to the iPod's boot chip or partition table.
- Pin every download by commit or checksum.
- Keep `status.md` true: "done" means that it was run. Add failures to
  `history.md`.
