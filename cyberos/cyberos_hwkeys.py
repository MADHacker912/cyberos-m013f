#!/usr/bin/env python3
"""Hardware key listener for SM-M013F (mtk-kpd: Power, Vol+, Vol-)."""
import os
import struct
import subprocess
import time

EVENT_FMT = "llHHi"
EVENT_SIZE = struct.calcsize(EVENT_FMT)
EV_KEY = 1
KEY_VOLUMEDOWN = 114
KEY_VOLUMEUP = 115
KEY_POWER = 116


def find_kpd_device():
    try:
        with open("/proc/bus/input/devices") as f:
            block = ""
            for line in f:
                if line.strip() == "":
                    if "mtk-kpd" in block:
                        for part in block.split():
                            if part.startswith("event"):
                                return f"/dev/input/{part}"
                    block = ""
                else:
                    block += line
    except Exception:
        pass
    return "/dev/input/event2"


def read_brightness():
    try:
        with open("/sys/class/backlight/panel/brightness") as f:
            return int(f.read().strip())
    except Exception:
        return 128


def set_brightness(val):
    val = max(0, min(255, int(val)))
    subprocess.Popen(f"echo {val} | sudo tee /sys/class/backlight/panel/brightness >/dev/null 2>&1", shell=True)


def main():
    dev = find_kpd_device()
    if not os.path.exists(dev):
        return
    screen_on = True
    saved_bright = 128
    vol_dn_press = 0.0

    with open(dev, "rb") as f:
        while True:
            data = f.read(EVENT_SIZE)
            if len(data) < EVENT_SIZE:
                time.sleep(0.1)
                continue
            _, _, ev_type, code, value = struct.unpack(EVENT_FMT, data)
            if ev_type != EV_KEY:
                continue
            if code == KEY_POWER and value == 1:
                if screen_on:
                    cur = read_brightness()
                    if cur > 10:
                        saved_bright = cur
                    set_brightness(0)
                    open("/tmp/cyberos_lock_req", "w").close()
                    screen_on = False
                else:
                    set_brightness(saved_bright)
                    subprocess.Popen(
                        "DISPLAY=:0 xdotool search --name cyberos-shell windowactivate windowraise",
                        shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                    screen_on = True
            elif code == KEY_VOLUMEUP and value == 1:
                set_brightness(min(255, read_brightness() + 30))
                screen_on = True
            elif code == KEY_VOLUMEDOWN:
                if value == 1:
                    vol_dn_press = time.time()
                elif value == 0:
                    if time.time() - vol_dn_press > 0.7:
                        subprocess.Popen(
                            "DISPLAY=:0 xdotool search --name cyberos-shell windowactivate windowraise",
                            shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        )
                    else:
                        set_brightness(max(16, read_brightness() - 30))


if __name__ == "__main__":
    main()
