#!/bin/bash
# Build everything into out/. Run scripts/fetch.sh first.
# The touch firmware is added later, by scripts/install_ipod.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
top=$PWD
mkdir -p out/kernel

python3 tools/merge_config.py work/kernel work/kernel/arch/arm/configs/iphone3g_defconfig \
	kernel/ipodtouch1g.fragment out/kernel/.config
kmake() { make -C work/kernel O="$top/out/kernel" ARCH=arm CROSS_COMPILE="$top/work/toolchain/bin/arm-eabi-" "$@"; }
set +o pipefail # "yes" ends with SIGPIPE
yes "" | kmake oldconfig >/dev/null
set -o pipefail
python3 tools/merge_config.py --check out/kernel/.config kernel/ipodtouch1g.fragment
kmake -j"$(nproc)" zImage
cp out/kernel/arch/arm/boot/zImage out/zImage

native/build.sh "$top/work/wpa_supplicant_6" "$top/work/ndk/platforms/android-8/arch-arm" \
	"$top/work/toolchain/bin/arm-eabi-" "$top/out/native"
mkdir -p out/native/wlan
cp native/wlan/* out/native/wlan/
kmake M="$top/out/native/wlan" modules
cp out/native/wlan/wlan.ko out/native/

python3 tools/build_android.py work/sdk.zip out --native out/native --sounds work/sounds \
	--wifi-firmware work/idroid-vendor/common/libertas

CROSS="$top/work/toolchain/bin/arm-eabi-" scons -C work/openiboot iPodTouch1G
cp work/openiboot/ipt_1g_openiboot work/openiboot/ipt_1g_openiboot.img3 out/
work/toolchain/bin/arm-eabi-objcopy -O binary out/ipt_1g_openiboot out/ipt_1g_openiboot.bin  # for the emulator
(cd out && sha256sum zImage ipt_1g_openiboot.img3 >>SHA256SUMS)
