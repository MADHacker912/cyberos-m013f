#!/usr/bin/env python3
"""Initialize MediaTek MT6739 CONSYS (Wi-Fi/BT) via kernel WMT ioctls."""
import array
import ctypes
import fcntl
import os
import time

# _IOC encoding for Linux ARM (32-bit)
def _IOC(d, t, nr, sz):
    return (d << 30) | (sz << 16) | (ord(t) if isinstance(t, str) else t) << 8 | nr

def _IOR(t, nr, sz): return _IOC(2, t, nr, sz)
def _IOW(t, nr, sz): return _IOC(1, t, nr, sz)
def _IOWR(t, nr, sz): return _IOC(3, t, nr, sz)

COMBO_IOCTL_SET_CHIP_ID = _IOW('w', 1, 4)
COMBO_IOCTL_GET_SOC_CHIP_ID = _IOR('w', 3, 4)
COMBO_IOCTL_DO_MODULE_INIT = _IOR('w', 4, 4)

WMT_MAGIC = 0xA0
WMT_IOCTL_SET_PATCH_NAME = _IOW(WMT_MAGIC, 4, 4)
WMT_IOCTL_SET_STP_MODE = _IOW(WMT_MAGIC, 5, 4)
WMT_IOCTL_WMT_CFG_NAME = _IOWR(WMT_MAGIC, 21, 4)
WMT_IOCTL_WMT_TELL_CHIPID = _IOW(WMT_MAGIC, 23, 4)


def main():
    chip_id = 0x6739
    if os.path.exists('/dev/wmtdetect'):
        try:
            fd = os.open('/dev/wmtdetect', os.O_RDWR)
            try:
                ret = fcntl.ioctl(fd, COMBO_IOCTL_GET_SOC_CHIP_ID, 0)
                if ret > 0:
                    chip_id = ret
            except OSError:
                pass
            for cmd, arg in [
                (COMBO_IOCTL_SET_CHIP_ID, chip_id),
                (COMBO_IOCTL_DO_MODULE_INIT, chip_id),
            ]:
                try:
                    fcntl.ioctl(fd, cmd, arg)
                except OSError as e:
                    print(f'wmtdetect ioctl {cmd:#x} err: {e}')
            os.close(fd)
        except OSError as e:
            print('open /dev/wmtdetect failed:', e)

    for _ in range(15):
        if os.path.exists('/dev/stpwmt'):
            break
        time.sleep(0.2)

    if os.path.exists('/dev/stpwmt'):
        try:
            fd = os.open('/dev/stpwmt', os.O_RDWR)
            cfg_buf = ctypes.create_string_buffer(b'/vendor/firmware/WMT_SOC.cfg', 256)
            patch = b'/vendor/firmware/ROMv2_lm_patch_1_1_hdr.bin'
            if not os.path.exists(patch):
                patch = b'/vendor/firmware/ROMv2_lm_patch_1_0_hdr.bin'
            patch_buf = ctypes.create_string_buffer(patch, 256)
            try:
                fcntl.ioctl(fd, WMT_IOCTL_WMT_TELL_CHIPID, chip_id)
            except OSError as e:
                print('TELL_CHIPID:', e)
            try:
                fcntl.ioctl(fd, WMT_IOCTL_WMT_CFG_NAME, ctypes.addressof(cfg_buf))
            except OSError as e:
                print('CFG_NAME:', e)
            try:
                fcntl.ioctl(fd, WMT_IOCTL_SET_PATCH_NAME, ctypes.addressof(patch_buf))
            except OSError as e:
                print('SET_PATCH_NAME:', e)
            try:
                fcntl.ioctl(fd, WMT_IOCTL_SET_STP_MODE, 4)
            except OSError as e:
                print('SET_STP_MODE:', e)
            os.close(fd)
        except OSError as e:
            print('open /dev/stpwmt failed:', e)

    for _ in range(15):
        if os.path.exists('/dev/wmtWifi'):
            break
        time.sleep(0.2)

    if os.path.exists('/dev/wmtWifi'):
        try:
            with open('/dev/wmtWifi', 'w') as f:
                f.write('1')
            print('wmtWifi enabled')
        except OSError as e:
            print('write /dev/wmtWifi failed:', e)


if __name__ == '__main__':
    main()
