"""Screen 8: How to Play with controls, rules, and visual BFS vs DFS diagrams."""

from typing import Optional
import pygame

from game.config import (
    BG_PRIMARY,
    BG_SECONDARY,
    BLOOD_RED,
    BORDER_DARK,
    CRYSTAL_CYAN,
    MUTED_GREY,
    NEON_GREEN,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SURVIVOR_YELLOW,
    TOXIC_PURPLE,
    WHITE,
)
from game.graphics.theme import NeonButton, draw_badge, draw_panel, draw_top_chrome
from game.screens.base import BaseScreen, ScreenContext


class HowToPlayScreen(BaseScreen):
    """Explains game controls, objectives, and visual BFS vs DFS behavior."""

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.btn_back = NeonButton(pygame.Rect(92, 796, 180, 48), "BACK TO MENU", accent=NEON_GREEN)
        self.btn_visualizer = NeonButton(
            pygame.Rect(292, 796, 260, 48),
            "TRY LIVE VISUALIZER",
            accent=TOXIC_PURPLE,
        )

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if self.btn_back.is_clicked(event):
            ctx.sound.play("ui_click")
            return "MAIN_MENU"
        if self.btn_visualizer.is_clicked(event):
            ctx.sound.play("ui_click")
            return "VISUALIZER"
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            ctx.sound.play("ui_click")
            return "MAIN_MENU"
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        if self.btn_back.update(mouse_pos) or self.btn_visualizer.update(mouse_pos):
            ctx.sound.play("ui_hover")
        return None

    def _draw_mini_bfs_diagram(self, surface: pygame.Surface, rect: pygame.Rect, fonts) -> None:
        """Draw layered concentric BFS wavefront illustration."""
        draw_panel(surface, rect, border_color=NEON_GREEN, bg_color=BG_SECONDARY)
        draw_badge(surface, (rect.x + 20, rect.y + 18), "BFS // LEVEL-BY-LEVEL WAVEFRONT", fonts.micro, NEON_GREEN)

        # Mini 5x4 diagram showing distance rings 0 -> 1 -> 2 -> 3
        cell = 38
        ox, oy = rect.x + 36, rect.y + 72
        dist_grid = [
            [2, 1, 2, 3, 4],
            [1, 0, 1, 2, 3],
            [2, 1, 2, 3, 4],
            [3, 2, 3, 4, 5],
        ]
        wave = int(self.anim_time * 2.2) % 6
        for r in range(4):
            for c in range(5):
                d = dist_grid[r][c]
                cr = pygame.Rect(ox + c * (cell + 4), oy + r * (cell + 4), cell, cell)
                if d == 0:
                    col = (56, 139, 253)
                elif (c, r) == (4, 3):
                    col = SURVIVOR_YELLOW
                elif d <= wave:
                    col = (24, 110, 42) if d < wave else NEON_GREEN
                else:
                    col = (18, 25, 33)
                pygame.draw.rect(surface, col, cr, border_radius=4)
                txt = fonts.micro.render("Z" if d == 0 else ("P" if (c, r) == (4, 3) else str(d)), True, WHITE if d <= wave else MUTED_GREY)
                surface.blit(txt, txt.get_rect(center=cr.center))

        lines = [
            "Uses a FIFO Queue (First-In, First-Out).",
            "Expands all neighbors at distance d before d+1.",
            "Always guarantees the SHORTEST path to you.",
        ]
        for idx, line in enumerate(lines):
            surface.blit(fonts.small.render(line, True, WHITE if idx == 2 else MUTED_GREY), (rect.x + 270, rect.y + 84 + idx * 28))

    def _draw_mini_dfs_diagram(self, surface: pygame.Surface, rect: pygame.Rect, fonts) -> None:
        """Draw deep-dive branching DFS stack illustration."""
        draw_panel(surface, rect, border_color=TOXIC_PURPLE, bg_color=BG_SECONDARY)
        draw_badge(surface, (rect.x + 20, rect.y + 18), "DFS // DEEP CORRIDOR STACK", fonts.micro, TOXIC_PURPLE)

        cell = 38
        ox, oy = rect.x + 36, rect.y + 72
        order_grid = [
            [1, 2, 3, 4, 5],
            [0, 9, 8, 7, 6],
            [10, 11, 12, 13, 14],
            [15, 16, 17, 18, 19],
        ]
        step = int(self.anim_time * 3.0) % 20
        for r in range(4):
            for c in range(5):
                idx = order_grid[r][c]
                cr = pygame.Rect(ox + c * (cell + 4), oy + r * (cell + 4), cell, cell)
                if idx == 0:
                    col = (56, 139, 253)
                elif (c, r) == (4, 3):
                    col = SURVIVOR_YELLOW
                elif idx <= step:
                    col = TOXIC_PURPLE if idx == step else (82, 42, 125)
                else:
                    col = (18, 25, 33)
                pygame.draw.rect(surface, col, cr, border_radius=4)
                lbl = "Z" if idx == 0 else ("P" if (c, r) == (4, 3) else str(idx))
                txt = fonts.micro.render(lbl, True, WHITE if idx <= step else MUTED_GREY)
                surface.blit(txt, txt.get_rect(center=cr.center))

        lines = [
            "Uses a LIFO Stack (Last-In, First-Out).",
            "Dives deep down a single corridor until blocked,",
            "then backtracks. Commits steps to avoid jittering.",
        ]
        for idx, line in enumerate(lines):
            surface.blit(fonts.small.render(line, True, WHITE if idx == 2 else MUTED_GREY), (rect.x + 270, rect.y + 84 + idx * 28))

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        surface.fill(BG_PRIMARY)
        draw_top_chrome(surface, fonts, "HOW TO PLAY", ctx.settings.sound_enabled)

        surface.blit(fonts.h1.render("SURVIVAL BRIEFING & CONTROLS", True, WHITE), (92, 72))
        surface.blit(
            fonts.body.render("Master movement, energy crystal collection, and zombie pathfinding behavior.", True, MUTED_GREY),
            (92, 124),
        )

        # Left column: Controls & Rules cards
        controls_panel = pygame.Rect(92, 172, 560, 290)
        draw_panel(surface, controls_panel, border_color=BORDER_DARK, bg_color=BG_SECONDARY)
        draw_badge(surface, (114, 192), "CONTROLS", fonts.micro, NEON_GREEN)

        control_rows = [
            ("WASD / ARROW KEYS", "Move survivor smoothly across maze corridors"),
            ("P / ESC", "Pause mission & open tactical overlay"),
            ("R", "Quick-restart current mission"),
            ("V", "Open live side-by-side BFS vs DFS Visualizer"),
        ]
        for i, (key_txt, desc_txt) in enumerate(control_rows):
            y = 246 + i * 50
            pill = pygame.Rect(114, y, 185, 34)
            pygame.draw.rect(surface, (16, 26, 32), pill, border_radius=4)
            pygame.draw.rect(surface, NEON_GREEN, pill, width=1, border_radius=4)
            kt = fonts.micro.render(key_txt, True, NEON_GREEN)
            surface.blit(kt, kt.get_rect(center=pill.center))
            surface.blit(fonts.body.render(desc_txt, True, WHITE), (316, y + 7))

        rules_panel = pygame.Rect(92, 482, 560, 292)
        draw_panel(surface, rules_panel, border_color=BORDER_DARK, bg_color=BG_SECONDARY)
        draw_badge(surface, (114, 502), "MISSION OBJECTIVES", fonts.micro, CRYSTAL_CYAN)

        rules = [
            (CRYSTAL_CYAN, "1. COLLECT ALL CRYSTALS", "Every energy crystal in the sector must be gathered."),
            (NEON_GREEN, "2. UNLOCK & REACH EXIT", "The exit door stays locked until 0 crystals remain."),
            (BLOOD_RED, "3. AVOID THE UNDEAD", "3 lives total. Levels 1->3 add zombies and speed."),
            (TOXIC_PURPLE, "4. STUDY BFS vs DFS", "Choose zombie AI in Algorithm Lab to compare routes."),
        ]
        for i, (col, head, body) in enumerate(rules):
            y = 550 + i * 54
            pygame.draw.circle(surface, col, (124, y + 10), 5)
            surface.blit(fonts.mono_bold.render(head, True, col), (140, y))
            surface.blit(fonts.small.render(body, True, MUTED_GREY), (140, y + 22))

        # Right column: Visual BFS & DFS explanations
        self._draw_mini_bfs_diagram(surface, pygame.Rect(686, 172, 662, 290), fonts)
        self._draw_mini_dfs_diagram(surface, pygame.Rect(686, 482, 662, 292), fonts)

        self.btn_back.draw(surface, fonts)
        self.btn_visualizer.draw(surface, fonts)
