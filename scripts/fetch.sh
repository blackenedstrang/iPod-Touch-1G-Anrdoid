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
get wpa_supplicant_6 "$WPA_REPO" "$WPA_REV"
for t in kernel openiboot wpa_supplicant_6; do
	for p in ../patches/$t/*.patch; do
		git -C $t apply "$PWD/$p"
	done
done

[ -f sdk.zip ] || curl -fsSL -o sdk.zip "$SDK_URL"
echo "$SDK_SHA1  sdk.zip" | sha1sum -c -

# The clicks, alarms and notifications the SDK image names but leaves out.
rm -rf sounds && mkdir sounds
curl -fsSL "$SOUNDS_URL" | tar -xz -C sounds

# Android's C library and headers for API 8; the compiler is the one above.
[ -f ndk.tar.bz2 ] || curl -fsSL -o ndk.tar.bz2 "$NDK_URL"
echo "$NDK_SHA1  ndk.tar.bz2" | sha1sum -c -
rm -rf ndk && mkdir ndk
tar -xjf ndk.tar.bz2 -C ndk --strip-components=1 --wildcards '*/platforms'
