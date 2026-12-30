#!/bin/bash
# Boot out/ in the emulator built by scripts/build_qemu.sh.
# Extra arguments go to QEMU. Kernel log on stdout, state in work/emu.
#
# WIFI: QEMU network backend for the access point (scripts/testnet.sh).
# IT_WIFI_PSK: make the access point WPA2 with this password.
# AUDIO: QEMU audio driver, e.g. driver=wav,path=out.wav. INITRD: another ramdisk.
# tools/emu.py uses all of these to run scripted tests.
#
# BOOT=openiboot starts the real bootloader instead of jumping into the kernel.
# Its buttons only work with the cable in, as on the iPod: in the QEMU monitor,
# "qom-set /machine usb-attached on". Sleep (Meta+L) moves, Home
# (Meta+Shift+H) selects.
set -euo pipefail
cd "$(dirname "$0")/.."
emu=work/emu
mkdir -p $emu/overlay
loads=$(python3 tools/qemu_boot.py out/zImage "${INITRD:-out/android.img.gz}" $emu \
	--cmdline "console=ttyS0,115200 root=/dev/ram0 init=/init rw androidboot.hardware=ipt1g ${CMDLINE:-}")
if [ ! -d $emu/nand ]; then
	# initrd.gz is android.img.gz plus a stand-in touch firmware
	mkdir -p $emu/files
	cp $emu/initrd.gz $emu/files/android.img.gz
	python3 tools/make_nand.py $emu/nand --menu out/menu.lst \
		out/system.img out/userdata.img out/cache.img out/zImage $emu/files/android.img.gz
fi
iboot=$emu/shim.bin
if [ "${BOOT:-}" = openiboot ]; then
	iboot=out/ipt_1g_openiboot.bin loads=
fi
# shellcheck disable=SC2086
exec "${QEMU:-work/qemu-ios/build/qemu-system-arm}" -M iPod-Touch-1G,bootrom=$emu/bootrom.bin,iboot=$iboot,nand=$emu/nand,nand-overlay=$emu/overlay -netdev "${WIFI:-hubport,hubid=0},id=wifi0" \
	-drive if=pflash,format=raw,file=$emu/nor.bin -audio "${AUDIO:-driver=none}" -display none $loads "$@"
