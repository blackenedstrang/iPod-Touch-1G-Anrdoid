# Release

`ipod-android.zip` is everything the iPod's owner needs besides the computer tools:
Android, the kernel, the boot menu, the installer and the
[setup guide](https://github.com/blackenedstrang/iPod-Touch-1G-Anrdoid/blob/main/docs/setup-guide.md).
It is made by `scripts/package.sh`. To check the download, compare
`shasum -a 256 ipod-android.zip` with `ipod-android.zip.sha256`.

It contains no Apple software. The touch-screen firmware is Apple's; the installer
takes it from the owner's own iPod.

## Contents, licences and source

The licence texts are in `licences/` inside the zip. Exact source versions are in
[versions.env](https://github.com/blackenedstrang/iPod-Touch-1G-Anrdoid/blob/main/versions.env),
our changes in `patches/`, and `scripts/fetch.sh` and `scripts/build.sh` rebuild
everything.

| File | From | Licence |
|---|---|---|
| `zImage` | iDroid Linux 2.6.32 with `patches/kernel` | GPL-2.0 |
| `ipt_1g_openiboot.img3` | openiBoot 0.3 with `patches/openiboot` | GPL-3.0 |
| `system.img`, `userdata.img`, `android.img.gz` | Google's Android 2.2 SDK emulator image, edited by `tools/` | Mostly Apache-2.0; see `android-NOTICE.txt` |
| in `system.img`: `wpa_supplicant` | Android Open Source Project, with `patches/wpa_supplicant_6` | BSD |
| in `android.img.gz`: `sd8686*.bin` | Marvell Wi-Fi firmware, unmodified | Marvell, redistribution allowed |
| Scripts, lights module, `wlan.ko` | this repository | MIT |
