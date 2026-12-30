#!/bin/bash
# Build the Android 2.2 programs the SDK image lacks. Called by scripts/build.sh.
#   native/build.sh WPA_SUPPLICANT_6 NDK_API8_ROOT CROSS_COMPILE OUT
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
wpa=$1/wpa_supplicant usr=$2/usr cross=$3 out=$4
mkdir -p "$out"

cc() {
	"${cross}gcc" -nostdinc -isystem "$("${cross}gcc" -print-file-name=include)" \
		-isystem "$("${cross}gcc" -print-file-name=include-fixed)" -isystem "$usr/include" -I"$here/include" \
		-DANDROID -D__ANDROID__ -march=armv5te -msoft-float -mthumb-interwork -mabi=aapcs-linux \
		-fno-short-enums -fno-stack-protector -fPIC -fno-strict-aliasing -Os -g0 "$@"
}
ld() { # output first
	cc -nostdlib -Wl,-z,noexecstack -Wl,--no-undefined -Wl,--hash-style=sysv -Wl,-s -L"$usr/lib" -Wl,-rpath-link,"$usr/lib" -o "$@"
}
cp "$here/wpa_supplicant.conf" "$here/dhcpcd.conf" "$out/"
gcclib=$("${cross}gcc" -print-libgcc-file-name)

cc -Wall -Wextra -c "$here/lights.c" -o "$out/lights.o"
ld "$out/lights.ipt1g.so" -shared -Wl,-soname,lights.ipt1g.so "$out/lights.o" -llog -lc "$gcclib"

src="config.c config_file.c blacklist.c scan.c events.c main.c wpa_supplicant.c wpas_glue.c ctrl_iface.c ctrl_iface_unix.c
	src/utils/common.c src/utils/wpa_debug.c src/utils/wpabuf.c src/utils/os_unix.c src/utils/eloop.c src/utils/base64.c
	src/crypto/aes.c src/crypto/aes_wrap.c src/crypto/md5.c src/crypto/rc4.c src/crypto/sha1.c
	src/common/wpa_common.c src/common/ieee802_11_common.c
	src/rsn_supp/wpa.c src/rsn_supp/wpa_ie.c src/rsn_supp/preauth.c src/rsn_supp/pmksa_cache.c
	src/drivers/drivers.c src/drivers/driver_wext.c src/drivers/scan_helpers.c src/l2_packet/l2_packet_linux.c"
objs=
for f in $src; do
	o=$out/wpa_$(basename "$f" .c).o
	(cd "$wpa" && cc -w -I. -Isrc -Isrc/common -Isrc/crypto -Isrc/drivers -Isrc/l2_packet -Isrc/rsn_supp -Isrc/utils \
		-DCONFIG_BACKEND_FILE -DCONFIG_CTRL_IFACE -DCONFIG_CTRL_IFACE_UNIX -DCONFIG_DRIVER_WEXT \
		-DCONFIG_ANDROID_LOG -DWPA_IGNORE_CONFIG_ERRORS -DWPA_UNICODE_SSID -DEAP_TLS_NONE -DINTERNAL_AES -DINTERNAL_SHA1 -DINTERNAL_MD5 \
		-include byteswap.h \
		-c "$f" -o "$o")
	objs="$objs $o"
done
# The bare-metal default layout leaves the program headers out of memory, where
# Android's linker reads them.
"${cross}ld" -z max-page-size=0x1000 --verbose | sed '1,/^=====/d;/^=====/,$d' |
	sed 's/^\( *PROVIDE (__executable_start = [^;]*;\).*/\1 . = 0x8000 + SIZEOF_HEADERS;/' >"$out/android.ld"
grep -q SIZEOF_HEADERS "$out/android.ld"
# shellcheck disable=SC2086
ld "$out/wpa_supplicant" -Wl,-T,"$out/android.ld" -Wl,-z,max-page-size=0x1000 -Wl,-dynamic-linker,/system/bin/linker "$usr/lib/crtbegin_dynamic.o" $objs \
	-llog -lc "$gcclib" "$usr/lib/crtend_android.o"
