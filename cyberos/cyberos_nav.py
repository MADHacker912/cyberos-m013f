#!/usr/bin/env python3
"""Persistent 72px Android-style Bottom Navigation Bar for CyberOS."""
import os
import subprocess
import pygame

W, H = 720, 72
BG = (7, 10, 18)
CYAN = (0, 240, 255)
MAGENTA = (255, 0, 85)
GREEN = (57, 255, 20)
AMBER = (255, 184, 0)


def main():
    os.environ["SDL_VIDEO_WINDOW_POS"] = "0,1408"
    pygame.init()
    pygame.mouse.set_visible(False)
    screen = pygame.display.set_mode((W, H), pygame.NOFRAME)
    pygame.display.set_caption("cyberos-navbar")
    font = pygame.font.SysFont("dejavusansmono", 20, bold=True)
    clock = pygame.time.Clock()

    buttons = [
        ("< BACK", pygame.Rect(16, 10, 158, 52), AMBER, "back"),
        ("O HOME", pygame.Rect(190, 10, 160, 52), CYAN, "home"),
        ("KBD", pygame.Rect(366, 10, 158, 52), GREEN, "kbd"),
        ("X CLOSE", pygame.Rect(540, 10, 164, 52), MAGENTA, "close"),
    ]

    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                for _, r, _, act in buttons:
                    if r.collidepoint(ev.pos):
                        if act == "home":
                            subprocess.Popen(
                                "xdotool search --name cyberos-shell windowactivate windowraise",
                                shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            )
                        elif act == "back":
                            subprocess.Popen(
                                "xdotool key Escape",
                                shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            )
                        elif act == "kbd":
                            subprocess.Popen(
                                "pkill onboard || onboard &",
                                shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            )
                        elif act == "close":
                            subprocess.Popen(
                                "WID=$(xdotool getactivewindow); NAME=$(xdotool getwindowname $WID 2>/dev/null); case $NAME in cyberos-*) ;; *) xdotool windowclose $WID ;; esac",
                                shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            )

        screen.fill(BG)
        pygame.draw.line(screen, CYAN, (0, 0), (W, 0), 2)
        for lbl, r, col, _ in buttons:
            pygame.draw.rect(screen, (14, 20, 36), r, border_radius=8)
            pygame.draw.rect(screen, col, r, 2, border_radius=8)
            t = font.render(lbl, True, col)
            screen.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
        pygame.display.flip()
        clock.tick(15)


if __name__ == "__main__":
    main()
