"""Screen 6: Dark-Horror Game Over Screen ("You Have Been Caught")."""

from typing import List, Optional, Tuple
import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH
from game.graphics.sprites import draw_zombie_silhouette_art
from game.screens.base import BaseScreen, ScreenContext
from game.screens.mobile_ui import (
    MOBILE_WIDTH,
    MobileActionBar,
    build_portrait_vignette,
    draw_smoked_panel,
)
from game.screens.menu_scene import (
    Fog,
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
_GLASS_BG: Tuple[int, int, int] = (14, 10, 13)
_GLASS_BORDER: Tuple[int, int, int] = (86, 36, 40)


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


class GameOverScreen(BaseScreen):
    """Displayed when the survivor loses all lives to the undead."""

    MARGIN: int = 84

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.fade_time: float = 0.0
        self.selected_idx: int = 0
        self.items: List[Tuple[str, str, int]] = [
            ("Restart Mission", "START_NEW_RUN", self.MARGIN),
            ("Return to Main Menu", "MAIN_MENU", self.MARGIN + 260),
        ]

        self.fog = Fog(seed=73)
        self._font_hero = _load_serif_font(58, bold=True)
        self._font_sub = _load_sans(18, bold=False)
        self._font_label = _load_sans(13, bold=True)
        self._font_val = _load_mono(22, bold=True)
        self._font_nav = _load_serif_font(25, bold=False)
        self._font_nav_active = _load_serif_font(26, bold=True)

        self._weights: List[float] = [1.0, 0.0]
        self._hit_rects: List[pygame.Rect] = [
            pygame.Rect(x - 10, 668 - 6, 230, 44) for _, _, x in self.items
        ]
        self._vignette = self._build_crimson_vignette()

        # Mobile 540x960 portrait layout state
        self._m_action_bar = MobileActionBar(
            [("START_NEW_RUN", "Restart Mission"), ("MAIN_MENU", "Main Menu")],
            font_size=18,
        )
        self._m_action_bar.layout_row(y=756, margin_x=24, total_w=MOBILE_WIDTH, height=48, gap=12)
        self._m_vignette: Optional[pygame.Surface] = None
        self._m_font_hero = _load_serif_font(38, bold=True)

    def on_enter(self, ctx: ScreenContext) -> None:
        self.fade_time = 0.0
        self.selected_idx = 0
        self._weights = [1.0, 0.0]

    def _build_crimson_vignette(self) -> pygame.Surface:
        vig = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for i in range(11):
            pad = i * 26
            alpha = int(175 * (1.0 - i / 11.0) ** 1.8)
            rect = pygame.Rect(pad, pad, SCREEN_WIDTH - pad * 2, SCREEN_HEIGHT - pad * 2)
            if rect.width > 40 and rect.height > 40:
                pygame.draw.rect(vig, (14, 3, 5, alpha), rect, width=32)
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

    def _draw_mobile(self, surface: pygame.Surface, ctx: ScreenContext, fade: float) -> None:
        if self._m_vignette is None:
            self._m_vignette = build_portrait_vignette()

        surface.fill((12, 5, 7))
        draw_zombie_silhouette_art(
            surface,
            center=(355, 175),
            scale=0.76,
            anim_time=self.anim_time,
            accent=MENU_BLOOD_RED,
            eye_color=MENU_BLOOD_RED,
        )
        surface.blit(self._m_vignette, (0, 0))

        t1 = self._m_font_hero.render("You Have", True, MENU_OFF_WHITE)
        t2 = self._m_font_hero.render("Been Caught", True, MENU_BLOOD_RED)
        surface.blit(t1, (24, 310))
        surface.blit(t2, (24, 354))
        sub = _load_sans(15).render("The maze claimed another survivor.", True, _SLATE_MUTED)
        surface.blit(sub, (24, 404))

        summary = pygame.Rect(24, 444, 492, 232)
        draw_smoked_panel(surface, summary, border_color=_GLASS_BORDER, fill_alpha=215, radius=10)
        pygame.draw.rect(surface, MENU_BLOOD_RED, pygame.Rect(summary.x, summary.y + 18, 3, summary.height - 36), border_radius=2)

        cols = [
            ("Final Score", f"{ctx.run_state.score:06d}", MENU_OFF_WHITE),
            ("Crystals", f"{ctx.run_state.total_crystals_collected}", MENU_AMBER_WARM),
            ("Sector", f"Level {ctx.run_state.level} / 3", MENU_OFF_WHITE),
            ("Hunter AI", f"{ctx.run_state.algorithm} · {ctx.run_state.difficulty.title()}", MENU_BLOOD_RED),
        ]
        for idx, (lbl, val, col) in enumerate(cols):
            bx = summary.x + 18 + (idx % 2) * 234
            by = summary.y + 22 + (idx // 2) * 98
            box = pygame.Rect(bx, by, 222, 82)
            pygame.draw.rect(surface, (18, 12, 15), box, border_radius=6)
            pygame.draw.rect(surface, (52, 26, 30), box, width=1, border_radius=6)
            surface.blit(self._font_label.render(lbl, True, _SLATE_MUTED), (bx + 12, by + 14))
            surface.blit(self._font_val.render(val, True, col), (bx + 12, by + 38))

        self._m_action_bar.draw(surface, primary_id="START_NEW_RUN", accent=MENU_BLOOD_RED)

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fade = _ease_out_cubic(_clamp(self.fade_time / 0.45))
        if ctx.is_mobile:
            self._draw_mobile(surface, ctx, fade)
            return

        surface.fill((10, 5, 7))
        self.fog.draw(surface, visibility=0.75 * fade)

        # Right-side looming zombie illustration
        draw_zombie_silhouette_art(
            surface,
            center=(1085, 455),
            scale=1.50,
            anim_time=self.anim_time,
            accent=MENU_BLOOD_RED,
            eye_color=MENU_BLOOD_RED,
        )
        surface.blit(self._vignette, (0, 0))

        # Left-side Horror Title
        t1 = self._font_hero.render("You Have", True, MENU_OFF_WHITE)
        t2 = self._font_hero.render("Been Caught", True, MENU_BLOOD_RED)
        surface.blit(t1, (self.MARGIN, 152))
        surface.blit(t2, (self.MARGIN, 220))

        sub = self._font_sub.render(
            "The maze claimed another survivor. Study the hunt and try again.",
            True,
            _SLATE_MUTED,
        )
        surface.blit(sub, (self.MARGIN, 308))

        # Smoked-glass Run Summary
        summary = pygame.Rect(self.MARGIN, 378, 560, 224)
        panel = pygame.Surface((summary.width, summary.height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (*_GLASS_BG, int(210 * fade)), panel.get_rect(), border_radius=8)
        pygame.draw.rect(panel, (*_GLASS_BORDER, int(200 * fade)), panel.get_rect(), width=1, border_radius=8)
        pygame.draw.rect(panel, (*MENU_BLOOD_RED, int(215 * fade)), pygame.Rect(0, 18, 3, summary.height - 36), border_radius=2)
        surface.blit(panel, summary.topleft)

        cols = [
            ("Final Score", f"{ctx.run_state.score:06d}", MENU_OFF_WHITE),
            ("Crystals Collected", f"{ctx.run_state.total_crystals_collected}", MENU_AMBER_WARM),
            ("Sector Reached", f"Level {ctx.run_state.level} / 3", MENU_OFF_WHITE),
            ("Hunter AI", f"{ctx.run_state.algorithm}  ·  {ctx.run_state.difficulty.title()}", MENU_BLOOD_RED),
        ]
        for idx, (lbl, val, col) in enumerate(cols):
            bx = summary.x + 28 + (idx % 2) * 265
            by = summary.y + 28 + (idx // 2) * 90
            box = pygame.Rect(bx, by, 236, 72)
            pygame.draw.rect(surface, (18, 12, 15), box, border_radius=6)
            pygame.draw.rect(surface, (52, 26, 30), box, width=1, border_radius=6)
            surface.blit(self._font_label.render(lbl, True, _SLATE_MUTED), (bx + 14, by + 12))
            surface.blit(self._font_val.render(val, True, col), (bx + 14, by + 35))

        # Borderless bottom choices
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
