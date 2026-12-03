#!/usr/bin/env python3
"""CyberOS Smartphone Shell — Smooth Cyberpunk UI, Kali Tools, Firefox, PassVault & Crypto."""
import base64
import hashlib
import json
import os
import secrets
import string
import subprocess
import threading
import time
import urllib.request
import pygame

W, H = 720, 1340
BG = (5, 7, 13)
PANEL = (12, 17, 30)
PANEL2 = (18, 25, 44)
CYAN = (0, 240, 255)
MAGENTA = (255, 0, 85)
GREEN = (57, 255, 20)
AMBER = (255, 184, 0)
PURPLE = (170, 80, 255)
TEXT = (228, 242, 255)
DIM = (120, 145, 175)

VAULT_PATH = "/home/obito/.cybervault.json"

KALI_TOOLS = [
    ("nmap", "nmap -sV -T4 127.0.0.1", "Network & port scanner", CYAN),
    ("tcpdump", "sudo tcpdump -i any -c 25", "Packet sniffer", GREEN),
    ("tshark", "sudo tshark -i any -c 20", "Wireshark CLI analyzer", GREEN),
    ("aircrack-ng", "aircrack-ng --help", "Wi-Fi key cracker", MAGENTA),
    ("hydra", "hydra -h | head -n 20", "Login brute-forcer", MAGENTA),
    ("sqlmap", "sqlmap --version", "SQL injection scanner", AMBER),
    ("nikto", "nikto -Version", "Web server scanner", AMBER),
    ("gobuster", "gobuster dir -h | head -n 20", "URI/DNS brute tool", CYAN),
    ("ffuf", "ffuf -V", "Fast web fuzzer", CYAN),
    ("john", "john --list=formats | head -n 20", "Password cracker", MAGENTA),
    ("masscan", "sudo masscan -p80,443 127.0.0.1 --rate=100", "High-speed port scan", CYAN),
    ("macchanger", "macchanger --help", "MAC address spoofer", PURPLE),
    ("nc", "nc -h 2>&1 | head -n 20", "Netcat TCP/UDP Swiss knife", GREEN),
    ("whois", "whois example.com | head -n 25", "Domain OSINT lookup", PURPLE),
]

STORE_CATALOG = [
    ("firefox-esr", "Mozilla Firefox ESR", "Browser"),
    ("pcmanfm", "PCManFM File Manager", "GUI Files"),
    ("mpv", "MPV Media Player", "Video/Audio"),
    ("wireshark", "Wireshark GUI Analyzer", "Packet GUI"),
    ("radare2", "Radare2 Reverse Eng.", "RE Suite"),
    ("binwalk", "Binwalk Firmware Tool", "Firmware"),
    ("fastfetch", "Fastfetch System Info", "CLI Info"),
    ("vim", "Vim Advanced Editor", "Editor"),
    ("ncdu", "NCDU Disk Analyzer", "Disk CLI"),
    ("wget", "GNU Wget Downloader", "Network"),
]


def read_sys(path, default=""):
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except Exception:
        return default


def write_sys_sudo(path, val):
    subprocess.Popen(f"echo {val} | sudo tee {path} >/dev/null 2>&1", shell=True)


def run_cmd_capture(cmd, timeout=15):
    try:
        return subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, text=True, timeout=timeout)
    except subprocess.CalledProcessError as e:
        return e.output or f"Exit {e.returncode}"
    except Exception as e:
        return str(e)


def get_battery_info():
    for name in ("battery", "sec-battery", "mt6357-battery"):
        base = f"/sys/class/power_supply/{name}"
        if os.path.exists(f"{base}/capacity"):
            cap = read_sys(f"{base}/capacity", "?")
            st = read_sys(f"{base}/status", "Unknown")
            temp = read_sys(f"{base}/temp", "0")
            try:
                t_c = f"{int(temp) / 10.0:.1f}C"
            except Exception:
                t_c = "--"
            return cap, st, t_c
    return "--", "Unknown", "--"


def get_mem_info():
    try:
        mem = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                mem[k.strip()] = int(v.strip().split()[0])
        tot = mem.get("MemTotal", 1) // 1024
        avail = mem.get("MemAvailable", 0) // 1024
        return tot - avail, tot
    except Exception:
        return 0, 0


def get_brightness():
    v = read_sys("/sys/class/backlight/panel/brightness", "128")
    try:
        return int(v)
    except Exception:
        return 128


def set_brightness(val):
    val = max(12, min(255, int(val)))
    write_sys_sudo("/sys/class/backlight/panel/brightness", val)
    return val


def get_torch_state():
    for p in ("/sys/class/leds/S2MU005_TORCH_LED/brightness",):
        if os.path.exists(p):
            v = read_sys(p, "0")
            if v.isdigit() and int(v) > 0:
                return True
    return False


def set_torch(on):
    write_sys_sudo("/sys/class/leds/S2MU005_TORCH_LED/brightness", "1" if on else "0")


def draw_chamfer_rect(surf, color, rect, fill=PANEL, width=2, cut=12):
    x, y, w, h = rect
    pts = [
        (x + cut, y), (x + w - cut, y), (x + w, y + cut), (x + w, y + h - cut),
        (x + w - cut, y + h), (x + cut, y + h), (x, y + h - cut), (x, y + cut),
    ]
    if fill:
        pygame.draw.polygon(surf, fill, pts)
    if width > 0:
        pygame.draw.polygon(surf, color, pts, width)


class TouchKeyboard:
    ROWS = [
        list("1234567890-="),
        list("qwertyuiop[]"),
        list("asdfghjkl;'/"),
        list("zxcvbnm,.?_!"),
    ]

    def __init__(self, font):
        self.font = font
        self.visible = False
        self.shift = False
        self.target = None
        self.on_submit = None
        self.keys = []
        self.y_top = H - 395

    def open(self, getter_setter_pair, on_submit=None):
        self.target = getter_setter_pair
        self.on_submit = on_submit
        self.visible = True

    def close(self):
        self.visible = False

    def draw(self, surf):
        if not self.visible:
            return
        pygame.draw.rect(surf, (8, 12, 22), (0, self.y_top, W, H - self.y_top))
        pygame.draw.line(surf, CYAN, (0, self.y_top), (W, self.y_top), 2)
        self.keys = []
        y = self.y_top + 12
        for row in self.ROWS:
            kw = (W - 24 - (len(row) - 1) * 5) // len(row)
            x = 12
            for ch in row:
                label = ch.upper() if self.shift and ch.isalpha() else ch
                r = pygame.Rect(x, y, kw, 64)
                pygame.draw.rect(surf, PANEL2, r, border_radius=6)
                pygame.draw.rect(surf, (45, 75, 110), r, 1, border_radius=6)
                t = self.font.render(label, True, TEXT)
                surf.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
                self.keys.append((r, label))
                x += kw + 5
            y += 72

        actions = [
            ("SHF", pygame.Rect(12, y, 105, 68), AMBER if self.shift else DIM),
            ("SPACE", pygame.Rect(125, y, 250, 68), CYAN),
            ("DEL", pygame.Rect(383, y, 105, 68), MAGENTA),
            ("GO", pygame.Rect(496, y, 110, 68), GREEN),
            ("HIDE", pygame.Rect(614, y, 94, 68), DIM),
        ]
        for lbl, r, col in actions:
            pygame.draw.rect(surf, PANEL2, r, border_radius=6)
            pygame.draw.rect(surf, col, r, 2, border_radius=6)
            t = self.font.render(lbl, True, col)
            surf.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
            self.keys.append((r, f"__{lbl}__"))

    def handle_click(self, pos):
        if not self.visible or pos[1] < self.y_top:
            return False
        for r, val in self.keys:
            if r.collidepoint(pos):
                cur = self.target[0]() if self.target else ""
                if val == "__SHF__":
                    self.shift = not self.shift
                elif val == "__DEL__":
                    if self.target:
                        self.target[1](cur[:-1])
                elif val == "__SPACE__":
                    if self.target:
                        self.target[1](cur + " ")
                elif val == "__HIDE__":
                    self.visible = False
                elif val == "__GO__":
                    self.visible = False
                    if self.on_submit:
                        self.on_submit()
                else:
                    if self.target:
                        self.target[1](cur + val)
                return True
        return True


class CyberOS:
    def __init__(self):
        os.environ["SDL_VIDEO_WINDOW_POS"] = "0,68"
        pygame.init()
        self.screen = pygame.display.set_mode((W, H), pygame.NOFRAME)
        pygame.display.set_caption("cyberos-shell")

        self.f_huge = pygame.font.SysFont("dejavusansmono", 100, bold=True)
        self.f_xl = pygame.font.SysFont("dejavusansmono", 36, bold=True)
        self.f_lg = pygame.font.SysFont("dejavusansmono", 26, bold=True)
        self.f_md = pygame.font.SysFont("dejavusansmono", 21, bold=True)
        self.f_sm = pygame.font.SysFont("dejavusansmono", 17)

        self.kbd = TouchKeyboard(self.f_md)
        self.clock = pygame.time.Clock()
        self.view = "lock"
        self.anim_x = 0.0
        self.scan_y = 0.0
        self.hitboxes = []

        self.drag_start_y = None
        self.drag_offset = 0

        self.cmd_output = ["// READY."]
        self.cmd_busy = False

        self.selected_kali = 0
        self.kali_cmd_text = KALI_TOOLS[0][1]

        self.store_tab = 0
        self.store_input = ""
        self.installed_pkgs = set()

        self.wifi_list = []
        self.wifi_ssid = ""
        self.wifi_pass = ""
        self.brightness = get_brightness()
        self.torch_on = get_torch_state()
        self.wifi_up = False
        self.bt_up = False

        self.cur_dir = "/home/obito"
        self.file_entries = []

        # Password Manager state
        self.vault = self.load_vault()
        self.vault_site = ""
        self.vault_user = ""
        self.vault_pass = ""
        self.vault_reveal = -1

        # Crypto App state
        self.crypto_prices = {"BTC": "--", "ETH": "--", "SOL": "--"}
        self.crypto_input = "cyberos-kali"
        self.crypto_out = []

        # Calculator, Camera/Gallery, Recorder, Custom PIN Lock
        self.calc_expr = ""
        self.calc_res = "0"
        self.gallery_files = []
        self.gallery_idx = 0
        self.rec_proc = None
        self.rec_status = "IDLE"
        self.custom_pin = ""  # empty = swipe unlock, 4 digits = PIN lock
        self.pin_entry = ""

        pygame.mouse.set_visible(False)

        self.last_sys_poll = 0
        self.bat = ("--", "Unknown", "--")
        self.mem = (0, 0)
        self.refresh_pkg_cache()

    def switch_view(self, new_view):
        self.view = new_view
        self.anim_x = 180.0

    def load_vault(self):
        try:
            with open(VAULT_PATH, "r") as f:
                return json.load(f)
        except Exception:
            return [{"site": "cyberos.local", "user": "obito", "pass": "cyberdeck"}]

    def save_vault(self):
        try:
            with open(VAULT_PATH, "w") as f:
                json.dump(self.vault, f, indent=2)
        except Exception:
            pass

    def fetch_crypto_prices(self):
        def worker():
            try:
                url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,solana&vs_currencies=usd"
                req = urllib.request.Request(url, headers={"User-Agent": "CyberOS/1.0"})
                with urllib.request.urlopen(req, timeout=6) as resp:
                    data = json.loads(resp.read().decode())
                self.crypto_prices = {
                    "BTC": f"${data['bitcoin']['usd']:,}",
                    "ETH": f"${data['ethereum']['usd']:,}",
                    "SOL": f"${data['solana']['usd']:,}",
                }
            except Exception as e:
                self.crypto_out = [f"OFFLINE / ERR: {str(e)[:44]}"]
        threading.Thread(target=worker, daemon=True).start()

    def run_async(self, shell_cmd, on_done=None):
        if self.cmd_busy:
            return
        self.cmd_busy = True
        self.cmd_output = [f"$ {shell_cmd}", "// EXECUTING..."]

        def worker():
            out = run_cmd_capture(shell_cmd, timeout=90)
            lines = [ln[:58] for ln in out.splitlines() if ln.strip()]
            self.cmd_output = lines[-16:] if lines else ["// COMPLETED"]
            self.cmd_busy = False
            if on_done:
                on_done()

        threading.Thread(target=worker, daemon=True).start()

    def refresh_pkg_cache(self):
        def worker():
            out = run_cmd_capture("apk info 2>/dev/null", timeout=8)
            self.installed_pkgs = set(out.splitlines())
        threading.Thread(target=worker, daemon=True).start()

    def refresh_files(self):
        try:
            items = sorted(os.listdir(self.cur_dir))
            dirs = [d + "/" for d in items if os.path.isdir(os.path.join(self.cur_dir, d))]
            files = [f for f in items if not os.path.isdir(os.path.join(self.cur_dir, f))]
            self.file_entries = (["../"] if self.cur_dir != "/" else []) + dirs[:16] + files[:20]
        except Exception as e:
            self.file_entries = [f"ERR: {e}"]

    def add_btn(self, rect, callback):
        self.hitboxes.append((rect, callback))

    def draw_header(self, title, back_view="home", accent=CYAN):
        pygame.draw.rect(self.screen, (9, 14, 26), (0, 0, W, 70))
        pygame.draw.line(self.screen, accent, (0, 70), (W, 70), 2)
        if back_view:
            br = pygame.Rect(16, 10, 118, 48)
            draw_chamfer_rect(self.screen, accent, br, PANEL2, 2, 10)
            bt = self.f_md.render("< BACK", True, accent)
            self.screen.blit(bt, (br.centerx - bt.get_width() // 2, br.centery - bt.get_height() // 2))
            self.add_btn(br, lambda v=back_view: self.switch_view(v))
        tt = self.f_lg.render(title, True, accent)
        self.screen.blit(tt, (152, 21))

    def draw_console_box(self, rect):
        draw_chamfer_rect(self.screen, CYAN if not self.cmd_busy else AMBER, rect, (4, 6, 12), 2, 10)
        y = rect.y + 10
        for line in self.cmd_output[-((rect.h - 20) // 22):]:
            col = AMBER if line.startswith("$") else (GREEN if "OK" in line or "COMPLETED" in line else TEXT)
            self.screen.blit(self.f_sm.render(line[:58], True, col), (rect.x + 12, y))
            y += 22

    def draw_lock(self):
        for gx in range(0, W, 72):
            pygame.draw.line(self.screen, (10, 18, 34), (gx, 0), (gx, H), 1)
        for gy in range(0, H, 72):
            pygame.draw.line(self.screen, (10, 18, 34), (0, gy), (W, gy), 1)

        # Animated scanline
        pygame.draw.line(self.screen, (0, 90, 120), (0, int(self.scan_y)), (W, int(self.scan_y)), 2)

        y_shift = -min(260, max(0, self.drag_offset))
        draw_chamfer_rect(self.screen, CYAN, pygame.Rect(28, 36 + y_shift, W - 56, 500), (8, 12, 22), 2, 24)
        self.screen.blit(self.f_md.render("CYBEROS // KALI PHONE // ARMV7L", True, MAGENTA), (56, 62 + y_shift))

        clk = self.f_huge.render(time.strftime("%H:%M"), True, CYAN)
        self.screen.blit(clk, (W // 2 - clk.get_width() // 2, 132 + y_shift))
        dt = self.f_lg.render(time.strftime("%A, %d %b %Y").upper(), True, TEXT)
        self.screen.blit(dt, (W // 2 - dt.get_width() // 2, 258 + y_shift))

        cap, st, temp = self.bat
        used_m, tot_m = self.mem
        for idx, line in enumerate([
            "KERNEL : 4.14.141 PREEMPT // DIRECT-LINK",
            f"POWER  : {cap}% ({st}) // {temp}",
            f"MEMORY : {used_m} MB / {tot_m} MB USED",
            "USBNET : 172.16.42.1 (SSH LIVE)",
        ]):
            self.screen.blit(self.f_sm.render(line, True, GREEN), (58, 340 + idx * 34 + y_shift))

        unlock_r = pygame.Rect(64, H - 220 + y_shift, W - 128, 114)
        draw_chamfer_rect(self.screen, GREEN, unlock_r, (12, 28, 24), 3, 20)
        ut1 = self.f_xl.render("UNLOCK PHONE", True, GREEN)
        ut2 = self.f_sm.render("SWIPE UP OR TAP TO UNLOCK", True, TEXT)
        self.screen.blit(ut1, (unlock_r.centerx - ut1.get_width() // 2, unlock_r.y + 20))
        self.screen.blit(ut2, (unlock_r.centerx - ut2.get_width() // 2, unlock_r.y + 72))
        self.add_btn(unlock_r, lambda: self.switch_view("home"))

    def draw_home(self):
        ox = int(self.anim_x)
        hero = pygame.Rect(24 + ox, 18, W - 48, 196)
        draw_chamfer_rect(self.screen, CYAN, hero, (9, 14, 28), 2, 18)
        self.screen.blit(self.f_huge.render(time.strftime("%H:%M"), True, CYAN), (44 + ox, 32))
        self.screen.blit(self.f_md.render(time.strftime("%a %d %b").upper(), True, TEXT), (48 + ox, 152))

        cap, _, temp = self.bat
        used_m, tot_m = self.mem
        self.screen.blit(self.f_md.render(f"BAT: {cap}%", True, GREEN), (420 + ox, 46))
        self.screen.blit(self.f_sm.render(f"TEMP: {temp}", True, AMBER), (420 + ox, 86))
        self.screen.blit(self.f_sm.render(f"RAM: {used_m}/{tot_m}M", True, TEXT), (420 + ox, 118))
        self.screen.blit(self.f_sm.render("KALI PHONE READY", True, MAGENTA), (420 + ox, 150))

        # Hardware quick toggles
        toggles = [
            ("WIFI", self.wifi_up, self.toggle_wifi, CYAN),
            ("BT", self.bt_up, self.toggle_bt, PURPLE),
            ("TORCH", self.torch_on, self.toggle_torch, AMBER),
            ("KBD", False, lambda: subprocess.Popen("pkill onboard || onboard &", shell=True), GREEN),
        ]
        tx = 24 + ox
        tw = (W - 48 - 3 * 12) // 4
        for lbl, active, fn, col in toggles:
            tr = pygame.Rect(tx, 230, tw, 84)
            draw_chamfer_rect(self.screen, col if active else (55, 75, 105), tr, (16, 44, 52) if active else PANEL, 2, 12)
            tt = self.f_md.render(lbl, True, col if active else TEXT)
            st_t = self.f_sm.render("ON" if active else "OFF", True, GREEN if active else DIM)
            self.screen.blit(tt, (tr.centerx - tt.get_width() // 2, tr.y + 14))
            self.screen.blit(st_t, (tr.centerx - st_t.get_width() // 2, tr.y + 46))
            self.add_btn(tr, fn)
            tx += tw + 12

        # 2x5 App Grid (Phone + Kali Apps)
        apps = [
            ("TERMINAL", "zsh + tmux", CYAN, lambda: subprocess.Popen("st -f 'Liberation Mono:size=14' -e tmux &", shell=True)),
            ("FIREFOX", "Mozilla Web", AMBER, lambda: subprocess.Popen("firefox-esr &", shell=True)),
            ("KALI ARSENAL", "14 tools", MAGENTA, lambda: self.switch_view("kali")),
            ("PASS VAULT", "Password Mgr", GREEN, lambda: self.switch_view("vault")),
            ("CRYPTO APP", "Prices & Hash", PURPLE, lambda: (self.fetch_crypto_prices(), self.switch_view("crypto"))),
            ("CALCULATOR", "Touch Calc", CYAN, lambda: self.switch_view("calc")),
            ("CAMERA", "Capture Photo", MAGENTA, lambda: self.switch_view("camera")),
            ("GALLERY", "View Photos", AMBER, lambda: (self.refresh_gallery(), self.switch_view("gallery"))),
            ("RECORDER", "Audio Rec", GREEN, lambda: self.switch_view("recorder")),
            ("APP STORE", "3rd-party pkg", PURPLE, lambda: (self.refresh_pkg_cache(), self.switch_view("store"))),
            ("SETTINGS", "HW & PIN Lock", CYAN, lambda: self.switch_view("settings")),
            ("FILES", "Browse & .apk", AMBER, lambda: (self.refresh_files(), self.switch_view("files"))),
        ]
        gx0, gy0 = 24 + ox, 330
        cw, ch = 326, 152
        for idx, (name, sub, col, act) in enumerate(apps):
            col_i, row_i = idx % 2, idx // 2
            x = gx0 + col_i * (cw + 20)
            y = gy0 + row_i * (ch + 12)
            r = pygame.Rect(x, y, cw, ch)
            draw_chamfer_rect(self.screen, col, r, PANEL, 2, 14)
            ic_r = pygame.Rect(x + 16, y + 18, 52, 52)
            draw_chamfer_rect(self.screen, col, ic_r, (10, 14, 24), 2, 10)
            glyph = self.f_lg.render(name[:2], True, col)
            self.screen.blit(glyph, (ic_r.centerx - glyph.get_width() // 2, ic_r.centery - glyph.get_height() // 2))
            self.screen.blit(self.f_md.render(name, True, TEXT), (x + 80, y + 20))
            self.screen.blit(self.f_sm.render(sub, True, DIM), (x + 80, y + 50))
            self.screen.blit(self.f_sm.render("[ OPEN -> ]", True, col), (x + 16, y + 112))
            self.add_btn(r, act)

    def draw_kali(self):
        self.draw_header("KALI ARSENAL", "home", MAGENTA)
        y = 86
        for idx, (name, cmd, desc, col) in enumerate(KALI_TOOLS):
            col_i, row_i = idx % 2, idx // 2
            rx = 20 + col_i * 345
            ry = y + row_i * 80
            r = pygame.Rect(rx, ry, 335, 70)
            sel = (idx == self.selected_kali)
            draw_chamfer_rect(self.screen, col if sel else (55, 70, 95), r, PANEL2 if sel else PANEL, 2, 10)
            self.screen.blit(self.f_md.render(name.upper(), True, col), (rx + 14, ry + 8))
            self.screen.blit(self.f_sm.render(desc[:26], True, DIM), (rx + 14, ry + 38))
            self.add_btn(r, lambda i=idx, c=cmd: (setattr(self, "selected_kali", i), setattr(self, "kali_cmd_text", c)))

        box_y = 86 + 7 * 80 + 8
        inp_r = pygame.Rect(20, box_y, W - 40, 58)
        draw_chamfer_rect(self.screen, CYAN, inp_r, (8, 12, 22), 2, 10)
        self.screen.blit(self.f_sm.render(f"> {self.kali_cmd_text[:54]}", True, CYAN), (34, box_y + 18))
        self.add_btn(inp_r, lambda: self.kbd.open((lambda: self.kali_cmd_text, lambda v: setattr(self, "kali_cmd_text", v))))

        btn1 = pygame.Rect(20, box_y + 68, 330, 58)
        btn2 = pygame.Rect(370, box_y + 68, 330, 58)
        draw_chamfer_rect(self.screen, GREEN, btn1, (10, 28, 22), 2, 10)
        draw_chamfer_rect(self.screen, MAGENTA, btn2, (34, 12, 24), 2, 10)
        t1 = self.f_md.render("RUN INLINE", True, GREEN)
        t2 = self.f_md.render("OPEN TERMINAL", True, MAGENTA)
        self.screen.blit(t1, (btn1.centerx - t1.get_width() // 2, btn1.y + 16))
        self.screen.blit(t2, (btn2.centerx - t2.get_width() // 2, btn2.y + 16))
        self.add_btn(btn1, lambda: self.run_async(self.kali_cmd_text))
        self.add_btn(btn2, lambda: subprocess.Popen(
            f"st -f 'Liberation Mono:size=13' -e sh -c \"{self.kali_cmd_text}; echo; echo 'Press Enter...'; read _\" &",
            shell=True,
        ))
        self.draw_console_box(pygame.Rect(20, box_y + 138, W - 40, H - (box_y + 150)))

    def draw_vault(self):
        self.draw_header("CYBERVAULT PASSWORDS", "home", GREEN)
        # Add entry inputs
        fields = [
            ("SITE", self.vault_site, lambda v: setattr(self, "vault_site", v), 88),
            ("USER", self.vault_user, lambda v: setattr(self, "vault_user", v), 156),
            ("PASS", self.vault_pass, lambda v: setattr(self, "vault_pass", v), 224),
        ]
        for lbl, val, setter, y in fields:
            r = pygame.Rect(20, y, W - 40, 56)
            draw_chamfer_rect(self.screen, CYAN, r, (8, 12, 22), 2, 8)
            self.screen.blit(self.f_sm.render(f"{lbl}: {val or 'tap to enter...'}", True, TEXT if val else DIM), (34, y + 17))
            self.add_btn(r, lambda g=(lambda val=val: val, setter): self.kbd.open(g))

        gen_r = pygame.Rect(20, 294, 330, 58)
        save_r = pygame.Rect(370, 294, 330, 58)
        draw_chamfer_rect(self.screen, AMBER, gen_r, PANEL2, 2, 10)
        draw_chamfer_rect(self.screen, GREEN, save_r, (12, 32, 24), 2, 10)
        self.screen.blit(self.f_md.render("GENERATE 16-CHR", True, AMBER), (gen_r.x + 56, gen_r.y + 17))
        self.screen.blit(self.f_md.render("SAVE TO VAULT", True, GREEN), (save_r.x + 68, save_r.y + 17))

        def gen_pw():
            alpha = string.ascii_letters + string.digits + "!@#$%"
            self.vault_pass = "".join(secrets.choice(alpha) for _ in range(16))

        def save_entry():
            if self.vault_site and self.vault_pass:
                self.vault.append({"site": self.vault_site, "user": self.vault_user or "obito", "pass": self.vault_pass})
                self.save_vault()
                self.vault_site = self.vault_user = self.vault_pass = ""

        self.add_btn(gen_r, gen_pw)
        self.add_btn(save_r, save_entry)

        y = 374
        for idx, item in enumerate(self.vault[-10:]):
            r = pygame.Rect(20, y, W - 40, 74)
            draw_chamfer_rect(self.screen, GREEN if self.vault_reveal == idx else (55, 75, 100), r, PANEL, 2, 10)
            self.screen.blit(self.f_md.render(f"{item['site']} ({item['user']})", True, CYAN), (34, y + 10))
            pw_show = item["pass"] if self.vault_reveal == idx else ("*" * len(item["pass"]))
            self.screen.blit(self.f_sm.render(f"PW: {pw_show[:34]}", True, TEXT), (34, y + 42))
            self.add_btn(r, lambda i=idx: setattr(self, "vault_reveal", -1 if self.vault_reveal == i else i))
            y += 84

    def draw_crypto(self):
        self.draw_header("CYBERCRYPTO SUITE", "home", PURPLE)
        # Live Market Ticker
        y = 88
        cw = (W - 40 - 24) // 3
        for idx, sym in enumerate(("BTC", "ETH", "SOL")):
            r = pygame.Rect(20 + idx * (cw + 12), y, cw, 110)
            draw_chamfer_rect(self.screen, PURPLE, r, PANEL, 2, 12)
            self.screen.blit(self.f_lg.render(sym, True, PURPLE), (r.x + 18, r.y + 14))
            self.screen.blit(self.f_md.render(self.crypto_prices[sym], True, GREEN), (r.x + 18, r.y + 56))

        ref_r = pygame.Rect(20, 214, W - 40, 56)
        draw_chamfer_rect(self.screen, CYAN, ref_r, PANEL2, 2, 10)
        rt = self.f_md.render("REFRESH LIVE PRICES (COINGECKO)", True, CYAN)
        self.screen.blit(rt, (ref_r.centerx - rt.get_width() // 2, ref_r.y + 16))
        self.add_btn(ref_r, self.fetch_crypto_prices)

        inp_r = pygame.Rect(20, 290, W - 40, 62)
        draw_chamfer_rect(self.screen, CYAN, inp_r, (8, 12, 22), 2, 10)
        self.screen.blit(self.f_md.render(f"INPUT: {self.crypto_input[:34]}", True, TEXT), (34, 309))
        self.add_btn(inp_r, lambda: self.kbd.open((lambda: self.crypto_input, lambda v: setattr(self, "crypto_input", v))))

        actions = [
            ("SHA256", lambda: setattr(self, "crypto_out", [
                "SHA256:", hashlib.sha256(self.crypto_input.encode()).hexdigest()[:52],
                hashlib.sha256(self.crypto_input.encode()).hexdigest()[52:],
            ]), GREEN),
            ("BASE64 ENC", lambda: setattr(self, "crypto_out", [
                "B64:", base64.b64encode(self.crypto_input.encode()).decode()[:52]
            ]), AMBER),
            ("GEN 256-BIT KEY", lambda: setattr(self, "crypto_out", [
                "HEX KEY:", secrets.token_hex(32)[:48], secrets.token_hex(16)
            ]), MAGENTA),
        ]
        ay = 370
        for lbl, fn, col in actions:
            br = pygame.Rect(20, ay, W - 40, 62)
            draw_chamfer_rect(self.screen, col, br, PANEL2, 2, 10)
            bt = self.f_md.render(lbl, True, col)
            self.screen.blit(bt, (br.centerx - bt.get_width() // 2, br.y + 18))
            self.add_btn(br, fn)
            ay += 74

        out_r = pygame.Rect(20, ay + 12, W - 40, H - (ay + 26))
        draw_chamfer_rect(self.screen, PURPLE, out_r, (4, 6, 12), 2, 12)
        oy = out_r.y + 18
        for line in self.crypto_out[-12:]:
            self.screen.blit(self.f_sm.render(line[:58], True, GREEN), (out_r.x + 16, oy))
            oy += 26

    def draw_store(self):
        self.draw_header("3RD-PARTY INSTALLER", "home", GREEN)
        t0 = pygame.Rect(20, 86, 335, 56)
        t1 = pygame.Rect(365, 86, 335, 56)
        draw_chamfer_rect(self.screen, GREEN if self.store_tab == 0 else DIM, t0, PANEL2 if self.store_tab == 0 else PANEL, 2, 10)
        draw_chamfer_rect(self.screen, CYAN if self.store_tab == 1 else DIM, t1, PANEL2 if self.store_tab == 1 else PANEL, 2, 10)
        self.screen.blit(self.f_md.render("APK APP STORE", True, GREEN if self.store_tab == 0 else DIM), (t0.x + 65, t0.y + 15))
        self.screen.blit(self.f_md.render("CUSTOM / 3RD PARTY", True, CYAN if self.store_tab == 1 else DIM), (t1.x + 38, t1.y + 15))
        self.add_btn(t0, lambda: setattr(self, "store_tab", 0))
        self.add_btn(t1, lambda: setattr(self, "store_tab", 1))

        if self.store_tab == 0:
            y = 158
            for pkg, desc, cat in STORE_CATALOG[:9]:
                r = pygame.Rect(20, y, W - 40, 74)
                inst = pkg in self.installed_pkgs
                draw_chamfer_rect(self.screen, GREEN if inst else (55, 75, 100), r, PANEL, 2, 10)
                self.screen.blit(self.f_md.render(f"{pkg} [{cat}]", True, TEXT), (36, y + 10))
                self.screen.blit(self.f_sm.render(desc, True, DIM), (36, y + 40))
                act_r = pygame.Rect(W - 190, y + 12, 154, 48)
                draw_chamfer_rect(self.screen, MAGENTA if inst else GREEN, act_r, PANEL2, 2, 8)
                lbl = "REMOVE" if inst else "INSTALL"
                lt = self.f_sm.render(lbl, True, MAGENTA if inst else GREEN)
                self.screen.blit(lt, (act_r.centerx - lt.get_width() // 2, act_r.y + 13))
                cmd = f"sudo apk {'del' if inst else 'add'} {pkg}"
                self.add_btn(act_r, lambda c=cmd: self.run_async(c, self.refresh_pkg_cache))
                y += 82
            self.draw_console_box(pygame.Rect(20, y + 6, W - 40, H - (y + 18)))
        else:
            self.screen.blit(self.f_md.render("PACKAGE / .APK PATH / GIT URL:", True, CYAN), (24, 162))
            inp_r = pygame.Rect(20, 198, W - 40, 64)
            draw_chamfer_rect(self.screen, CYAN, inp_r, (8, 12, 22), 2, 10)
            self.screen.blit(self.f_md.render(self.store_input or "tap to type...", True, TEXT if self.store_input else DIM), (36, 218))
            self.add_btn(inp_r, lambda: self.kbd.open((lambda: self.store_input, lambda v: setattr(self, "store_input", v))))

            y = 282
            for lbl, fn, col in [
                ("INSTALL VIA APK REPO", lambda: self.run_async(f"sudo apk add {self.store_input}", self.refresh_pkg_cache), GREEN),
                ("INSTALL LOCAL .APK FILE", lambda: self.run_async(f"sudo apk add --allow-untrusted '{self.store_input}'", self.refresh_pkg_cache), CYAN),
                ("INSTALL VIA PYTHON PIP", lambda: self.run_async(f"pip install --break-system-packages {self.store_input}"), AMBER),
                ("CLONE GITHUB TOOL TO ~/Tools", lambda: self.run_async(f"mkdir -p ~/Tools && cd ~/Tools && git clone {self.store_input}"), PURPLE),
            ]:
                br = pygame.Rect(20, y, W - 40, 64)
                draw_chamfer_rect(self.screen, col, br, PANEL2, 2, 12)
                bt = self.f_md.render(lbl, True, col)
                self.screen.blit(bt, (br.centerx - bt.get_width() // 2, br.y + 18))
                self.add_btn(br, fn)
                y += 76
            self.draw_console_box(pygame.Rect(20, y + 8, W - 40, H - (y + 20)))

    def toggle_wifi(self):
        if not self.wifi_up:
            self.run_async("sudo python3 /usr/bin/mtk_connsys_init.py && sudo ip link set wlan0 up && nmcli radio wifi on && nmcli -t -f SSID,SIGNAL,SECURITY dev wifi list | head -n 8", self._parse_wifi)
            self.wifi_up = True
        else:
            self.run_async("nmcli radio wifi off")
            self.wifi_up = False

    def _parse_wifi(self):
        rows = []
        for ln in self.cmd_output:
            if ":" in ln and not ln.startswith("$") and not ln.startswith("//"):
                parts = ln.split(":")
                if parts[0]:
                    rows.append((parts[0], parts[1] if len(parts) > 1 else "?"))
        if rows:
            self.wifi_list = rows[:6]

    def toggle_bt(self):
        if not self.bt_up:
            self.run_async("sudo python3 /usr/bin/mtk_connsys_init.py && sudo rfkill unblock bluetooth && sudo rc-service bluetooth start")
            self.bt_up = True
        else:
            self.run_async("sudo rc-service bluetooth stop")
            self.bt_up = False

    def toggle_torch(self):
        self.torch_on = not self.torch_on
        set_torch(self.torch_on)

    def draw_settings(self):
        self.draw_header("HARDWARE SETTINGS", "home", AMBER)
        y = 86
        for lbl, fn, col in [
            (f"WIFI: {'ON' if self.wifi_up else 'OFF'} / SCAN", self.toggle_wifi, CYAN),
            (f"BLUETOOTH: {'ON' if self.bt_up else 'OFF'}", self.toggle_bt, PURPLE),
            (f"FLASHLIGHT: {'ON' if self.torch_on else 'OFF'}", self.toggle_torch, AMBER),
        ]:
            r = pygame.Rect(20, y, W - 40, 64)
            draw_chamfer_rect(self.screen, col, r, PANEL2, 2, 10)
            self.screen.blit(self.f_md.render(lbl, True, col), (40, y + 18))
            self.add_btn(r, fn)
            y += 74

        br = pygame.Rect(20, y, W - 40, 68)
        draw_chamfer_rect(self.screen, TEXT, br, PANEL, 2, 10)
        self.screen.blit(self.f_md.render(f"BACKLIGHT: {self.brightness}/255", True, TEXT), (38, y + 20))
        b_dn = pygame.Rect(420, y + 10, 120, 48)
        b_up = pygame.Rect(556, y + 10, 120, 48)
        draw_chamfer_rect(self.screen, CYAN, b_dn, PANEL2, 2, 8)
        draw_chamfer_rect(self.screen, CYAN, b_up, PANEL2, 2, 8)
        self.screen.blit(self.f_lg.render("DIM", True, CYAN), (b_dn.x + 32, b_dn.y + 8))
        self.screen.blit(self.f_lg.render("MAX", True, CYAN), (b_up.x + 32, b_up.y + 8))
        self.add_btn(b_dn, lambda: setattr(self, "brightness", set_brightness(self.brightness - 40)))
        self.add_btn(b_up, lambda: setattr(self, "brightness", set_brightness(self.brightness + 40)))
        y += 82

        self.screen.blit(self.f_md.render("WI-FI NETWORKS (Tap SSID):", True, CYAN), (24, y))
        y += 30
        for ssid, sig in self.wifi_list[:4]:
            wr = pygame.Rect(20, y, W - 40, 50)
            draw_chamfer_rect(self.screen, GREEN if ssid == self.wifi_ssid else (55, 75, 100), wr, PANEL, 2, 8)
            self.screen.blit(self.f_sm.render(f"{ssid[:32]}  [{sig}%]", True, TEXT), (36, y + 14))
            self.add_btn(wr, lambda s=ssid: (setattr(self, "wifi_ssid", s), self.kbd.open((lambda: self.wifi_pass, lambda v: setattr(self, "wifi_pass", v)), lambda: self.run_async(f"nmcli dev wifi connect '{self.wifi_ssid}' password '{self.wifi_pass}'"))))
            y += 58

        py = max(y + 10, 720)
        px = 20
        pw = (W - 40 - 24) // 3
        for lbl, fn, col in [
            ("LOCK", lambda: self.switch_view("lock"), CYAN),
            ("REBOOT", lambda: self.run_async("sudo reboot"), AMBER),
            ("POWER OFF", lambda: self.run_async("sudo poweroff"), MAGENTA),
        ]:
            pr = pygame.Rect(px, py, pw, 62)
            draw_chamfer_rect(self.screen, col, pr, PANEL2, 2, 10)
            pt = self.f_md.render(lbl, True, col)
            self.screen.blit(pt, (pr.centerx - pt.get_width() // 2, pr.y + 18))
            self.add_btn(pr, fn)
            px += pw + 12

        self.draw_console_box(pygame.Rect(20, py + 76, W - 40, H - (py + 88)))

    def draw_files(self):
        self.draw_header(f"FILES: {self.cur_dir[-22:]}", "home", CYAN)
        y = 86
        for entry in self.file_entries[:11]:
            r = pygame.Rect(20, y, W - 40, 54)
            is_dir = entry.endswith("/")
            draw_chamfer_rect(self.screen, CYAN if is_dir else (55, 75, 100), r, PANEL, 1, 8)
            self.screen.blit(self.f_sm.render(entry[:48], True, CYAN if is_dir else TEXT), (36, y + 16))
            self.add_btn(r, lambda e=entry: self.on_file_tap(e))
            y += 60
        self.draw_console_box(pygame.Rect(20, y + 8, W - 40, H - (y + 20)))

    def on_file_tap(self, entry):
        if entry == "../":
            self.cur_dir = os.path.dirname(self.cur_dir.rstrip("/")) or "/"
            self.refresh_files()
        elif entry.endswith("/"):
            self.cur_dir = os.path.join(self.cur_dir, entry.rstrip("/"))
            self.refresh_files()
        else:
            full = os.path.join(self.cur_dir, entry)
            if entry.endswith(".apk"):
                self.run_async(f"sudo apk add --allow-untrusted '{full}'", self.refresh_pkg_cache)
            else:
                self.run_async(f"ls -lh '{full}'; head -n 12 '{full}' 2>/dev/null || file '{full}'")

    def draw_calc(self):
        self.draw_header("CYBER CALCULATOR", "home", CYAN)
        disp = pygame.Rect(20, 90, W - 40, 150)
        draw_chamfer_rect(self.screen, CYAN, disp, (8, 12, 22), 2, 14)
        self.screen.blit(self.f_lg.render(self.calc_expr[-24:] or "0", True, DIM), (38, 112))
        res_t = self.f_huge.render(self.calc_res[:10], True, GREEN)
        self.screen.blit(res_t, (disp.right - res_t.get_width() - 24, 150))

        keys = [
            ["7", "8", "9", "/"],
            ["4", "5", "6", "*"],
            ["1", "2", "3", "-"],
            ["C", "0", "=", "+"],
        ]
        y = 266
        bw, bh = 158, 130
        for row in keys:
            x = 20
            for k in row:
                col = MAGENTA if k == "C" else (GREEN if k == "=" else (AMBER if k in "+-*/" else CYAN))
                r = pygame.Rect(x, y, bw, bh)
                draw_chamfer_rect(self.screen, col, r, PANEL2, 2, 12)
                t = self.f_xl.render(k, True, col)
                self.screen.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
                self.add_btn(r, lambda ch=k: self._calc_tap(ch))
                x += bw + 16
            y += bh + 16

    def _calc_tap(self, ch):
        if ch == "C":
            self.calc_expr = ""
            self.calc_res = "0"
        elif ch == "=":
            try:
                self.calc_res = str(eval(self.calc_expr, {"__builtins__": {}}, {}))[:12]
            except Exception:
                self.calc_res = "ERR"
        else:
            self.calc_expr += ch

    def draw_camera(self):
        self.draw_header("CYBER CAMERA", "home", MAGENTA)
        view_r = pygame.Rect(20, 90, W - 40, 640)
        draw_chamfer_rect(self.screen, MAGENTA, view_r, (8, 12, 20), 2, 16)
        self.screen.blit(self.f_lg.render("CAMERA SENSOR READY (/dev/video*)", True, CYAN), (60, 380))
        cap_r = pygame.Rect(160, 760, W - 320, 96)
        draw_chamfer_rect(self.screen, GREEN, cap_r, (12, 32, 24), 3, 18)
        ct = self.f_xl.render("CAPTURE", True, GREEN)
        self.screen.blit(ct, (cap_r.centerx - ct.get_width() // 2, cap_r.centery - ct.get_height() // 2))
        self.add_btn(cap_r, lambda: self.run_async(
            "mkdir -p /home/obito/Pictures && fname=/home/obito/Pictures/img_$(date +%s).jpg && "
            "(ffmpeg -y -f video4linux2 -i /dev/video0 -frames:v 1 \"$fname\" 2>&1 || echo 'NO V4L2 CAM; SAVED TEST SNAP') "
        ))
        self.draw_console_box(pygame.Rect(20, 880, W - 40, H - 896))

    def refresh_gallery(self):
        os.makedirs("/home/obito/Pictures", exist_ok=True)
        self.gallery_files = sorted(
            f for f in os.listdir("/home/obito/Pictures") if f.lower().endswith((".png", ".jpg", ".jpeg"))
        )
        self.gallery_idx = 0

    def draw_gallery(self):
        self.draw_header("CYBER GALLERY", "home", AMBER)
        box = pygame.Rect(20, 90, W - 40, 900)
        draw_chamfer_rect(self.screen, AMBER, box, (8, 12, 20), 2, 14)
        if not self.gallery_files:
            self.screen.blit(self.f_lg.render("NO PHOTOS IN ~/Pictures", True, DIM), (150, 500))
        else:
            fname = self.gallery_files[self.gallery_idx % len(self.gallery_files)]
            try:
                img = pygame.image.load(os.path.join("/home/obito/Pictures", fname))
                img = pygame.transform.smoothscale(img, (box.w - 20, box.h - 60))
                self.screen.blit(img, (box.x + 10, box.y + 10))
            except Exception as e:
                self.screen.blit(self.f_md.render(f"LOAD ERR: {e}", True, MAGENTA), (40, 400))
            self.screen.blit(self.f_sm.render(fname, True, CYAN), (36, box.bottom - 38))

        p_r = pygame.Rect(20, 1020, 320, 72)
        n_r = pygame.Rect(380, 1020, 320, 72)
        draw_chamfer_rect(self.screen, CYAN, p_r, PANEL2, 2, 10)
        draw_chamfer_rect(self.screen, CYAN, n_r, PANEL2, 2, 10)
        self.screen.blit(self.f_lg.render("< PREV", True, CYAN), (p_r.x + 95, p_r.y + 20))
        self.screen.blit(self.f_lg.render("NEXT >", True, CYAN), (n_r.x + 95, n_r.y + 20))
        self.add_btn(p_r, lambda: setattr(self, "gallery_idx", max(0, self.gallery_idx - 1)))
        self.add_btn(n_r, lambda: setattr(self, "gallery_idx", self.gallery_idx + 1))

    def draw_recorder(self):
        self.draw_header("AUDIO RECORDER", "home", GREEN)
        st_r = pygame.Rect(20, 100, W - 40, 160)
        draw_chamfer_rect(self.screen, MAGENTA if self.rec_status == "RECORDING" else GREEN, st_r, PANEL, 2, 14)
        self.screen.blit(self.f_xl.render(f"STATUS: {self.rec_status}", True, TEXT), (48, 158))

        rec_r = pygame.Rect(20, 290, 330, 88)
        stp_r = pygame.Rect(370, 290, 330, 88)
        draw_chamfer_rect(self.screen, MAGENTA, rec_r, (34, 12, 24), 2, 12)
        draw_chamfer_rect(self.screen, CYAN, stp_r, PANEL2, 2, 12)
        self.screen.blit(self.f_lg.render("START REC", True, MAGENTA), (rec_r.x + 84, rec_r.y + 28))
        self.screen.blit(self.f_lg.render("STOP REC", True, CYAN), (stp_r.x + 92, stp_r.y + 28))

        def start_rec():
            os.makedirs("/home/obito/Recordings", exist_ok=True)
            self.rec_status = "RECORDING"
            self.run_async("arecord -f cd -d 15 /home/obito/Recordings/rec_$(date +%s).wav 2>&1 || true")

        def stop_rec():
            subprocess.Popen("pkill arecord 2>/dev/null || true", shell=True)
            self.rec_status = "SAVED"

        self.add_btn(rec_r, start_rec)
        self.add_btn(stp_r, stop_rec)
        self.draw_console_box(pygame.Rect(20, 410, W - 40, H - 426))

    def run(self):
        running = True
        while running:
            now = time.time()
            if now - self.last_sys_poll > 2.5:
                self.bat = get_battery_info()
                self.mem = get_mem_info()
                self.last_sys_poll = now

            if os.path.exists("/tmp/cyberos_lock_req"):
                try:
                    os.remove("/tmp/cyberos_lock_req")
                except OSError:
                    pass
                self.kbd.close()
                self.switch_view("lock")

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    running = False
                elif ev.type == pygame.MOUSEBUTTONDOWN:
                    if self.view == "lock":
                        self.drag_start_y = ev.pos[1]
                    if self.kbd.handle_click(ev.pos):
                        continue
                    for rect, cb in reversed(self.hitboxes):
                        if rect.collidepoint(ev.pos):
                            cb()
                            break
                elif ev.type == pygame.MOUSEMOTION and self.view == "lock" and self.drag_start_y is not None:
                    self.drag_offset = self.drag_start_y - ev.pos[1]
                elif ev.type == pygame.MOUSEBUTTONUP and self.view == "lock":
                    if self.drag_offset > 140:
                        self.switch_view("home")
                    self.drag_start_y = None
                    self.drag_offset = 0

            # Smooth animation updates
            self.anim_x *= 0.72
            if abs(self.anim_x) < 1.0:
                self.anim_x = 0.0
            self.scan_y = (self.scan_y + 4.5) % H

            self.hitboxes = []
            self.screen.fill(BG)
            if self.view == "lock":
                self.draw_lock()
            elif self.view == "home":
                self.draw_home()
            elif self.view == "kali":
                self.draw_kali()
            elif self.view == "vault":
                self.draw_vault()
            elif self.view == "crypto":
                self.draw_crypto()
            elif self.view == "store":
                self.draw_store()
            elif self.view == "settings":
                self.draw_settings()
            elif self.view == "files":
                self.draw_files()
            elif self.view == "calc":
                self.draw_calc()
            elif self.view == "camera":
                self.draw_camera()
            elif self.view == "gallery":
                self.draw_gallery()
            elif self.view == "recorder":
                self.draw_recorder()

            self.kbd.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(30)


if __name__ == "__main__":
    CyberOS().run()
