#!/bin/bash
# Fetch the pinned upstream sources into work/ and apply our patches.
set -euo pipefail
cd "$(dirname "$0")/.."
. ./versions.env
mkdir -p work && cd work

get() { # dir repo rev
	if [ "$(git -C "$1" rev-parse HEAD 2>/dev/null)" != "$3" ]; then
		rm -rf "$1"
		git init -q "$1"
		git -C "$1" fetch -q --depth 1 "$2" "$3"
		git -C "$1" -c advice.detachedHead=false checkout -q FETCH_HEAD
	fi
	git -C "$1" checkout -q -f HEAD
	git -C "$1" clean -fdxq
}

get kernel "$KERNEL_REPO" "$KERNEL_REV"
get openiboot "$OPENIBOOT_REPO" "$OPENIBOOT_REV"
get idroid-vendor "$IDROID_VENDOR_REPO" "$IDROID_VENDOR_REV"
get toolchain "$TOOLCHAIN_REPO" "$TOOLCHAIN_REV"
for t in kernel openiboot; do
	for p in ../patches/$t/*.patch; do
		git -C $t apply "$PWD/$p"
	done
done

[ -f sdk.zip ] || curl -fsSL -o sdk.zip "$SDK_URL"
echo "$SDK_SHA1  sdk.zip" | sha1sum -c -
