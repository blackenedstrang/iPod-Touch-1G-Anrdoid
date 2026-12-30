#!/bin/bash
# Copy the images to a jailbroken iPod touch 1G over SSH. Runs on macOS or Linux.
#
#   scripts/install_ipod.sh [--wipe] [DIR]
#
# DIR holds the built images (default: out/). SSH goes to 127.0.0.1 port 2222,
# where "iproxy 2222 22" listens; IPOD=address PORT=22 uses Wi-Fi instead.
# Only /private/var/idroid and /boot/menu.lst are written. An existing
# userdata.img is kept unless --wipe is given.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
wipe=
if [ "${1:-}" = --wipe ]; then wipe=1; shift; fi
dir=${1:-$here/out}
dest=/private/var/idroid
tmp=$(mktemp -d)
ctl=$tmp/s
ipod() {
	ssh -p "${PORT:-2222}" -o ControlMaster=auto -o ControlPersist=yes -o ControlPath="$ctl" \
		-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
		-o HostKeyAlgorithms=+ssh-rsa -o KexAlgorithms=+diffie-hellman-group14-sha1 \
		"root@${IPOD:-127.0.0.1}" "$@"
}
trap 'ipod -O exit 2>/dev/null || true; rm -rf "$tmp"' EXIT
sum() { shasum -a 256 | cut -d" " -f1; }
die() { echo "error: $*" >&2; exit 1; }

echo "== Checking the images in $dir"
(cd "$dir" && shasum -a 256 -c SHA256SUMS) || die "the images are damaged or incomplete"

echo "== Connecting (password: alpine, unless you changed it)"
model=$(ipod 'uname -m' </dev/null) || die "no SSH connection to the iPod"
[ "$model" = iPod1,1 ] || die "this is a $model, not an iPod touch 1G (iPod1,1)"

echo "== Adding your iPod's touch firmware to the ramdisk"
cp "$dir/android.img.gz" "$tmp/android.img.gz"
ipod 'cat /usr/share/firmware/multitouch/iPod.mtprops ||
	cat /private/var/stash/share/firmware/multitouch/iPod.mtprops' </dev/null >"$tmp/iPod.mtprops" 2>/dev/null ||
	die "iPod.mtprops not found; is this iPhone OS 3.x?"
python3 "$here/tools/extract_touch_fw.py" "$tmp/iPod.mtprops" "$tmp/android.img.gz" ||
	die "could not choose the firmware; run tools/extract_touch_fw.py by hand (docs/setup-guide.md)"

files="zImage system.img cache.img android.img.gz"
if [ -n "$wipe" ] || ! ipod "test -f $dest/userdata.img" </dev/null; then
	files="$files userdata.img"
else
	echo "== Keeping the Android data already on the iPod (--wipe replaces it)"
fi

ipod "mkdir -p $dest /boot" </dev/null
need=0
for f in $files; do
	size=$(wc -c <"$dir/$f")
	ipod "test -f $dest/$f" </dev/null || need=$((need + size / 1024))
done
free=$(ipod 'df -k /private/var' </dev/null | awk 'END { print $(NF-2) }')
[ "$free" -gt $((need + 51200)) ] || die "needs $((need / 1024 + 50)) MB free, the iPod has $((free / 1024)) MB"

unzip=cat zip=cat
if ipod 'command -v gunzip >/dev/null' </dev/null; then unzip="gunzip -c" zip="gzip -1 -c"; fi
for f in $files; do
	src=$dir/$f
	[ "$f" = android.img.gz ] && src=$tmp/$f
	echo "== Copying $f"
	$zip <"$src" | ipod "$unzip >$dest/$f"
	if ipod 'command -v sha256sum >/dev/null' </dev/null; then
		got=$(ipod "sha256sum <$dest/$f" </dev/null | cut -d" " -f1)
	else
		got=$(ipod "cat $dest/$f" </dev/null | sum)
	fi
	[ "$got" = "$(sum <"$src")" ] || die "$f did not arrive intact; run this again"
done

# Last, so that the menu never offers an incomplete Android.
ipod 'test ! -f /boot/menu.lst || test -f /boot/menu.lst.before-android ||
	cp /boot/menu.lst /boot/menu.lst.before-android' </dev/null
ipod 'cat >/boot/menu.lst' <"$dir/menu.lst"
ipod 'sync; sync' </dev/null
echo "== Done. Turn the iPod off with the slider now; see docs/setup-guide.md, step 5."
