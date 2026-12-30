# Installing

> **Not ready for a device.** The kernel and bootloader have not been compiled
> or booted yet (see `plan.md`, M2-M5). This is the procedure to follow once M4
> has passed. The driver writes to flash managed by iPhone OS: sync and back up
> first, and be prepared to restore with iTunes.

You need a jailbroken iPod touch 1G with SSH, about 450 MB free, and a computer.

1. **Touch firmware.** Copy the multitouch driver's property list from your iPod
   (`AppleMultitouchSPI.kext/Info.plist` under `/System/Library/Extensions`), then:

       tools/extract_touch_fw.py Info.plist                  # list
       tools/extract_touch_fw.py Info.plist KEY zephyr2.bin  # pick the N45 entry

2. **Build.**

       scripts/fetch.sh
       TOUCH_FW=zephyr2.bin scripts/build.sh

3. **Copy.** `zImage`, `android.img.gz`, `system.img`, `userdata.img` and
   `cache.img` go to `/private/var/idroid/`; `menu.lst` goes to `/boot/menu.lst`.
   Check them against `out/SHA256SUMS`.

4. **Boot tethered.** Load `out/ipt_1g_openiboot.img3` from recovery mode with an
   iBEC loader. This writes nothing to NOR; a reset returns to iPhone OS.

5. **Check** R1-R6 in `spec.md`, reboot into iPhone OS, and confirm it is intact.

6. Installing openiBoot to NOR is a separate, later step. Do not do it before
   step 5 has passed on your device.

To uninstall, delete `/private/var/idroid` and `/boot/menu.lst`.
