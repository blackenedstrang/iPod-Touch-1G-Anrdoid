#!/bin/bash
# Bundle out/ with the installer for the computer the iPod is connected to.
# Contains Google's Android files: for your own use, do not publish it.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd out && sha256sum --quiet -c SHA256SUMS)
tar -czf out/ipod-android.tar.gz --transform 's,^,ipod-android/,' \
	docs/install.md scripts/install_ipod.sh tools/extract_touch_fw.py tools/ipt1g/{__init__,cpio}.py \
	out/{SHA256SUMS,zImage,android.img.gz,system.img,userdata.img,cache.img,menu.lst,ipt_1g_openiboot.img3}
ls -l out/ipod-android.tar.gz
