"""Screen 7: Warm-Amber Dark-Horror Victory Screen ("Maze Escaped!")."""

import math
from typing import List, Optional, Tuple
import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH
from game.screens.base import BaseScreen, ScreenContext
from game.screens.mobile_ui import (
    MOBILE_WIDTH,
    MobileActionBar,
    build_portrait_vignette,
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

_SLATE_MUTED: Tuple[int, int, int] = (192, 198, 208)
_GLASS_BG: Tuple[int, int, int] = (11, 15, 20)
_GLASS_BORDER: Tuple[int, int, int] = (68, 60, 48)


def _load_sans(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("segoeui", "arial", "calibri", "georgia"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("arial", size, bold=bold)


def _load_mono(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("consolas", "lucidaconsole", "couriernew"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("consolas", size, bold=bold)


class VictoryScreen(BaseScreen):
    """Displayed upon clearing Level 3 and escaping the maze."""

    MARGIN: int = 84

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.fade_time: float = 0.0
        self.selected_idx: int = 0
        self.items: List[Tuple[str, str, int]] = [
            ("Restart", "START_NEW_RUN", self.MARGIN),
            ("Main Menu", "MAIN_MENU", self.MARGIN + 185),
        ]

        self.fog = Fog(seed=83)
        self._font_hero = _load_serif_font(56, bold=True)
        self._font_h2 = _load_serif_font(28, bold=True)
        self._font_sub = _load_sans(18, bold=False)
        self._font_label = _load_sans(13, bold=True)
        self._font_val = _load_mono(22, bold=True)
        self._font_nav = _load_serif_font(25, bold=False)
        self._font_nav_active = _load_serif_font(26, bold=True)

        self._weights: List[float] = [1.0, 0.0]
        self._hit_rects: List[pygame.Rect] = [
            pygame.Rect(x - 10, 668 - 6, 170, 44) for _, _, x in self.items
        ]
        self._vignette = self._build_vignette()

        # Mobile 540x960 portrait layout state
        self._m_action_bar = MobileActionBar(
            [("START_NEW_RUN", "Restart Mission"), ("MAIN_MENU", "Main Menu")],
            font_size=18,
        )
        self._m_action_bar.layout_row(y=756, margin_x=24, total_w=MOBILE_WIDTH, height=48, gap=12)
        self._m_vignette: Optional[pygame.Surface] = None
        self._m_font_hero = _load_serif_font(40, bold=True)
        self._m_font_h2 = _load_serif_font(22, bold=True)

    def on_enter(self, ctx: ScreenContext) -> None:
        self.fade_time = 0.0
        self.selected_idx = 0
        self._weights = [1.0, 0.0]

    def _build_vignette(self) -> pygame.Surface:
        vig = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for i in range(10):
            pad = i * 28
            alpha = int(165 * (1.0 - i / 10.0) ** 1.8)
            rect = pygame.Rect(pad, pad, SCREEN_WIDTH - pad * 2, SCREEN_HEIGHT - pad * 2)
            if rect.width > 40 and rect.height > 40:
                pygame.draw.rect(vig, (3, 4, 7, alpha), rect, width=32)
        return vig

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d, pygame.K_TAB):
                self.selected_idx = 1 - self.selected_idx
                self._m_action_bar.selected_index = self.selected_idx
                ctx.sound.play("menu_move")
                return None
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                ctx.sound.play("flashlight_click")
                return self.items[self.selected_idx][1]
            if event.key == pygame.K_ESCAPE:
                ctx.sound.play("menu_move")
                return "MAIN_MENU"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if ctx.is_mobile:
                hit = self._m_action_bar.hit_test(event.pos)
                if hit is not None:
                    ctx.sound.play("flashlight_click")
                    return hit
                return None
            for idx, rect in enumerate(self._hit_rects):
                if rect.collidepoint(event.pos):
                    ctx.sound.play("flashlight_click")
                    return self.items[idx][1]
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        self.fade_time += dt
        self.fog.update(dt)

        if ctx.is_mobile:
            if self._m_action_bar.handle_mouse_motion(mouse_pos):
                self.selected_idx = self._m_action_bar.selected_index
                ctx.sound.play("menu_move")
        else:
            for idx, rect in enumerate(self._hit_rects):
                if rect.collidepoint(mouse_pos) and idx != self.selected_idx:
                    self.selected_idx = idx
                    ctx.sound.play("menu_move")
                    break

        rate = min(1.0, dt * 11.0)
        for i in range(len(self.items)):
            target = 1.0 if i == self.selected_idx else 0.0
            self._weights[i] += (target - self._weights[i]) * rate
        return None

    def _draw_open_exit_scene(self, surface: pygame.Surface, fade: float) -> None:
        """Draw the heavy containment door standing wide open into warm daylight."""
        cx, cy = 1070, 440
        pulse = 0.5 + 0.5 * math.sin(self.anim_time * 2.4)

        # Warm sunrise/safe-zone glow spilling out across the dark floor
        glow = pygame.Surface((620, 620), pygame.SRCALPHA)
        for r_i in range(9):
            rad = 290 - r_i * 28
            a = int((6 + r_i * 4 + 4 * pulse) * fade)
            pygame.draw.circle(glow, (*MENU_AMBER_WARM, a), (310, 310), rad)
        surface.blit(glow, (cx - 310, cy - 330))

        # Floor light trapezoid spilling forward
        spill = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        pygame.draw.polygon(
            spill,
            (*MENU_AMBER_WARM, int(44 * fade)),
            [(cx - 95, cy + 160), (cx + 95, cy + 160), (cx + 260, SCREEN_HEIGHT), (cx - 260, SCREEN_HEIGHT)],
        )
        surface.blit(spill, (0, 0))

        # Door frame + warm open exit portal
        frame = pygame.Rect(cx - 105, cy - 160, 210, 320)
        pygame.draw.rect(surface, (28, 22, 16), frame, border_radius=4)
        pygame.draw.rect(surface, MENU_AMBER_WARM, frame, width=2, border_radius=4)
        portal = frame.inflate(-16, -16)
        pygame.draw.rect(surface, (226, 178, 108), portal, border_radius=3)
        pygame.draw.rect(surface, MENU_AMBER_CORE, portal.inflate(-18, -18), border_radius=2)

    def _draw_mobile(self, surface: pygame.Surface, ctx: ScreenContext, fade: float) -> None:
        if self._m_vignette is None:
            self._m_vignette = build_portrait_vignette()

        surface.fill(MENU_BG_BASE)
        cx, cy = MOBILE_WIDTH // 2, 175
        pulse = 0.5 + 0.5 * math.sin(self.anim_time * 2.4)
        glow = pygame.Surface((320, 320), pygame.SRCALPHA)
        for r_i in range(7):
            rad = 150 - r_i * 18
            a = int((8 + r_i * 5 + 4 * pulse) * fade)
            pygame.draw.circle(glow, (*MENU_AMBER_WARM, a), (160, 160), rad)
        surface.blit(glow, (cx - 160, cy - 160))

        frame = pygame.Rect(cx - 56, cy - 86, 112, 172)
        pygame.draw.rect(surface, (28, 22, 16), frame, border_radius=4)
        pygame.draw.rect(surface, MENU_AMBER_WARM, frame, width=2, border_radius=4)
        portal = frame.inflate(-12, -12)
        pygame.draw.rect(surface, (226, 178, 108), portal, border_radius=3)
        pygame.draw.rect(surface, MENU_AMBER_CORE, portal.inflate(-14, -14), border_radius=2)
        surface.blit(self._m_vignette, (0, 0))

        t1 = self._m_font_hero.render("Maze Escaped!", True, MENU_AMBER_CORE)
        t2 = self._m_font_h2.render("You Survived the Undead", True, MENU_OFF_WHITE)
        surface.blit(t1, (24, 300))
        surface.blit(t2, (24, 352))
        sub = _load_sans(15).render("All 3 sectors cleared. You escaped.", True, _SLATE_MUTED)
        surface.blit(sub, (24, 392))

        summary = pygame.Rect(24, 444, 492, 232)
        draw_smoked_panel(surface, summary, border_color=_GLASS_BORDER, fill_alpha=215, radius=10)
        pygame.draw.rect(surface, MENU_AMBER_WARM, pygame.Rect(summary.x, summary.y + 18, 3, summary.height - 36), border_radius=2)

        mins = int(ctx.run_state.elapsed_time_sec) // 60
        secs = int(ctx.run_state.elapsed_time_sec) % 60
        cols = [
            ("Final Score", f"{ctx.run_state.score:06d}", MENU_AMBER_CORE),
            ("Time", f"{mins:02d}:{secs:02d}", MENU_OFF_WHITE),
            ("Crystals", f"{ctx.run_state.total_crystals_collected}", MENU_AMBER_WARM),
            ("Outrun AI", f"{ctx.run_state.algorithm} · {ctx.run_state.difficulty.title()}", MENU_OFF_WHITE),
        ]
        for idx, (lbl, val, col) in enumerate(cols):
            bx = summary.x + 18 + (idx % 2) * 234
            by = summary.y + 22 + (idx // 2) * 98
            box = pygame.Rect(bx, by, 222, 82)
            pygame.draw.rect(surface, (15, 19, 27), box, border_radius=6)
            pygame.draw.rect(surface, (44, 48, 58), box, width=1, border_radius=6)
            surface.blit(self._font_label.render(lbl, True, _SLATE_MUTED), (bx + 12, by + 14))
            surface.blit(self._font_val.render(val, True, col), (bx + 12, by + 38))

        self._m_action_bar.draw(surface, primary_id="START_NEW_RUN", accent=MENU_AMBER_WARM)

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fade = _ease_out_cubic(_clamp(self.fade_time / 0.45))
        if ctx.is_mobile:
            self._draw_mobile(surface, ctx, fade)
            return

        surface.fill(MENU_BG_BASE)
        self._draw_open_exit_scene(surface, fade)
        self.fog.draw(surface, visibility=0.65 * fade)
        surface.blit(self._vignette, (0, 0))

        t1 = self._font_hero.render("Maze Escaped!", True, MENU_AMBER_CORE)
        t2 = self._font_h2.render("You Survived the Undead", True, MENU_OFF_WHITE)
        surface.blit(t1, (self.MARGIN, 152))
        surface.blit(t2, (self.MARGIN, 228))

        sub = self._font_sub.render(
            "All 3 quarantine sectors cleared. The darkness is behind you.",
            True,
            _SLATE_MUTED,
        )
        surface.blit(sub, (self.MARGIN, 294))

        # Smoked-glass Summary
        summary = pygame.Rect(self.MARGIN, 378, 560, 224)
        panel = pygame.Surface((summary.width, summary.height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (*_GLASS_BG, int(212 * fade)), panel.get_rect(), border_radius=8)
        pygame.draw.rect(panel, (*_GLASS_BORDER, int(205 * fade)), panel.get_rect(), width=1, border_radius=8)
        pygame.draw.rect(panel, (*MENU_AMBER_WARM, int(215 * fade)), pygame.Rect(0, 18, 3, summary.height - 36), border_radius=2)
        surface.blit(panel, summary.topleft)

        mins = int(ctx.run_state.elapsed_time_sec) // 60
        secs = int(ctx.run_state.elapsed_time_sec) % 60
        cols = [
            ("Final Score", f"{ctx.run_state.score:06d}", MENU_AMBER_CORE),
            ("Completion Time", f"{mins:02d}:{secs:02d}", MENU_OFF_WHITE),
            ("Crystals Collected", f"{ctx.run_state.total_crystals_collected}", MENU_AMBER_WARM),
            ("Pathfinder Outrun", f"{ctx.run_state.algorithm}  ·  {ctx.run_state.difficulty.title()}", MENU_OFF_WHITE),
        ]
        for idx, (lbl, val, col) in enumerate(cols):
            bx = summary.x + 28 + (idx % 2) * 265
            by = summary.y + 28 + (idx // 2) * 90
            box = pygame.Rect(bx, by, 236, 72)
            pygame.draw.rect(surface, (15, 19, 27), box, border_radius=6)
            pygame.draw.rect(surface, (44, 48, 58), box, width=1, border_radius=6)
            surface.blit(self._font_label.render(lbl, True, _SLATE_MUTED), (bx + 14, by + 12))
            surface.blit(self._font_val.render(val, True, col), (bx + 14, by + 35))

        for i, (label, _, x) in enumerate(self.items):
            w = self._weights[i]
            shift_x = int(10.0 * _ease_out_cubic(w))
            r = int(MENU_DIM_TEXT[0] + (MENU_OFF_WHITE[0] - MENU_DIM_TEXT[0]) * w)
            g = int(MENU_DIM_TEXT[1] + (MENU_OFF_WHITE[1] - MENU_DIM_TEXT[1]) * w)
            b = int(MENU_DIM_TEXT[2] + (MENU_OFF_WHITE[2] - MENU_DIM_TEXT[2]) * w)
            font = self._font_nav_active if w > 0.5 else self._font_nav
            txt = font.render(label, True, (r, g, b))
            surface.blit(txt, (x + shift_x, 668))
            if w > 0.04:
                line_w = int(txt.get_width() * _ease_out_cubic(w))
                pygame.draw.line(
                    surface,
                    MENU_BLOOD_RED,
                    (x + shift_x, 668 + txt.get_height() + 4),
                    (x + shift_x + line_w, 668 + txt.get_height() + 4),
                    2,
                )
