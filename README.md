<p align="center">
  <img src="assets/logo.svg" width="180" alt="CyberOS Logo" />
</p>

<h1 align="center">CyberOS // Samsung Galaxy M01 Core (SM-M013F)</h1>

<p align="center">
  Native ARMv7 Linux Kali-style Smartphone OS for <b>Samsung Galaxy M01 Core (SM-M013F / a01core, MediaTek MT6739WW)</b> built on postmarketOS + custom kernel patches + Cyberpunk touch shell.
</p>

> **Note:** This project is still under active development and is **not finished yet** — more updates, hardware refinements, and new features are on the way!

---

## Features
- **Custom Cyberpunk Smartphone Shell (`cyberos/`):**
  - Passwordless swipe-to-unlock lockscreen + persistent top navigation bar (`HOME | CLOSE | KBD | LOCK`).
  - **Kali Arsenal:** Touch launcher for 14 pre-installed native `armv7` tools (`nmap`, `tcpdump`, `tshark`, `aircrack-ng`, `hydra`, `sqlmap`, `nikto`, `gobuster`, `ffuf`, `john`, `masscan`, `macchanger`, `netcat`, `whois`).
  - **Direct Hardware Settings:** Display backlight slider (`/sys/class/backlight/panel/brightness`), Flashlight/Torch (`/sys/class/leds/S2MU005_TORCH_LED/brightness`), Wi-Fi & Bluetooth (`CONSYS_6739` WMT ioctl init), Battery/RAM/Temp telemetry, Reboot/Power Off.
  - **3rd-Party App Store (`CYBERPKG`):** 1-tap Alpine `.apk` install/remove, local `.apk` installer, `pip` & `git clone` tool installer with built-in on-screen touch keyboard.
- **Patched Kernel (`4.14.141`):**
  - `fix-mtkfb-display.patch`: Disables `DISP_OPT_IDLE_MGR`, `DISP_OPT_SODI_SUPPORT`, `DISP_OPT_BYPASS_OVL`, `DISP_OPT_SHARE_SRAM`, `DISP_OPT_ESD_CHECK_RECOVERY` to keep `mtkfb` in stable `DIRECT_LINK` mode without black-pixel flickering.
  - `consoleblank=0` in `kernel-cmdline.conf`.

---

## Repository Structure
- `cyberos/` — Python/Pygame Cyberpunk Phone Shell, Topbar, Openbox config, Xorg `10-fbdev.conf`, `mtk_connsys_init.py`.
- `pmaports/device/testing/linux-samsung-m013f/` — Kernel `APKBUILD`, `config-samsung-m013f.armv7`, and patches.
- `pmaports/device/testing/device-samsung-m013f/` — Device package, `deviceinfo`, `kernel-cmdline.conf`, post-install hooks.
- `assets/logo.svg` — Project logo.

---

## Installation Guide (`SM-M013F` Binary U7)

### 1. Unlock Bootloader (Prerequisite)
1. Boot stock Android, connect to **Wi-Fi**, enable **Developer Options** (tap Build Number 7x), and enable **OEM unlocking**.
2. Power off, hold **Volume Up + Volume Down**, and plug in USB to enter Download Mode warning screen.
3. Long-press **Volume Up** -> confirm **Unlock Bootloader** (wipes device).
4. Complete minimal setup + Wi-Fi sync so **`KG STATE : Checking`** and **`OEM LOCK : OFF (U)`** appear in Download Mode.

### 2. Build Packages & Rootfs with `pmbootstrap`
```bash
# Copy device & kernel ports into your pmaports tree
cp -r pmaports/device/testing/* <pmaports>/device/testing/

pmbootstrap config device samsung-m013f
pmbootstrap config ui i3wm
pmbootstrap config service_manager openrc
pmbootstrap config extra_packages "openbox,py3-pygame,xdotool,st,onboard,xf86-video-fbdev,font-dejavu,aircrack-ng,nmap,hydra,sqlmap,nikto,gobuster,ffuf,john,masscan,macchanger,tcpdump,tshark,netcat-openbsd,whois,tmux,neovim,htop,bluez,openssh,curl,git,bash,zsh,python3,py3-pip"

pmbootstrap -y build linux-samsung-m013f device-samsung-m013f
pmbootstrap -y install --password cyberdeck --filesystem ext4
pmbootstrap -y export ./out
```

### 3. Prepare Odin4 Flash Archives
`SM-M013F` requires `SEANDROIDENFORCE` + `avbtool` hash footer on `boot.img` and a patched stock `vbmeta.img` (byte `0x7b` set to `0x03`, `Flags: 3`):
```bash
cp out/boot.img boot_fixed.img
printf 'SEANDROIDENFORCE' >> boot_fixed.img
python3 avbtool.py add_hash_footer --image boot_fixed.img --partition_size 33554432 --partition_name boot --key testkey_rsa4096.pem --algorithm SHA256_RSA4096

# Pack AP (vbmeta.img + boot.img) and UMS (userdata.img)
tar -cf cyberos_ap.tar vbmeta.img boot.img
cp out/samsung-m013f.img userdata.img
tar -cf cyberos_ums.tar userdata.img
```

### 4. Flash via Official Samsung `odin4`
```bash
sudo rmmod cdc_acm 2>/dev/null || true
./odin4 -a cyberos_ap.tar -u cyberos_ums.tar --reboot
```

### 5. Connect via USB RNDIS SSH
```bash
sudo ip addr replace 172.16.42.2/24 dev <usb-iface>
ssh obito@172.16.42.1   # password: cyberdeck
```
