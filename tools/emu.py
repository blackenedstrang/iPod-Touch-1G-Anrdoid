#!/usr/bin/env python3
"""Drive Android in the emulator: tap, type, run shell commands, take screenshots.

    tools/emu.py [options] STEP...

Steps, run in order:
    boot[:N]              wait until Android has started, then N (15) seconds; do this first
    wait:N                wait N seconds
    tap:X,Y  drag:X0,Y0,X1,Y1        touch, in screen pixels (320x480)
    home[:N]  sleep[:N]   press a button, for N (0.15) seconds; from 0.6 it counts as held
    type:TEXT             text for the focused field
    sh:COMMAND            run it as root and print its output
    dump                  print the end of the kernel log (works while asleep)
    hmp:COMMAND           QEMU monitor command
    shot:NAME             screenshot, NAME.png
    off                   power Android off through its menu; must be the last step

The shell runs on the serial port of a test-only ramdisk made from
out/android.img.gz; the images that go on an iPod have none. Do not use sh:
while Android sleeps: the emulated port then interrupts for ever.
Screenshots and logs go to work/emu/run. Android's changes to the flash are
discarded first unless --keep is given; keep them only after a clean power off,
or the next start rebuilds the flash tables for many minutes.
"""
import argparse
import gzip
import json
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ipt1g import cpio  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "work/emu/run"
SERVICE = b"\nservice testshell /system/bin/sh /testshell.sh\n    user root\n"
SHELL = b"""export PATH=/sbin:/system/bin:/system/xbin LD_LIBRARY_PATH=/system/lib
export ANDROID_ROOT=/system ANDROID_DATA=/data BOOTCLASSPATH=/system/framework/core.jar:\
/system/framework/ext.jar:/system/framework/framework.jar:/system/framework/android.policy.jar:\
/system/framework/services.jar
exec /system/bin/sh </dev/ttyS0 >/dev/ttyS0 2>&1
"""


def shell_ramdisk():
    stock = (ROOT / "out/android.img.gz").read_bytes()
    rc = cpio.read(gzip.decompress(stock))["init.ipt1g.rc"]
    extra = {"init.ipt1g.rc": cpio.Entry("init.ipt1g.rc", rc.mode, rc.data + SERVICE),
             "testshell.sh": cpio.Entry("testshell.sh", rc.mode, SHELL)}
    path = RUN / "android.img.gz"
    path.write_bytes(stock + gzip.compress(cpio.write(extra)))
    return path


class Emulator:
    def __init__(self, a):
        RUN.mkdir(parents=True, exist_ok=True)
        if not a.keep:
            shutil.rmtree(ROOT / "work/emu/overlay", ignore_errors=True)
        env = dict(os.environ, INITRD=str(shell_ramdisk()))
        if a.net:
            env["WIFI"] = f"tap,ifname={a.net},script=no,downscript=no"
        if a.password:
            env["IT_WIFI_PSK"] = a.password
        if a.wav:
            env["AUDIO"] = f"driver=wav,path={a.wav}"
        for s in ("qmp", "serial"):
            (RUN / f"{s}.sock").unlink(missing_ok=True)
        self.q = subprocess.Popen(
            [ROOT / "scripts/emulate.sh", "-monitor", "none", "-qmp", f"unix:{RUN}/qmp.sock,server=on,wait=off",
             "-chardev", f"socket,id=ser,path={RUN}/serial.sock,server=on,wait=off,logfile={RUN}/serial.log",
             "-serial", "chardev:ser", "-trace", "mrvl8686_log", "-D", f"{RUN}/wifi.log"],
            env=env, stdout=open(RUN / "qemu.log", "w"), stderr=subprocess.STDOUT)
        self.con = self.connect("serial")
        self.serial = queue.Queue()
        threading.Thread(target=self.read_serial, daemon=True).start()
        qmp = self.connect("qmp")
        self.f = qmp.makefile("rw")
        self.f.readline()
        self.cmd("qmp_capabilities")

    def connect(self, name):
        while True:
            if self.q.poll() is not None:
                sys.exit(f"QEMU did not start: see {RUN}/qemu.log")
            s = socket.socket(socket.AF_UNIX)
            try:
                s.connect(f"{RUN}/{name}.sock")
                return s
            except OSError:
                time.sleep(.2)

    def cmd(self, name, **args):
        self.f.write(json.dumps({"execute": name, "arguments": args}) + "\n")
        self.f.flush()
        while True:
            r = json.loads(self.f.readline())
            if "return" in r:
                return r["return"]
            if "error" in r:
                sys.exit(f"{name}: {r['error']['desc']}")

    def hmp(self, line):
        return self.cmd("human-monitor-command", **{"command-line": line})

    def read_serial(self):
        """Runs all the time: a full socket would stop the emulator."""
        try:
            while b := self.con.recv(65536):
                self.serial.put(b)
        except OSError:
            pass

    def drain(self):
        out = b""
        while not self.serial.empty():
            out += self.serial.get()
        return out.decode("latin1").replace("\r", "")

    def sh(self, command, timeout=60):
        self.drain()
        for b in (command + '; echo E""ND\n').encode():
            self.con.sendall(bytes([b]))
            time.sleep(.004)  # the port has no flow control
        out, end = "", time.time() + timeout
        while time.time() < end and "\nEND" not in out:
            time.sleep(.2)
            out += self.drain()
        return out.partition("ND\n")[2].partition("END")[0] if "\nEND" in out else "(no answer)\n"

    def events(self, *e):
        self.cmd("input-send-event", events=list(e))

    def touch(self, x, y, down=None):
        self.events(*({"type": "abs", "data": {"axis": n, "value": int(v * 32767 / m)}}
                      for n, v, m in (("x", x, 320), ("y", y, 480))))
        if down is not None:
            self.events({"type": "btn", "data": {"down": down, "button": "left"}})

    def button(self, keys, seconds):
        for down, order in ((True, keys), (False, keys[::-1])):
            for k in order:
                self.events({"type": "key", "data": {"down": down, "key": {"type": "qcode", "data": k}}})
            if down:
                time.sleep(seconds)

    def kernel_log(self):
        for line in open(ROOT / "out/kernel/System.map"):
            if line.split()[2] == "__log_buf":
                addr = int(line.split()[0], 16) - 0xC0000000
        self.hmp(f'pmemsave {addr} 65536 "{RUN}/kmsg.bin"')
        time.sleep(.3)
        return (RUN / "kmsg.bin").read_bytes().replace(b"\0", b"").decode("latin1")

    def step(self, step):
        name, _, v = step.partition(":")
        nums = [int(n) for n in v.split(",")] if name in ("tap", "drag") else []
        if name == "boot":
            end = time.time() + 600
            while "# " not in self.drain():  # input before the shell is there jams the port
                if time.time() > end:
                    sys.exit("no shell on the serial port within 10 minutes")
                time.sleep(1)
            while not re.search(r"(?m)^1$", self.sh("getprop dev.bootcomplete", 10)):
                if time.time() > end:
                    sys.exit("Android did not start within 10 minutes")
                time.sleep(3)
            time.sleep(float(v or 15))
        elif name == "wait":
            time.sleep(float(v))
        elif name == "tap":
            self.touch(*nums)
            self.touch(*nums, down=True)
            time.sleep(.15)
            self.touch(*nums, down=False)
            time.sleep(.2)
        elif name == "drag":
            x0, y0, x1, y1 = nums
            self.touch(x0, y0)
            self.touch(x0, y0, down=True)
            for i in range(11):
                time.sleep(.05)
                self.touch(x0 + (x1 - x0) * i / 10, y0 + (y1 - y0) * i / 10)
            self.touch(x1, y1, down=False)
            time.sleep(.2)
        elif name in ("home", "sleep"):
            self.button(["meta_l", "shift", "h"] if name == "home" else ["meta_l", "l"], float(v or .15))
        elif name == "type":
            self.sh(f"input text {v}")
        elif name == "sh":
            print(f"# {v}\n{self.sh(v)}", end="", flush=True)
        elif name == "dump":
            print("\n".join(self.kernel_log().splitlines()[-25:]), flush=True)
        elif name == "hmp":
            print(self.hmp(v), flush=True)
        elif name == "off":
            self.button(["meta_l", "l"], 1.5)
            for step in "wait:3", "tap:160,345", "wait:3", "tap:90,300":
                self.step(step)
            self.q.wait(120)
        elif name == "shot":
            self.cmd("screendump", filename=str(RUN / f"{v}.png"), format="png")
        else:
            sys.exit(f"unknown step {step!r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("steps", nargs="+", metavar="STEP")
    ap.add_argument("--keep", action="store_true", help="keep Android's changes from the last run")
    ap.add_argument("--net", metavar="TAP", help="connect the access point to this TAP interface (scripts/testnet.sh)")
    ap.add_argument("--password", help="make the access point WPA2 with this password")
    ap.add_argument("--wav", help="record the headphone output to this file")
    a = ap.parse_args()
    e = Emulator(a)
    try:
        for s in a.steps:
            e.step(s)
        if e.q.poll() is not None:
            return
        (RUN / "kmsg.txt").write_text(e.kernel_log())
        e.cmd("quit")
        e.q.wait(10)
    finally:
        if e.q.poll() is None:
            e.q.kill()


if __name__ == "__main__":
    main()
