#!/bin/bash
# Give the emulator's access point a network: DHCP, DNS and a web page on the
# TAP interface "iptap". Run as root; needs iproute2 and dnsmasq. Stop with ^C.
# Then: tools/emu.py --net iptap ...
set -euo pipefail
dir=$(mktemp -d)
trap 'kill $(jobs -p) 2>/dev/null; ip link del iptap; rm -rf "$dir"' EXIT
ip tuntap add dev iptap mode tap
ip addr add 10.0.9.1/24 dev iptap
ip link set iptap up
echo '<title>It works</title><h1>Wi-Fi works</h1>' >"$dir/index.html"
dnsmasq --keep-in-foreground --interface=iptap --bind-interfaces --except-interface=lo --no-resolv --no-hosts \
	--address=/#/10.0.9.1 --dhcp-range=10.0.9.50,10.0.9.60,1h --dhcp-leasefile="$dir/leases" --log-queries --log-facility=- &
python3 -m http.server 80 --bind 10.0.9.1 --directory "$dir" &
wait
