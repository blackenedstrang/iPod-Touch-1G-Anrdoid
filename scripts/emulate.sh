#!/bin/bash
# Boot out/ in the emulator built by scripts/build_qemu.sh.
# Extra arguments go to QEMU. Kernel log on stdout, state in work/emu.
set -euo pipefail
cd "$(dirname "$0")/.."
emu=work/emu
mkdir -p $emu/overlay
[ -d $emu/nand ] || python3 tools/make_nand.py $emu/nand \
	out/system.img out/userdata.img out/cache.img out/zImage out/android.img.gz
loads=$(python3 tools/qemu_boot.py out/zImage out/android.img.gz $emu \
	--cmdline "console=ttyS0,115200 root=/dev/ram0 init=/init rw androidboot.hardware=ipt1g ${CMDLINE:-}")
# shellcheck disable=SC2086
exec "${QEMU:-work/qemu-ios/build/qemu-system-arm}" -M iPod-Touch-1G,bootrom=$emu/bootrom.bin,iboot=$emu/shim.bin,nand=$emu/nand,nand-overlay=$emu/overlay -netdev hubport,id=wifi0,hubid=0 \
	-drive if=pflash,format=raw,file=$emu/nor.bin -audio driver=none -display none $loads "$@"
