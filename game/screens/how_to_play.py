"""Screen 8: Atmospheric How to Play screen matching the dark corridor Main Menu."""

import math
import random
from typing import List, Optional, Tuple
import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH
from game.screens.base import BaseScreen, ScreenContext
from game.screens.menu_scene import (
    Fog,
    MENU_AMBER_CORE,
    MENU_AMBER_WARM,
    MENU_BG_BASE,
    MENU_BLOOD_RED,
    MENU_DIM_TEXT,
    MENU_OFF_WHITE,
    _clamp,
    _ease_out_cubic,
    _load_serif_font,
)

# Page-local palette: near-black blue, warm amber, blood red, off-white, cool blue (DFS diagram only)
_COOL_BLUE: Tuple[int, int, int] = (96, 165, 224)
_COOL_BLUE_DIM: Tuple[int, int, int] = (34, 68, 102)
_AMBER_DIM: Tuple[int, int, int] = (98, 64, 28)
_KEYCAP_BG: Tuple[int, int, int] = (14, 18, 26)
_KEYCAP_BORDER: Tuple[int, int, int] = (54, 62, 76)
_MUTED_COPY: Tuple[int, int, int] = (158, 162, 170)


def _load_clean_sans(size: int, bold: bool = False) -> pygame.font.Font:
    """Load a crisp readable sans-serif font for body instructions and captions."""
    for name in ("segoeui", "arial", "calibri", "georgia"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("arial", size, bold=bold)


class _DustMotes:
    """Subtle floating dust specks across the darkened corridor."""

    def __init__(self, count: int = 55, seed: int = 202) -> None:
        rng = random.Random(seed)
        self.motes: List[dict] = [
            {
                "x": rng.uniform(0.0, float(SCREEN_WIDTH)),
                "y": rng.uniform(0.0, float(SCREEN_HEIGHT)),
                "vx": rng.uniform(-6.0, 9.0),
                "vy": rng.uniform(-11.0, -3.0),
                "r": rng.choice((1, 1, 2)),
                "alpha": rng.randint(18, 52),
                "phase": rng.uniform(0.0, math.tau),
            }
            for _ in range(count)
        ]

    def update(self, dt: float) -> None:
        for m in self.motes:
            m["phase"] += dt * 1.3
            m["x"] = (m["x"] + (m["vx"] + math.sin(m["phase"]) * 4.0) * dt) % SCREEN_WIDTH
            m["y"] = (m["y"] + m["vy"] * dt) % SCREEN_HEIGHT

    def draw(self, surface: pygame.Surface, fade: float) -> None:
        if fade <= 0.02:
            return
        layer = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for m in self.motes:
            a = int(m["alpha"] * fade)
            if a > 3:
                pygame.draw.circle(layer, (*MENU_AMBER_CORE, a), (int(m["x"]), int(m["y"])), m["r"])
        surface.blit(layer, (0, 0))


class _BottomTextNav:
    """Plain borderless text action links at the bottom of the screen."""

    def __init__(self, items: List[Tuple[str, str, Tuple[int, int]]]) -> None:
        self.items = items  # (label, nav_token, (x, y))
        self.selected: int = 0
        self._font = _load_serif_font(25, bold=False)
        self._font_active = _load_serif_font(26, bold=True)
        self._weights: List[float] = [1.0 if i == 0 else 0.0 for i in range(len(items))]
        self._hit_rects: List[pygame.Rect] = []
        for label, _, (x, y) in items:
            w, h = self._font_active.size(label)
            self._hit_rects.append(pygame.Rect(x - 10, y - 6, w + 36, h + 16))

    def reset(self) -> None:
        self.selected = 0
        self._weights = [1.0 if i == 0 else 0.0 for i in range(len(self.items))]

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(self.items)
                ctx.sound.play("menu_move")
                return None
            if event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_DOWN, pygame.K_s, pygame.K_TAB):
                self.selected = (self.selected + 1) % len(self.items)
                ctx.sound.play("menu_move")
                return None
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                ctx.sound.play("flashlight_click")
                return self.items[self.selected][1]
            if event.key == pygame.K_ESCAPE:
                ctx.sound.play("menu_move")
                return "MAIN_MENU"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, rect in enumerate(self._hit_rects):
                if rect.collidepoint(event.pos):
                    self.selected = idx
                    ctx.sound.play("flashlight_click")
                    return self.items[idx][1]
        return None

    def update(self, dt: float, mouse_pos: Tuple[int, int], ctx: ScreenContext) -> None:
        for idx, rect in enumerate(self._hit_rects):
            if rect.collidepoint(mouse_pos) and idx != self.selected:
                self.selected = idx
                ctx.sound.play("menu_move")
                break

        rate = min(1.0, dt * 11.0)
        for i in range(len(self.items)):
            target = 1.0 if i == self.selected else 0.0
            self._weights[i] += (target - self._weights[i]) * rate

    def draw(self, surface: pygame.Surface, fade: float) -> None:
        if fade <= 0.02:
            return
        for i, (label, _, (x, y)) in enumerate(self.items):
            w = self._weights[i]
            shift_x = int(10.0 * _ease_out_cubic(w))
            r = int(MENU_DIM_TEXT[0] + (MENU_OFF_WHITE[0] - MENU_DIM_TEXT[0]) * w)
            g = int(MENU_DIM_TEXT[1] + (MENU_OFF_WHITE[1] - MENU_DIM_TEXT[1]) * w)
            b = int(MENU_DIM_TEXT[2] + (MENU_OFF_WHITE[2] - MENU_DIM_TEXT[2]) * w)

            font = self._font_active if w > 0.5 else self._font
            txt = font.render(label, True, (r, g, b))
            txt.set_alpha(int(255 * fade * (0.72 + 0.28 * w)))
            draw_x = x + shift_x
            surface.blit(txt, (draw_x, y))

            if w > 0.04:
                line_w = int(txt.get_width() * _ease_out_cubic(w))
                line_surf = pygame.Surface((max(2, line_w + 4), 4), pygame.SRCALPHA)
                pygame.draw.line(
                    line_surf,
                    (*MENU_BLOOD_RED, int(230 * w * fade)),
                    (0, 2),
                    (line_w, 2),
                    2,
                )
                surface.blit(line_surf, (draw_x, y + txt.get_height() + 4))


class HowToPlayScreen(BaseScreen):
    """Dark corridor How to Play screen with plain instructions and BFS vs DFS diagram."""

    MARGIN: int = 48

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.fade_time: float = 0.0
        self.fog = Fog(seed=29)
        self.dust = _DustMotes()

        self._font_sub = _load_clean_sans(18, bold=False)
        self._font_section = _load_serif_font(22, bold=True)
        self._font_body = _load_clean_sans(17, bold=False)
        self._font_key = _load_clean_sans(14, bold=True)
        self._font_num = _load_serif_font(20, bold=True)
        self._font_caption = _load_clean_sans(15, bold=False)
        self._font_micro = _load_clean_sans(13, bold=True)

        self._title_surface = self._build_title_surface()
        self._backdrop = self._build_darkened_corridor()
        self._vignette = self._build_vignette()

        self.nav = _BottomTextNav(
            [
                ("Back to Menu", "MAIN_MENU", (self.MARGIN, SCREEN_HEIGHT - 88)),
                ("Try Live Visualizer", "VISUALIZER", (310, SCREEN_HEIGHT - 88)),
            ]
        )

    def on_enter(self, ctx: ScreenContext) -> None:
        self.anim_time = 0.0
        self.fade_time = 0.0
        self.nav.reset()

    def _build_title_surface(self) -> pygame.Surface:
        font = _load_serif_font(54, bold=True)
        main = font.render("How to Play", True, MENU_OFF_WHITE)
        glow = font.render("How to Play", True, MENU_BLOOD_RED)
        surf = pygame.Surface((main.get_width() + 20, main.get_height() + 16), pygame.SRCALPHA)
        for dx, dy in ((-2, 0), (2, 0), (0, -1), (0, 2)):
            g = glow.copy()
            g.set_alpha(40)
            surf.blit(g, (8 + dx, 6 + dy))
        surf.blit(main, (8, 6))
        return surf

    def _build_darkened_corridor(self) -> pygame.Surface:
        """Build the perspective corridor darkened ~70% for effortless text legibility."""
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        surf.fill(MENU_BG_BASE)
        vx, vy = 935, 390

        # Subtle perspective corridor planes (darkened ~70% compared to lit scene)
        pygame.draw.polygon(surf, (4, 5, 9), [(0, 0), (SCREEN_WIDTH, 0), (vx + 60, vy - 55), (vx - 60, vy - 55)])
        pygame.draw.polygon(
            surf,
            (7, 10, 15),
            [(0, SCREEN_HEIGHT), (SCREEN_WIDTH, SCREEN_HEIGHT), (vx + 60, vy + 70), (vx - 60, vy + 70)],
        )
        pygame.draw.polygon(surf, (8, 11, 17), [(0, 0), (vx - 60, vy - 55), (vx - 60, vy + 70), (0, SCREEN_HEIGHT)])
        pygame.draw.polygon(
            surf,
            (8, 11, 17),
            [(SCREEN_WIDTH, 0), (vx + 60, vy - 55), (vx + 60, vy + 70), (SCREEN_WIDTH, SCREEN_HEIGHT)],
        )

        # Converging perspective ribs & side alcoves
        depths = [0.16, 0.34, 0.52, 0.68, 0.81, 0.91]
        for idx, t in enumerate(depths):
            lx = int((vx - 60) * t)
            rx = int(SCREEN_WIDTH + ((vx + 60) - SCREEN_WIDTH) * t)
            ty = int((vy - 55) * t)
            by = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t)
            pygame.draw.line(surf, (13, 17, 25), (lx, ty), (lx, by), 1)
            pygame.draw.line(surf, (13, 17, 25), (rx, ty), (rx, by), 1)
            pygame.draw.line(surf, (10, 14, 21), (lx, by), (rx, by), 1)

            if idx in (1, 3):
                t2 = depths[idx + 1]
                lx2 = int((vx - 60) * t2)
                ty2 = int((vy - 55) * t2)
                by2 = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t2)
                pygame.draw.polygon(surf, (4, 5, 8), [(lx, ty + 18), (lx2, ty2 + 12), (lx2, by2), (lx, by)])
            if idx in (2, 4) and idx + 1 < len(depths):
                t2 = depths[idx + 1]
                rx2 = int(SCREEN_WIDTH + ((vx + 60) - SCREEN_WIDTH) * t2)
                ty2 = int((vy - 55) * t2)
                by2 = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t2)
                pygame.draw.polygon(surf, (4, 5, 8), [(rx, ty + 18), (rx2, ty2 + 12), (rx2, by2), (rx, by)])

        # Very faint warm distant doorway at corridor end
        pygame.draw.rect(surf, (4, 5, 9), pygame.Rect(vx - 60, vy - 55, 120, 125))
        pygame.draw.rect(surf, (32, 28, 23), pygame.Rect(vx + 2, vy - 14, 7, 74))

        # Apply ~70% darkening veil so foreground text sits cleanly on near-black blue
        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((4, 6, 10, 175))
        surf.blit(veil, (0, 0))
        return surf

    def _build_vignette(self) -> pygame.Surface:
        vig = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for i in range(10):
            pad = i * 28
            alpha = int(170 * (1.0 - i / 10.0) ** 1.8)
            rect = pygame.Rect(pad, pad, SCREEN_WIDTH - pad * 2, SCREEN_HEIGHT - pad * 2)
            if rect.width > 40 and rect.height > 40:
                pygame.draw.rect(vig, (2, 3, 6, alpha), rect, width=32)
        return vig

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        return self.nav.handle_event(event, ctx)

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        self.fade_time += dt
        self.fog.update(dt)
        self.dust.update(dt)
        self.nav.update(dt, mouse_pos, ctx)
        return None

    def _draw_controls_and_objectives(self, surface: pygame.Surface, fade: float) -> None:
        x = self.MARGIN
        y = 186

        # Controls section (plain heading + key cap list, no glowing boxes)
        sec_ctrl = self._font_section.render("Controls", True, MENU_OFF_WHITE)
        sec_ctrl.set_alpha(int(240 * fade))
        surface.blit(sec_ctrl, (x, y))
        pygame.draw.line(surface, (*MENU_BLOOD_RED, int(170 * fade)), (x, y + 32), (x + 86, y + 32), 1)

        controls = [
            ("WASD / Arrows", "Move through the maze"),
            ("P / Esc", "Pause the game"),
            ("R", "Restart from the beginning"),
            ("V", "Open the BFS vs DFS visualizer"),
        ]
        cy = y + 52
        for key_label, action_text in controls:
            kw = max(84, self._font_key.size(key_label)[0] + 24)
            cap = pygame.Surface((kw, 32), pygame.SRCALPHA)
            pygame.draw.rect(cap, (*_KEYCAP_BG, int(225 * fade)), cap.get_rect(), border_radius=5)
            pygame.draw.rect(cap, (*_KEYCAP_BORDER, int(210 * fade)), cap.get_rect(), width=1, border_radius=5)
            kt = self._font_key.render(key_label, True, MENU_AMBER_WARM)
            kt.set_alpha(int(245 * fade))
            cap.blit(kt, kt.get_rect(center=(kw // 2, 16)))
            surface.blit(cap, (x, cy))

            act = self._font_body.render(action_text, True, MENU_OFF_WHITE)
            act.set_alpha(int(230 * fade))
            surface.blit(act, (x + kw + 18, cy + 5))
            cy += 46

        # Objectives section (4 plain numbered sentences, thin blood-red numbers)
        oy = cy + 30
        sec_obj = self._font_section.render("How to Survive", True, MENU_OFF_WHITE)
        sec_obj.set_alpha(int(240 * fade))
        surface.blit(sec_obj, (x, oy))
        pygame.draw.line(surface, (*MENU_BLOOD_RED, int(170 * fade)), (x, oy + 32), (x + 148, oy + 32), 1)

        objectives = [
            "Collect every crystal scattered across the maze.",
            "The exit stays locked until all crystals are gathered.",
            "Stay out of reach — each level adds a faster hunter.",
            "Pick Breadth-First or Depth-First search to shape their hunt.",
        ]
        line_y = oy + 54
        for idx, sentence in enumerate(objectives, start=1):
            num_surf = self._font_num.render(f"{idx}.", True, MENU_BLOOD_RED)
            num_surf.set_alpha(int(240 * fade))
            surface.blit(num_surf, (x, line_y - 1))

            txt_surf = self._font_body.render(sentence, True, MENU_OFF_WHITE)
            txt_surf.set_alpha(int(228 * fade))
            surface.blit(txt_surf, (x + 30, line_y + 1))
            line_y += 44

    def _draw_animated_diagram(self, surface: pygame.Surface, fade: float) -> None:
        """Draw ONE clean animated mini diagram: BFS (amber rings) next to DFS (cool blue line)."""
        area = pygame.Rect(684, 186, SCREEN_WIDTH - self.MARGIN - 684, 520)

        sec = self._font_section.render("How the Undead Hunt", True, MENU_OFF_WHITE)
        sec.set_alpha(int(240 * fade))
        surface.blit(sec, (area.x, area.y))
        pygame.draw.line(surface, (*MENU_BLOOD_RED, int(170 * fade)), (area.x, area.y + 32), (area.x + 210, area.y + 32), 1)

        # Subtle dark backdrop plate (no glowing neon borders)
        plate = pygame.Surface((area.width, area.height - 52), pygame.SRCALPHA)
        pygame.draw.rect(plate, (10, 14, 21, int(185 * fade)), plate.get_rect(), border_radius=8)
        pygame.draw.rect(plate, (34, 42, 56, int(180 * fade)), plate.get_rect(), width=1, border_radius=8)
        surface.blit(plate, (area.x, area.y + 52))

        # Shared 7x6 mini-maze layout (0 = open floor, 1 = wall)
        mini_grid = [
            [0, 0, 0, 1, 0, 0, 0],
            [0, 1, 0, 0, 0, 1, 0],
            [0, 1, 0, 1, 0, 0, 0],
            [0, 0, 0, 1, 0, 1, 0],
            [1, 0, 1, 0, 0, 0, 0],
            [0, 0, 0, 0, 1, 0, 0],
        ]
        start = (1, 1)  # Open cell? Let's place start at (0, 2) and target at (6, 4)
        start = (0, 3)
        target = (6, 4)

        # Precomputed BFS ring distance from start (0, 3)
        bfs_dist = {
            (0, 3): 0,
            (0, 2): 1, (1, 3): 1,
            (0, 1): 2, (2, 3): 2, (1, 4): 2,
            (0, 0): 3, (2, 2): 3, (1, 5): 3,
            (1, 0): 4, (2, 1): 4, (0, 5): 4, (2, 5): 4,
            (2, 0): 5, (3, 1): 5, (3, 5): 5, (3, 4): 5,
            (4, 1): 6, (4, 4): 6,
            (4, 0): 7, (4, 2): 7, (4, 3): 7, (5, 4): 7,
            (5, 0): 8, (5, 2): 8, (6, 4): 8,
        }
        bfs_wave = (self.anim_time * 2.1) % 10.5

        # Precomputed DFS single deep-dive order (explores top loop deeply before reaching target)
        dfs_order = [
            (0, 3), (0, 2), (0, 1), (0, 0), (1, 0), (2, 0), (2, 1), (3, 1),
            (4, 1), (4, 0), (5, 0), (6, 0), (6, 1), (6, 2), (5, 2), (4, 2),
            (4, 3), (4, 4), (5, 4), (6, 4),
        ]
        dfs_step = int((self.anim_time * 3.8) % (len(dfs_order) + 4))

        cell = 38
        gap = 4
        pane_w = area.width // 2

        # --- Left Half: BFS (spreading in warm amber rings) ---
        lx = area.x + (pane_w - (7 * cell + 6 * gap)) // 2
        ly = area.y + 116
        lbl_bfs = self._font_section.render("Breadth-First (BFS)", True, MENU_AMBER_WARM)
        lbl_bfs.set_alpha(int(240 * fade))
        surface.blit(lbl_bfs, (lx, area.y + 74))

        for r in range(6):
            for c in range(7):
                cr = pygame.Rect(lx + c * (cell + gap), ly + r * (cell + gap), cell, cell)
                pos = (c, r)
                if mini_grid[r][c] == 1:
                    col = (6, 8, 12)
                elif pos == start:
                    col = MENU_BLOOD_RED
                elif pos == target:
                    col = MENU_OFF_WHITE
                else:
                    d = bfs_dist.get(pos, 99)
                    if d <= int(bfs_wave):
                        is_front = d == int(bfs_wave)
                        col = MENU_AMBER_WARM if is_front else _AMBER_DIM
                    else:
                        col = (18, 24, 34)
                cell_surf = pygame.Surface((cell, cell), pygame.SRCALPHA)
                pygame.draw.rect(cell_surf, (*col, int(235 * fade)), cell_surf.get_rect(), border_radius=4)
                surface.blit(cell_surf, cr.topleft)

                if pos in (start, target):
                    tag = "Z" if pos == start else "P"
                    tcol = MENU_OFF_WHITE if pos == start else MENU_BG_BASE
                    ts = self._font_micro.render(tag, True, tcol)
                    ts.set_alpha(int(245 * fade))
                    surface.blit(ts, ts.get_rect(center=cr.center))

        cap_bfs = self._font_caption.render("Queue: shortest path", True, _MUTED_COPY)
        cap_bfs.set_alpha(int(235 * fade))
        surface.blit(cap_bfs, (lx, ly + 6 * (cell + gap) + 16))

        # --- Right Half: DFS (deep cool-blue winding path) ---
        rx = area.x + pane_w + (pane_w - (7 * cell + 6 * gap)) // 2
        ry = ly
        lbl_dfs = self._font_section.render("Depth-First (DFS)", True, _COOL_BLUE)
        lbl_dfs.set_alpha(int(240 * fade))
        surface.blit(lbl_dfs, (rx, area.y + 74))

        active_slice = dfs_order[: min(len(dfs_order), dfs_step + 1)]
        active_set = set(active_slice)
        head_cell = active_slice[-1] if active_slice else start

        for r in range(6):
            for c in range(7):
                cr = pygame.Rect(rx + c * (cell + gap), ry + r * (cell + gap), cell, cell)
                pos = (c, r)
                if mini_grid[r][c] == 1:
                    col = (6, 8, 12)
                elif pos == start:
                    col = MENU_BLOOD_RED
                elif pos == target:
                    col = MENU_OFF_WHITE
                elif pos == head_cell:
                    col = _COOL_BLUE
                elif pos in active_set:
                    col = _COOL_BLUE_DIM
                else:
                    col = (18, 24, 34)
                cell_surf = pygame.Surface((cell, cell), pygame.SRCALPHA)
                pygame.draw.rect(cell_surf, (*col, int(235 * fade)), cell_surf.get_rect(), border_radius=4)
                surface.blit(cell_surf, cr.topleft)

                if pos in (start, target):
                    tag = "Z" if pos == start else "P"
                    tcol = MENU_OFF_WHITE if pos == start else MENU_BG_BASE
                    ts = self._font_micro.render(tag, True, tcol)
                    ts.set_alpha(int(245 * fade))
                    surface.blit(ts, ts.get_rect(center=cr.center))

        # Draw cool-blue connecting thread first, then Z/P markers on top so letters stay crisp
        if len(active_slice) >= 2:
            pts = [
                (rx + c * (cell + gap) + cell // 2, ry + r * (cell + gap) + cell // 2)
                for c, r in active_slice
            ]
            line_layer = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.lines(line_layer, (*_COOL_BLUE, int(210 * fade)), False, pts, 3)
            surface.blit(line_layer, (0, 0))

        for pos, tag, tcol in ((start, "Z", MENU_OFF_WHITE), (target, "P", MENU_BG_BASE)):
            c, r = pos
            cr = pygame.Rect(rx + c * (cell + gap), ry + r * (cell + gap), cell, cell)
            bg_m = MENU_BLOOD_RED if pos == start else MENU_OFF_WHITE
            m_surf = pygame.Surface((cell, cell), pygame.SRCALPHA)
            pygame.draw.rect(m_surf, (*bg_m, int(245 * fade)), m_surf.get_rect(), border_radius=4)
            surface.blit(m_surf, cr.topleft)
            ts = self._font_micro.render(tag, True, tcol)
            ts.set_alpha(int(250 * fade))
            surface.blit(ts, ts.get_rect(center=cr.center))

        cap_dfs = self._font_caption.render("Stack: goes deep, then backtracks", True, _MUTED_COPY)
        cap_dfs.set_alpha(int(235 * fade))
        surface.blit(cap_dfs, (rx, ry + 6 * (cell + gap) + 16))

        # Subtle legend at bottom-right of diagram plate
        leg_y = area.bottom - 34
        leg_txt = self._font_micro.render("Z  Zombie Start        P  Player Target", True, _MUTED_COPY)
        leg_txt.set_alpha(int(200 * fade))
        surface.blit(leg_txt, (area.x + 28, leg_y))

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fade = _ease_out_cubic(_clamp(self.fade_time / 0.45))

        # 1. Darkened corridor + parallax fog + floating dust + vignette
        surface.blit(self._backdrop, (0, 0))
        self.fog.draw(surface, visibility=0.75 * fade)
        self.dust.draw(surface, fade)
        surface.blit(self._vignette, (0, 0))

        # 2. Title & plain one-line subtitle within 48px safe margins
        title_img = self._title_surface.copy()
        title_img.set_alpha(int(255 * fade))
        surface.blit(title_img, (self.MARGIN - 8, self.MARGIN - 4))

        sub = self._font_sub.render("Learn the controls, your goal, and how the undead hunt.", True, _MUTED_COPY)
        sub.set_alpha(int(225 * fade))
        surface.blit(sub, (self.MARGIN, 126))

        # 3. Left column (Controls & Objectives) + Right column (BFS vs DFS diagram)
        self._draw_controls_and_objectives(surface, fade)
        self._draw_animated_diagram(surface, fade)

        # 4. Plain text bottom navigation
        self.nav.draw(surface, fade)
