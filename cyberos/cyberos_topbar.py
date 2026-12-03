#!/usr/bin/env python3
"""Persistent 68px Cyberpunk Top Phone Bar for CyberOS (SM-M013F)."""
import os
import subprocess
import time
import pygame

W, H = 720, 68
BG = (7, 10, 18)
BORDER = (0, 240, 255)
CYAN = (0, 240, 255)
MAGENTA = (255, 0, 85)
GREEN = (57, 255, 20)
AMBER = (255, 184, 0)
TEXT = (225, 240, 255)


def read_sys(path, default="?"):
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except Exception:
        return default


def get_battery():
    for name in ("battery", "sec-battery", "mt6357-battery"):
        p = f"/sys/class/power_supply/{name}/capacity"
        if os.path.exists(p):
            cap = read_sys(p, "?")
            st = read_sys(f"/sys/class/power_supply/{name}/status", "")
            chg = "+" if "Charging" in st else ""
            return f"{cap}%{chg}"
    return "--%"


def get_wifi_state():
    try:
        out = subprocess.check_output(["ip", "-br", "link", "show", "wlan0"], stderr=subprocess.DEVNULL, text=True)
        return "UP" in out
    except Exception:
        return False


def main():
    os.environ["SDL_VIDEO_WINDOW_POS"] = "0,0"
    pygame.init()
    pygame.mouse.set_visible(False)
    screen = pygame.display.set_mode((W, H), pygame.NOFRAME)
    pygame.display.set_caption("cyberos-topbar")
    font = pygame.font.SysFont("dejavusansmono", 22, bold=True)
    small = pygame.font.SysFont("dejavusansmono", 18, bold=True)
    clock = pygame.time.Clock()

    buttons = [
        ("HOME", pygame.Rect(300, 10, 96, 48), CYAN, "home"),
        ("CLOSE", pygame.Rect(404, 10, 102, 48), AMBER, "close"),
        ("KBD", pygame.Rect(514, 10, 86, 48), GREEN, "kbd"),
        ("LOCK", pygame.Rect(608, 10, 98, 48), MAGENTA, "lock"),
    ]

    last_poll = 0
    bat_str = "--%"
    wifi_up = False
    running = True

    while running:
        now = time.time()
        if now - last_poll > 2.5:
            bat_str = get_battery()
            wifi_up = get_wifi_state()
            last_poll = now

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                pos = ev.pos
                for _, rect, _, action in buttons:
                    if rect.collidepoint(pos):
                        if action == "home":
                            # Raise cyberos-shell above any open app
                            subprocess.Popen(
                                "xdotool search --name cyberos-shell windowactivate windowraise",
                                shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            )
                        elif action == "close":
                            subprocess.Popen(
                                "WID=$(xdotool getactivewindow 2>/dev/null); NAME=$(xdotool getwindowname $WID 2>/dev/null); if [ \"$NAME\" != \"cyberos-shell\" ] && [ \"$NAME\" != \"cyberos-topbar\" ]; then xdotool windowclose $WID 2>/dev/null || pkill -n st; fi",
                                shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            )
                        elif action == "kbd":
                            subprocess.Popen(
                                "pkill onboard || onboard &",
                                shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            )
                        elif action == "lock":
                            open("/tmp/cyberos_lock_req", "w").close()
                            subprocess.Popen(
                                "xdotool search --name cyberos-shell windowactivate windowraise",
                                shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            )

        screen.fill(BG)
        pygame.draw.line(screen, BORDER, (0, H - 2), (W, H - 2), 2)

        t_str = time.strftime("%H:%M")
        screen.blit(font.render(t_str, True, CYAN), (16, 20))

        wifi_col = GREEN if wifi_up else (110, 130, 150)
        screen.blit(small.render("WIFI" if wifi_up else "NO-WF", True, wifi_col), (112, 23))

        bat_col = GREEN if "+" in bat_str else (AMBER if bat_str.rstrip("%+").isdigit() and int(bat_str.rstrip("%+")) < 25 else TEXT)
        screen.blit(small.render(f"BAT {bat_str}", True, bat_col), (200, 23))

        for label, rect, col, _ in buttons:
            pygame.draw.rect(screen, (15, 22, 38), rect, border_radius=6)
            pygame.draw.rect(screen, col, rect, 2, border_radius=6)
            txt = small.render(label, True, col)
            screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

        pygame.display.flip()
        clock.tick(10)


if __name__ == "__main__":
    main()
