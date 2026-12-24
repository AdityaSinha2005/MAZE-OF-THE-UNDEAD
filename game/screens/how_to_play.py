"""Screen 8: Atmospheric Interactive How to Play Screen (crisp text rendering)."""

import math
import random
from typing import Dict, List, Optional, Tuple
import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH
from game.screens.base import BaseScreen, ScreenContext
from game.screens.mobile_ui import (
    MOBILE_WIDTH,
    MobileActionBar,
    build_portrait_corridor,
    build_portrait_vignette,
    draw_mobile_header,
    draw_smoked_panel,
)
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

_COOL_BLUE: Tuple[int, int, int] = (108, 178, 236)
_COOL_BLUE_DIM: Tuple[int, int, int] = (34, 68, 104)
_AMBER_DIM: Tuple[int, int, int] = (104, 66, 28)
_SLATE_MUTED: Tuple[int, int, int] = (192, 198, 208)
_GLASS_BG: Tuple[int, int, int] = (10, 14, 21)
_GLASS_BORDER: Tuple[int, int, int] = (48, 60, 78)
_KEY_BG: Tuple[int, int, int] = (17, 23, 33)
_KEY_BORDER: Tuple[int, int, int] = (78, 90, 110)


def _load_sans(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("segoeui", "arial", "calibri", "georgia"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("arial", size, bold=bold)


def _blit_crisp(
    surface: pygame.Surface,
    surf: pygame.Surface,
    pos: Tuple[int, int],
    fade: float,
) -> None:
    """Blit at full native crispness once fade-in completes (no alpha-blur at rest)."""
    if fade >= 0.99:
        surface.blit(surf, pos)
    elif fade > 0.02:
        copy = surf.copy()
        copy.set_alpha(int(255 * fade))
        surface.blit(copy, pos)


class _DustMotes:
    """Floating amber dust motes drifting lazily across the dark corridor."""

    def __init__(self, count: int = 58, seed: int = 209) -> None:
        rng = random.Random(seed)
        self._layer = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.motes: List[dict] = [
            {
                "x": rng.uniform(0.0, float(SCREEN_WIDTH)),
                "y": rng.uniform(0.0, float(SCREEN_HEIGHT)),
                "vx": rng.uniform(-7.0, 10.0),
                "vy": rng.uniform(-12.0, -3.0),
                "r": rng.choice((1, 1, 2)),
                "alpha": rng.randint(18, 52),
                "phase": rng.uniform(0.0, math.tau),
            }
            for _ in range(count)
        ]

    def update(self, dt: float) -> None:
        for m in self.motes:
            m["phase"] += dt * 1.4
            m["x"] = (m["x"] + (m["vx"] + math.sin(m["phase"]) * 4.5) * dt) % SCREEN_WIDTH
            m["y"] = (m["y"] + m["vy"] * dt) % SCREEN_HEIGHT

    def draw(self, surface: pygame.Surface, lantern_pos: Tuple[float, float], fade: float) -> None:
        if fade <= 0.02:
            return
        self._layer.fill((0, 0, 0, 0))
        lx, ly = lantern_pos
        for m in self.motes:
            dist = math.hypot(m["x"] - lx, m["y"] - ly)
            boost = _clamp(1.0 - dist / 420.0)
            a = int((m["alpha"] * 0.55 + boost * 120) * fade)
            if a > 3:
                pygame.draw.circle(self._layer, (*MENU_AMBER_CORE, min(200, a)), (int(m["x"]), int(m["y"])), m["r"])
        surface.blit(self._layer, (0, 0))


class _BottomTextNav:
    """Borderless text navigation matching the Main Menu interaction style."""

    def __init__(self, items: List[Tuple[str, str, Tuple[int, int]]]) -> None:
        self.items = items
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
            shift_x = int(12.0 * _ease_out_cubic(w))
            dim_c = (132, 138, 148)
            r = int(dim_c[0] + (MENU_OFF_WHITE[0] - dim_c[0]) * w)
            g = int(dim_c[1] + (MENU_OFF_WHITE[1] - dim_c[1]) * w)
            b = int(dim_c[2] + (MENU_OFF_WHITE[2] - dim_c[2]) * w)

            font = self._font_active if w > 0.5 else self._font
            txt = font.render(label, True, (r, g, b))
            draw_x = x + shift_x
            _blit_crisp(surface, txt, (draw_x, y), fade)

            if w > 0.04:
                line_w = int(txt.get_width() * _ease_out_cubic(w))
                line_surf = pygame.Surface((max(2, line_w + 4), 4), pygame.SRCALPHA)
                pygame.draw.line(
                    line_surf,
                    (*MENU_BLOOD_RED, int(240 * w * fade)),
                    (0, 2),
                    (line_w, 2),
                    2,
                )
                surface.blit(line_surf, (draw_x, y + txt.get_height() + 4))


class HowToPlayScreen(BaseScreen):
    """Immersive survival manual & live BFS vs DFS mini-chase demonstration."""

    MARGIN: int = 52

    MINI_GRID: List[List[int]] = [
        [0, 0, 0, 1, 0, 0, 0],
        [0, 1, 0, 0, 0, 1, 0],
        [0, 1, 0, 1, 0, 0, 0],
        [0, 0, 0, 1, 0, 1, 0],
        [1, 0, 1, 0, 0, 0, 0],
        [0, 0, 0, 0, 1, 0, 0],
    ]
    Z_START: Tuple[int, int] = (0, 3)
    P_TARGET: Tuple[int, int] = (6, 4)

    BFS_PATH: List[Tuple[int, int]] = [
        (0, 3), (1, 3), (1, 4), (1, 5), (2, 5), (3, 5), (3, 4), (4, 4), (5, 4), (6, 4)
    ]
    BFS_DIST: Dict[Tuple[int, int], int] = {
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

    DFS_ORDER: List[Tuple[int, int]] = [
        (0, 3), (0, 2), (0, 1), (0, 0), (1, 0), (2, 0), (2, 1), (3, 1),
        (4, 1), (4, 0), (5, 0), (6, 0), (6, 1), (6, 2), (5, 2), (4, 2),
        (4, 3), (4, 4), (5, 4), (6, 4),
    ]

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.fade_time: float = 0.0
        self.lantern_x: float = 950.0
        self.lantern_y: float = 420.0

        self.fog = Fog(seed=37)
        self.dust = _DustMotes()

        self._font_sub = _load_sans(18, bold=False)
        self._font_sec = _load_serif_font(22, bold=True)
        self._font_body = _load_sans(17, bold=False)
        self._font_body_bold = _load_sans(17, bold=True)
        self._font_key = _load_sans(14, bold=True)
        self._font_cap = _load_sans(15, bold=False)
        self._font_micro = _load_sans(13, bold=True)

        self._title_surf = self._build_title()
        self._backdrop = self._build_corridor_backdrop()
        self._vignette = self._build_vignette()
        self._lantern_tex = self._build_lantern_glow()

        self.nav = _BottomTextNav(
            [
                ("Back to Menu", "MAIN_MENU", (self.MARGIN, SCREEN_HEIGHT - 78)),
                ("Try Live Visualizer", "VISUALIZER", (295, SCREEN_HEIGHT - 78)),
            ]
        )

        # Mobile 540x960 portrait layout state
        self._m_nav = MobileActionBar(
            [("MAIN_MENU", "Back to Menu"), ("VISUALIZER", "Live Visualizer")],
            font_size=18,
        )
        self._m_nav.layout_row(y=860, margin_x=24, total_w=MOBILE_WIDTH, height=44, gap=12)
        self._m_backdrop: Optional[pygame.Surface] = None
        self._m_vignette: Optional[pygame.Surface] = None
        self._m_font_sec_sm = _load_serif_font(19, bold=True)
        self._m_font_body_sm = _load_sans(14, bold=False)
        self._m_font_body_sm_b = _load_sans(14, bold=True)

    def on_enter(self, ctx: ScreenContext) -> None:
        self.anim_time = 1.6
        self.fade_time = 0.0
        self.nav.reset()

    def _build_title(self) -> pygame.Surface:
        font = _load_serif_font(52, bold=True)
        main = font.render("How to Play", True, MENU_OFF_WHITE)
        shadow = font.render("How to Play", True, (112, 18, 22))
        surf = pygame.Surface((main.get_width() + 12, main.get_height() + 10), pygame.SRCALPHA)
        surf.blit(shadow, (1, 2))
        surf.blit(main, (0, 0))
        return surf

    def _build_corridor_backdrop(self) -> pygame.Surface:
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        surf.fill(MENU_BG_BASE)
        vx, vy = 945, 390

        pygame.draw.polygon(surf, (5, 7, 12), [(0, 0), (SCREEN_WIDTH, 0), (vx + 60, vy - 55), (vx - 60, vy - 55)])
        pygame.draw.polygon(
            surf,
            (10, 14, 21),
            [(0, SCREEN_HEIGHT), (SCREEN_WIDTH, SCREEN_HEIGHT), (vx + 60, vy + 70), (vx - 60, vy + 70)],
        )
        pygame.draw.polygon(surf, (13, 18, 27), [(0, 0), (vx - 60, vy - 55), (vx - 60, vy + 70), (0, SCREEN_HEIGHT)])
        pygame.draw.polygon(
            surf,
            (13, 18, 27),
            [(SCREEN_WIDTH, 0), (vx + 60, vy - 55), (vx + 60, vy + 70), (SCREEN_WIDTH, SCREEN_HEIGHT)],
        )

        depths = [0.16, 0.34, 0.52, 0.68, 0.81, 0.91]
        for idx, t in enumerate(depths):
            lx = int((vx - 60) * t)
            rx = int(SCREEN_WIDTH + ((vx + 60) - SCREEN_WIDTH) * t)
            ty = int((vy - 55) * t)
            by = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t)
            pygame.draw.line(surf, (22, 29, 41), (lx, ty), (lx, by), 1)
            pygame.draw.line(surf, (22, 29, 41), (rx, ty), (rx, by), 1)
            pygame.draw.line(surf, (15, 20, 30), (lx, by), (rx, by), 1)

            if idx in (1, 3):
                t2 = depths[idx + 1]
                lx2 = int((vx - 60) * t2)
                ty2 = int((vy - 55) * t2)
                by2 = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t2)
                pygame.draw.polygon(surf, (5, 7, 11), [(lx, ty + 18), (lx2, ty2 + 12), (lx2, by2), (lx, by)])
            if idx in (2, 4) and idx + 1 < len(depths):
                t2 = depths[idx + 1]
                rx2 = int(SCREEN_WIDTH + ((vx + 60) - SCREEN_WIDTH) * t2)
                ty2 = int((vy - 55) * t2)
                by2 = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t2)
                pygame.draw.polygon(surf, (5, 7, 11), [(rx, ty + 18), (rx2, ty2 + 12), (rx2, by2), (rx, by)])

        pygame.draw.rect(surf, (5, 7, 11), pygame.Rect(vx - 60, vy - 55, 120, 125))
        pygame.draw.polygon(
            surf,
            (28, 24, 20),
            [(vx + 1, vy + 64), (vx + 11, vy + 64), (vx + 44, vy + 150), (vx - 16, vy + 150)],
        )
        pygame.draw.rect(surf, (78, 66, 52), pygame.Rect(vx + 2, vy - 14, 7, 74))

        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((4, 6, 10, 152))
        surf.blit(veil, (0, 0))
        return surf

    def _build_vignette(self) -> pygame.Surface:
        vig = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for i in range(10):
            pad = i * 28
            alpha = int(172 * (1.0 - i / 10.0) ** 1.8)
            rect = pygame.Rect(pad, pad, SCREEN_WIDTH - pad * 2, SCREEN_HEIGHT - pad * 2)
            if rect.width > 40 and rect.height > 40:
                pygame.draw.rect(vig, (2, 3, 6, alpha), rect, width=32)
        return vig

    def _build_lantern_glow(self) -> pygame.Surface:
        sz = 120
        small = pygame.Surface((sz, sz), pygame.SRCALPHA)
        c = sz * 0.5
        for y in range(sz):
            for x in range(sz):
                d = math.hypot(x - c, y - c) / c
                if d < 1.0:
                    falloff = (0.5 + 0.5 * math.cos(math.pi * d)) ** 1.8
                    a = int(32 * falloff)
                    if a > 0:
                        small.set_at((x, y), (*MENU_AMBER_WARM, a))
        return pygame.transform.smoothscale(small, (620, 620))

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if ctx.is_mobile:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    ctx.sound.play("menu_move")
                    return "MAIN_MENU"
                if event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d, pygame.K_TAB):
                    self._m_nav.selected_index = (self._m_nav.selected_index + 1) % len(self._m_nav.items)
                    ctx.sound.play("menu_move")
                    return None
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    ctx.sound.play("flashlight_click")
                    return self._m_nav.items[self._m_nav.selected_index][0]
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                hit = self._m_nav.hit_test(event.pos)
                if hit is not None:
                    ctx.sound.play("flashlight_click")
                    return hit
            return None
        return self.nav.handle_event(event, ctx)

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        self.fade_time += dt
        follow = 1.0 - math.exp(-7.0 * dt)
        self.lantern_x += (mouse_pos[0] - self.lantern_x) * follow
        self.lantern_y += (mouse_pos[1] - self.lantern_y) * follow
        self.fog.update(dt)
        self.dust.update(dt)
        if ctx.is_mobile:
            if self._m_nav.handle_mouse_motion(mouse_pos):
                ctx.sound.play("menu_move")
        else:
            self.nav.update(dt, mouse_pos, ctx)
        return None

    def _draw_keycap(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        label: str,
        fade: float,
        highlight: bool = False,
    ) -> None:
        cap = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        bg = (24, 28, 38) if highlight else _KEY_BG
        bd = MENU_AMBER_WARM if highlight else _KEY_BORDER
        pygame.draw.rect(cap, (*bg, int(235 * fade)), cap.get_rect(), border_radius=5)
        pygame.draw.rect(cap, (*bd, int(210 * fade)), cap.get_rect(), width=1, border_radius=5)
        surface.blit(cap, rect.topleft)
        txt = self._font_key.render(label, True, MENU_AMBER_WARM if highlight else MENU_OFF_WHITE)
        _blit_crisp(surface, txt, txt.get_rect(center=rect.center).topleft, fade)

    def _draw_left_guide(self, surface: pygame.Surface, fade: float) -> None:
        x = self.MARGIN
        w = 510

        y = 172
        sec_c = self._font_sec.render("Controls", True, MENU_OFF_WHITE)
        _blit_crisp(surface, sec_c, (x, y), fade)
        pygame.draw.line(surface, (*MENU_BLOOD_RED, int(190 * fade)), (x, y + 30), (x + 86, y + 30), 1)

        ctrl_card = pygame.Surface((w, 168), pygame.SRCALPHA)
        pygame.draw.rect(ctrl_card, (*_GLASS_BG, int(190 * fade)), ctrl_card.get_rect(), border_radius=8)
        pygame.draw.rect(ctrl_card, (*_GLASS_BORDER, int(180 * fade)), ctrl_card.get_rect(), width=1, border_radius=8)
        surface.blit(ctrl_card, (x, y + 44))

        pulse_idx = int(self.anim_time * 1.6) % 4
        kx, ky = x + 54, y + 66
        self._draw_keycap(surface, pygame.Rect(kx, ky, 34, 30), "W", fade, highlight=(pulse_idx == 0))
        self._draw_keycap(surface, pygame.Rect(kx - 38, ky + 34, 34, 30), "A", fade, highlight=(pulse_idx == 1))
        self._draw_keycap(surface, pygame.Rect(kx, ky + 34, 34, 30), "S", fade, highlight=(pulse_idx == 2))
        self._draw_keycap(surface, pygame.Rect(kx + 38, ky + 34, 34, 30), "D", fade, highlight=(pulse_idx == 3))

        move_lbl = self._font_body_bold.render("Move Survivor", True, MENU_OFF_WHITE)
        move_sub = self._font_cap.render("WASD or Arrow keys", True, _SLATE_MUTED)
        _blit_crisp(surface, move_lbl, (x + 20, y + 144), fade)
        _blit_crisp(surface, move_sub, (x + 20, y + 168), fade)

        pygame.draw.line(
            surface,
            (*_GLASS_BORDER, int(150 * fade)),
            (x + 196, y + 60),
            (x + 196, y + 196),
            1,
        )

        shortcuts = [
            ("P / Esc", "Pause game"),
            ("R", "Restart run"),
            ("V", "Live BFS / DFS view"),
        ]
        sy = y + 62
        for k_txt, desc in shortcuts:
            self._draw_keycap(surface, pygame.Rect(x + 218, sy, 74, 30), k_txt, fade, highlight=True)
            dt_surf = self._font_body.render(desc, True, MENU_OFF_WHITE)
            _blit_crisp(surface, dt_surf, (x + 306, sy + 3), fade)
            sy += 44

        ry = y + 236
        sec_r = self._font_sec.render("How to Survive", True, MENU_OFF_WHITE)
        _blit_crisp(surface, sec_r, (x, ry), fade)
        pygame.draw.line(surface, (*MENU_BLOOD_RED, int(190 * fade)), (x, ry + 30), (x + 150, ry + 30), 1)

        rules = [
            ("Collect Energy Crystals", "Gather every crystal scattered across the maze."),
            ("Unlock the Exit Gate", "The exit stays sealed until 0 crystals remain."),
            ("Outrun the Undead", "Stay out of reach — each level adds a faster hunter."),
            ("Choose Their Pathfinding", "Pick BFS or DFS in Algorithm Lab to shape the hunt."),
        ]
        pulse = 0.5 + 0.5 * math.sin(self.anim_time * 3.5)
        card_y = ry + 46
        for idx, (head, body) in enumerate(rules):
            rc = pygame.Surface((w, 72), pygame.SRCALPHA)
            pygame.draw.rect(rc, (*_GLASS_BG, int(185 * fade)), rc.get_rect(), border_radius=7)
            pygame.draw.rect(rc, (*_GLASS_BORDER, int(165 * fade)), rc.get_rect(), width=1, border_radius=7)
            pygame.draw.rect(rc, (*MENU_BLOOD_RED, int(185 * fade)), pygame.Rect(0, 12, 3, 48), border_radius=2)
            surface.blit(rc, (x, card_y))

            self._draw_rule_vignette_icon(surface, idx, x + 32, card_y + 36, pulse, fade)

            h_surf = self._font_body_bold.render(head, True, MENU_OFF_WHITE)
            b_surf = self._font_cap.render(body, True, _SLATE_MUTED)
            _blit_crisp(surface, h_surf, (x + 62, card_y + 12), fade)
            _blit_crisp(surface, b_surf, (x + 62, card_y + 38), fade)
            card_y += 82

    def _draw_rule_vignette_icon(
        self, surface: pygame.Surface, idx: int, cx: int, cy: int, pulse: float, fade: float
    ) -> None:
        ic = pygame.Surface((36, 36), pygame.SRCALPHA)
        m = 18
        a = int(240 * fade)
        if idx == 0:
            r = int(9 + 2 * pulse)
            pygame.draw.polygon(ic, (*MENU_AMBER_WARM, a), [(m, m - r), (m + r - 2, m), (m, m + r), (m - r + 2, m)])
            pygame.draw.polygon(ic, (*MENU_AMBER_CORE, a), [(m, m - 4), (m + 3, m), (m, m + 4), (m - 3, m)])
        elif idx == 1:
            unlocked = math.sin(self.anim_time * 1.4) > 0.0
            col = MENU_AMBER_WARM if unlocked else MENU_BLOOD_RED
            pygame.draw.rect(ic, (*col, a), pygame.Rect(9, 6, 18, 24), width=2, border_radius=3)
            if not unlocked:
                pygame.draw.line(ic, (*MENU_BLOOD_RED, a), (10, 18), (26, 18), 2)
            else:
                pygame.draw.rect(ic, (*MENU_AMBER_CORE, int(110 * fade)), pygame.Rect(13, 10, 10, 16), border_radius=2)
        elif idx == 2:
            pygame.draw.circle(ic, (28, 34, 44, a), (m, m), 11)
            pygame.draw.circle(ic, (*MENU_BLOOD_RED, int((155 + 100 * pulse) * fade)), (m - 4, m - 1), 2)
            pygame.draw.circle(ic, (*MENU_BLOOD_RED, int((155 + 100 * pulse) * fade)), (m + 4, m - 1), 2)
        else:
            pygame.draw.circle(ic, (*MENU_OFF_WHITE, a), (8, m), 3)
            pygame.draw.line(ic, (*MENU_AMBER_WARM, a), (11, m), (27, 10), 2)
            pygame.draw.line(ic, (*_COOL_BLUE, a), (11, m), (27, 26), 2)
            pygame.draw.circle(ic, (*MENU_AMBER_WARM, a), (27, 10), 3)
            pygame.draw.circle(ic, (*_COOL_BLUE, a), (27, 26), 3)
        surface.blit(ic, (cx - 18, cy - 18))

    def _draw_live_hunt_arena(self, surface: pygame.Surface, fade: float) -> None:
        area = pygame.Rect(604, 172, SCREEN_WIDTH - self.MARGIN - 604, 598)

        sec = self._font_sec.render("How the Undead Hunt", True, MENU_OFF_WHITE)
        _blit_crisp(surface, sec, (area.x, area.y), fade)
        pygame.draw.line(surface, (*MENU_BLOOD_RED, int(190 * fade)), (area.x, area.y + 30), (area.x + 215, area.y + 30), 1)

        plate_rect = pygame.Rect(area.x, area.y + 44, area.width, area.height - 44)
        plate = pygame.Surface((plate_rect.width, plate_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(plate, (*_GLASS_BG, int(195 * fade)), plate.get_rect(), border_radius=8)
        pygame.draw.rect(plate, (*_GLASS_BORDER, int(180 * fade)), plate.get_rect(), width=1, border_radius=8)
        surface.blit(plate, plate_rect.topleft)

        cycle = self.anim_time % 11.5
        search_t = _clamp(cycle / 4.8)
        walk_t = _clamp((cycle - 4.6) / 4.6)

        cell = 44
        gap = 5
        grid_w = 7 * cell + 6 * gap
        pane_w = plate_rect.width // 2

        lx = plate_rect.x + (pane_w - grid_w) // 2
        ly = plate_rect.y + 84
        self._draw_hunt_pane(
            surface=surface,
            origin=(lx, ly),
            cell=cell,
            gap=gap,
            title="Breadth-First (BFS)",
            caption="Queue: finds the shortest route",
            accent=MENU_AMBER_WARM,
            dim_accent=_AMBER_DIM,
            mode="BFS",
            search_t=search_t,
            walk_t=walk_t,
            fade=fade,
        )

        div_x = plate_rect.x + pane_w
        pygame.draw.line(
            surface,
            (*_GLASS_BORDER, int(155 * fade)),
            (div_x, plate_rect.y + 24),
            (div_x, plate_rect.bottom - 64),
            1,
        )

        rx = plate_rect.x + pane_w + (pane_w - grid_w) // 2
        ry = ly
        self._draw_hunt_pane(
            surface=surface,
            origin=(rx, ry),
            cell=cell,
            gap=gap,
            title="Depth-First (DFS)",
            caption="Stack: dives deep, then backtracks",
            accent=_COOL_BLUE,
            dim_accent=_COOL_BLUE_DIM,
            mode="DFS",
            search_t=search_t,
            walk_t=walk_t,
            fade=fade,
        )

        leg_y = plate_rect.bottom - 36
        pygame.draw.line(
            surface,
            (*_GLASS_BORDER, int(130 * fade)),
            (plate_rect.x + 24, leg_y - 14),
            (plate_rect.right - 24, leg_y - 14),
            1,
        )
        legend_items = [
            (MENU_BLOOD_RED, "Zombie Start"),
            (MENU_OFF_WHITE, "Survivor Target"),
            (MENU_AMBER_WARM, "BFS Shortest Wave"),
            (_COOL_BLUE, "DFS Deep Branch"),
        ]
        leg_x = plate_rect.x + 28
        for col, label in legend_items:
            dot = pygame.Surface((12, 12), pygame.SRCALPHA)
            pygame.draw.circle(dot, (*col, int(240 * fade)), (6, 6), 5)
            surface.blit(dot, (leg_x, leg_y + 2))
            lt = self._font_micro.render(label, True, _SLATE_MUTED)
            _blit_crisp(surface, lt, (leg_x + 18, leg_y - 1), fade)
            leg_x += lt.get_width() + 52

    def _draw_hunt_pane(
        self,
        surface: pygame.Surface,
        origin: Tuple[int, int],
        cell: int,
        gap: int,
        title: str,
        caption: str,
        accent: Tuple[int, int, int],
        dim_accent: Tuple[int, int, int],
        mode: str,
        search_t: float,
        walk_t: float,
        fade: float,
    ) -> None:
        ox, oy = origin

        t_surf = self._font_sec.render(title, True, accent)
        _blit_crisp(surface, t_surf, (ox, oy - 56), fade)

        if mode == "BFS":
            max_wave = int(search_t * 8.99)
            explored_count = sum(1 for d in self.BFS_DIST.values() if d <= max_wave)
            path_nodes = self.BFS_PATH
            metric_txt = f"Nodes: {explored_count:02d}   ·   Path: 9 steps"
        else:
            step_idx = min(len(self.DFS_ORDER) - 1, int(search_t * len(self.DFS_ORDER)))
            active_dfs = self.DFS_ORDER[: step_idx + 1]
            active_set = set(active_dfs)
            explored_count = len(active_dfs)
            path_nodes = self.DFS_ORDER
            metric_txt = f"Nodes: {explored_count:02d}   ·   Path: 19 steps"

        m_surf = self._font_micro.render(metric_txt, True, _SLATE_MUTED)
        _blit_crisp(surface, m_surf, (ox, oy - 26), fade)

        path_set = set(path_nodes)

        for r in range(6):
            for c in range(7):
                cr = pygame.Rect(ox + c * (cell + gap), oy + r * (cell + gap), cell, cell)
                pos = (c, r)
                is_wall = self.MINI_GRID[r][c] == 1

                if is_wall:
                    col = (4, 6, 10)
                elif pos == self.Z_START:
                    col = (72, 18, 22)
                elif pos == self.P_TARGET:
                    col = (228, 222, 212)
                elif mode == "BFS":
                    d = self.BFS_DIST.get(pos, 99)
                    if walk_t > 0.01 and pos in path_set:
                        col = (145, 96, 40)
                    elif d <= max_wave:
                        col = accent if d == max_wave else dim_accent
                    else:
                        col = (26, 34, 46)
                else:
                    if pos == active_dfs[-1] and walk_t <= 0.01:
                        col = accent
                    elif pos in active_set:
                        col = dim_accent
                    else:
                        col = (26, 34, 46)

                cs = pygame.Surface((cell, cell), pygame.SRCALPHA)
                pygame.draw.rect(cs, (*col, int(240 * fade)), cs.get_rect(), border_radius=5)
                if not is_wall and pos != self.P_TARGET:
                    pygame.draw.rect(cs, (42, 52, 68, int(150 * fade)), cs.get_rect(), width=1, border_radius=5)
                surface.blit(cs, cr.topleft)

        if mode == "BFS" and search_t >= 0.92:
            pts = [(ox + c * (cell + gap) + cell // 2, oy + r * (cell + gap) + cell // 2) for c, r in path_nodes]
            ll = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            pygame.draw.lines(ll, (*accent, int(230 * fade)), False, pts, 3)
            surface.blit(ll, (0, 0))
        elif mode == "DFS" and len(active_dfs) >= 2:
            pts = [(ox + c * (cell + gap) + cell // 2, oy + r * (cell + gap) + cell // 2) for c, r in active_dfs]
            ll = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            pygame.draw.lines(ll, (*accent, int(220 * fade)), False, pts, 3)
            surface.blit(ll, (0, 0))

        tc, tr = self.P_TARGET
        tx = ox + tc * (cell + gap) + cell // 2
        ty = oy + tr * (cell + gap) + cell // 2
        t_lbl = self._font_micro.render("P", True, MENU_BG_BASE)
        _blit_crisp(surface, t_lbl, t_lbl.get_rect(center=(tx, ty)).topleft, fade)

        if walk_t > 0.0:
            f_idx = walk_t * (len(path_nodes) - 1)
            i0 = min(len(path_nodes) - 1, int(f_idx))
            i1 = min(len(path_nodes) - 1, i0 + 1)
            frac = f_idx - i0
            zc = path_nodes[i0][0] + (path_nodes[i1][0] - path_nodes[i0][0]) * frac
            zr = path_nodes[i0][1] + (path_nodes[i1][1] - path_nodes[i0][1]) * frac
        else:
            zc, zr = float(self.Z_START[0]), float(self.Z_START[1])

        zx = int(ox + zc * (cell + gap) + cell // 2)
        zy = int(oy + zr * (cell + gap) + cell // 2)
        z_tok = pygame.Surface((32, 32), pygame.SRCALPHA)
        pygame.draw.circle(z_tok, (*MENU_BLOOD_RED, int(75 * fade)), (16, 16), 15)
        pygame.draw.circle(z_tok, (*MENU_BLOOD_RED, int(248 * fade)), (16, 16), 10)
        pygame.draw.circle(z_tok, (*MENU_OFF_WHITE, int(250 * fade)), (13, 15), 2)
        pygame.draw.circle(z_tok, (*MENU_OFF_WHITE, int(250 * fade)), (19, 15), 2)
        surface.blit(z_tok, (zx - 16, zy - 16))

        cap_y = oy + 6 * (cell + gap) + 18
        c_surf = self._font_cap.render(caption, True, MENU_OFF_WHITE)
        _blit_crisp(surface, c_surf, (ox, cap_y), fade)

        status_str = (
            "Chasing along path..."
            if 0.02 < walk_t < 0.99
            else ("Target caught!" if walk_t >= 0.99 else "Scanning maze...")
        )
        st_surf = self._font_micro.render(status_str, True, accent)
        _blit_crisp(surface, st_surf, (ox, cap_y + 24), fade)

    def _draw_mobile(self, surface: pygame.Surface, fade: float) -> None:
        if self._m_backdrop is None:
            self._m_backdrop = build_portrait_corridor()
            veil = pygame.Surface(self._m_backdrop.get_size(), pygame.SRCALPHA)
            veil.fill((4, 6, 10, 152))
            self._m_backdrop.blit(veil, (0, 0))
            self._m_vignette = build_portrait_vignette()

        surface.blit(self._m_backdrop, (0, 0))
        if self._m_vignette is not None:
            surface.blit(self._m_vignette, (0, 0))

        draw_mobile_header(
            surface,
            "How to Play",
            "Controls, survival rules & live BFS vs DFS demo.",
            title_size=32,
            y_top=20,
        )

        # Compact Controls Strip
        ctrl_rect = pygame.Rect(24, 108, 492, 114)
        draw_smoked_panel(surface, ctrl_rect, border_color=_GLASS_BORDER, fill_alpha=202, radius=9)
        c_title = self._m_font_sec_sm.render("Controls", True, MENU_OFF_WHITE)
        surface.blit(c_title, (ctrl_rect.x + 16, ctrl_rect.y + 10))
        pygame.draw.line(surface, MENU_BLOOD_RED, (ctrl_rect.x + 16, ctrl_rect.y + 34), (ctrl_rect.x + 88, ctrl_rect.y + 34), 1)

        chips = [
            ("D-Pad / WASD", "Move"),
            ("Tab", "Swap AI"),
            ("F", "Torchlight"),
            ("P / Esc", "Pause"),
        ]
        for idx, (k_lbl, d_lbl) in enumerate(chips):
            col = idx % 2
            row = idx // 2
            cx = ctrl_rect.x + 16 + col * 242
            cy = ctrl_rect.y + 44 + row * 32
            self._draw_keycap(surface, pygame.Rect(cx, cy, 106, 24), k_lbl, fade, highlight=(idx < 2))
            ds = self._m_font_body_sm.render(d_lbl, True, MENU_OFF_WHITE)
            surface.blit(ds, (cx + 114, cy + 3))

        # Survival Rules List
        sec_r = self._m_font_sec_sm.render("How to Survive", True, MENU_OFF_WHITE)
        surface.blit(sec_r, (24, 234))
        pygame.draw.line(surface, MENU_BLOOD_RED, (24, 258), (150, 258), 1)

        rules = [
            ("01", "Collect All Crystals", "Energy crystals unlock the sealed exit door."),
            ("02", "Switch Hunter AI", "Compare BFS shortest pursuit vs DFS deep flanking."),
            ("03", "Torchlight Mode", "Toggle darkness beam for extra challenge & sight."),
            ("04", "Survive 3 Sectors", "Each floor adds a zombie hunter and faster speed."),
        ]
        ry = 266
        for num, head, body in rules:
            rbox = pygame.Rect(24, ry, 492, 42)
            draw_smoked_panel(surface, rbox, border_color=(34, 42, 56), fill_alpha=182, radius=7)
            ns = self._m_font_body_sm_b.render(num, True, MENU_BLOOD_RED)
            hs = self._m_font_body_sm_b.render(head + ":", True, MENU_OFF_WHITE)
            bs = self._m_font_body_sm.render(body, True, _SLATE_MUTED)
            surface.blit(ns, (rbox.x + 12, rbox.y + 5))
            surface.blit(hs, (rbox.x + 42, rbox.y + 5))
            surface.blit(bs, (rbox.x + 42, rbox.y + 22))
            ry += 48

        # Live BFS vs DFS Hunt Arena
        plate = pygame.Rect(24, 468, 492, 372)
        draw_smoked_panel(surface, plate, border_color=_GLASS_BORDER, fill_alpha=208, radius=9)
        h_lbl = self._m_font_sec_sm.render("How the Undead Hunt (Live)", True, MENU_OFF_WHITE)
        surface.blit(h_lbl, (plate.x + 16, plate.y + 12))
        pygame.draw.line(surface, MENU_BLOOD_RED, (plate.x + 16, plate.y + 36), (plate.x + 190, plate.y + 36), 1)

        cycle = (self.anim_time % 9.0) / 9.0
        search_t = _clamp(cycle / 0.45)
        walk_t = _clamp((cycle - 0.45) / 0.42)

        cell = 26
        gap = 3
        ly = plate.y + 106
        self._draw_hunt_pane(
            surface=surface,
            origin=(plate.x + 22, ly),
            cell=cell,
            gap=gap,
            title="BFS (Queue)",
            caption="Shortest path",
            accent=MENU_AMBER_WARM,
            dim_accent=_AMBER_DIM,
            mode="BFS",
            search_t=search_t,
            walk_t=walk_t,
            fade=fade,
        )
        self._draw_hunt_pane(
            surface=surface,
            origin=(plate.x + 264, ly),
            cell=cell,
            gap=gap,
            title="DFS (Stack)",
            caption="Deep & backtracks",
            accent=_COOL_BLUE,
            dim_accent=_COOL_BLUE_DIM,
            mode="DFS",
            search_t=search_t,
            walk_t=walk_t,
            fade=fade,
        )

        # Compact legend row
        leg_y = plate.bottom - 26
        leg_x = plate.x + 18
        for col, lbl in (
            (MENU_BLOOD_RED, "Zombie"),
            (MENU_OFF_WHITE, "Survivor"),
            (MENU_AMBER_WARM, "BFS"),
            (_COOL_BLUE, "DFS"),
        ):
            pygame.draw.circle(surface, col, (leg_x + 6, leg_y + 7), 4)
            ls = self._font_micro.render(lbl, True, _SLATE_MUTED)
            surface.blit(ls, (leg_x + 16, leg_y))
            leg_x += ls.get_width() + 44

        self._m_nav.draw(surface, primary_id="VISUALIZER", accent=MENU_AMBER_WARM)

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fade = _ease_out_cubic(_clamp(self.fade_time / 0.40))
        if ctx.is_mobile:
            self._draw_mobile(surface, fade)
            return

        surface.blit(self._backdrop, (0, 0))
        lantern_copy = self._lantern_tex.copy()
        lantern_copy.set_alpha(int(230 * fade))
        surface.blit(lantern_copy, (int(self.lantern_x - 310), int(self.lantern_y - 310)))

        self.fog.draw(surface, visibility=0.72 * fade)
        self.dust.draw(surface, (self.lantern_x, self.lantern_y), fade)
        surface.blit(self._vignette, (0, 0))

        _blit_crisp(surface, self._title_surf, (self.MARGIN, 42), fade)

        sub = self._font_sub.render(
            "Learn the controls, your goal, and watch BFS vs DFS hunt in real time.",
            True,
            _SLATE_MUTED,
        )
        _blit_crisp(surface, sub, (self.MARGIN, 114), fade)

        self._draw_left_guide(surface, fade)
        self._draw_live_hunt_arena(surface, fade)

        self.nav.draw(surface, fade)
        hint = self._font_micro.render(
            "Left / Right  Select    ·    Enter  Open    ·    Esc  Back",
            True,
            (164, 172, 184),
        )
        _blit_crisp(surface, hint, (SCREEN_WIDTH - self.MARGIN - hint.get_width(), SCREEN_HEIGHT - 68), fade)
