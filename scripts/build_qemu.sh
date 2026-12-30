#!/bin/bash
# Fetch, patch and build the iPod touch 1G emulator into work/qemu-ios/build.
set -euo pipefail
cd "$(dirname "$0")/.."
. ./versions.env
q=work/qemu-ios
if [ ! -d $q/.git ]; then
	git init -q $q
	git -C $q fetch -q --depth 1 "$QEMU_REPO" "$QEMU_REV"
	git -C $q -c advice.detachedHead=false checkout -q FETCH_HEAD
fi
git -C $q checkout -q -f "$QEMU_REV"
for p in patches/qemu-ios/*.patch; do
	git -C $q apply "$PWD/$p"
done
cd $q
[ -f build/build.ninja ] || ./configure --target-list=arm-softmmu --disable-werror \
	--disable-docs --disable-slirp --extra-ldflags=-lcrypto
make -C build qemu-system-arm
