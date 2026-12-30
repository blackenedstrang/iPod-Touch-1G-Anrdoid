#!/bin/bash
# Bundle out/ with the installer, guide and licences into release/, for the
# computer that the iPod is connected to.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd out && sha256sum --quiet -c SHA256SUMS)
if [ "$(gzip -dc out/android.img.gz | grep -ac zephyr2.bin)" != 0 ] || grep -aq zephyr2.bin out/system.img; then
	echo "out/android.img.gz contains Apple's touch firmware; rebuild it without" >&2
	exit 1
fi
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
p=$stage/ipod-android
mkdir -p "$p"/{docs,out,scripts,tools/ipt1g,licences} release
cp docs/setup-guide.md "$p/docs/"
cp scripts/install_ipod.sh "$p/scripts/"
cp tools/extract_touch_fw.py "$p/tools/"
cp tools/ipt1g/{__init__,cpio}.py "$p/tools/ipt1g/"
cp out/{SHA256SUMS,zImage,android.img.gz,system.img,userdata.img,cache.img,menu.lst,ipt_1g_openiboot.img3} "$p/out/"
cp release/README.md "$p/licences/README.md"
cp LICENSE "$p/licences/this-project-MIT.txt"
cp work/kernel/COPYING "$p/licences/linux-GPL-2.0.txt"
cp work/openiboot/LICENSE.txt "$p/licences/openiboot-GPL-3.0.txt"
cp work/idroid-vendor/common/libertas/LICENCE.libertas "$p/licences/marvell-wifi-firmware.txt"
unzip -p work/sdk.zip '*/images/NOTICE.txt' >"$p/licences/android-NOTICE.txt"
rm -f release/ipod-android.zip
(cd "$stage" && zip -9 -q -X -r - ipod-android) >release/ipod-android.zip
(cd release && sha256sum ipod-android.zip >ipod-android.zip.sha256)
ls -l release
