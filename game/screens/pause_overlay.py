"""Screen 5: Dark Smoked-Glass Pause Overlay keeping the live maze dimly visible."""

from typing import List, Optional, Tuple
import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH
from game.screens.base import BaseScreen, ScreenContext
from game.screens.gameplay import GameplayScreen
from game.screens.menu_scene import (
    MENU_AMBER_WARM,
    MENU_BLOOD_RED,
    MENU_DIM_TEXT,
    MENU_OFF_WHITE,
    _ease_out_cubic,
    _load_serif_font,
)

_GLASS_BG: Tuple[int, int, int] = (9, 13, 19)
_GLASS_BORDER: Tuple[int, int, int] = (40, 50, 66)
_SLATE_MUTED: Tuple[int, int, int] = (158, 164, 174)


class PauseOverlayScreen(BaseScreen):
    """Pause menu overlay rendered over the dimmed live GameplayScreen."""

    def __init__(self, gameplay_screen: GameplayScreen) -> None:
        self.gameplay_screen = gameplay_screen
        self.selected_idx: int = 0
        self.items: List[Tuple[str, str]] = [
            ("Resume", "GAMEPLAY"),
            ("Restart Mission", "START_NEW_RUN"),
            ("Settings", "SETTINGS_FROM_PAUSE"),
            ("Main Menu", "MAIN_MENU"),
        ]

        cx = SCREEN_WIDTH // 2
        self.desktop_card_rect = pygame.Rect(cx - 220, 224, 440, 420)
        self.mobile_card_rect = pygame.Rect(50, 260, 440, 430)
        self.card_rect = self.desktop_card_rect
        self._font_title = _load_serif_font(40, bold=True)
        self._font_sub = _load_serif_font(16, bold=False)
        self._font_item = _load_serif_font(25, bold=False)
        self._font_item_active = _load_serif_font(26, bold=True)
        self._font_micro = pygame.font.SysFont("segoeui", 13, bold=True)

        self._weights: List[float] = [1.0, 0.0, 0.0, 0.0]
        self._hit_rects: List[pygame.Rect] = self._build_hit_rects()

    def _build_hit_rects(self) -> List[pygame.Rect]:
        y0 = self.card_rect.y + 148
        return [
            pygame.Rect(self.card_rect.x + 56, y0 + i * 54 - 6, 328, 44)
            for i in range(len(self.items))
        ]

    def _sync_layout(self, ctx: ScreenContext) -> None:
        target = self.mobile_card_rect if ctx.is_mobile else self.desktop_card_rect
        if self.card_rect != target:
            self.card_rect = target
            self._hit_rects = self._build_hit_rects()

    def on_enter(self, ctx: ScreenContext) -> None:
        self._sync_layout(ctx)
        self.selected_idx = 0
        self._weights = [1.0, 0.0, 0.0, 0.0]

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        self._sync_layout(ctx)
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                ctx.sound.play("menu_move")
                return "GAMEPLAY"
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_idx = (self.selected_idx - 1) % len(self.items)
                ctx.sound.play("menu_move")
                return None
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_idx = (self.selected_idx + 1) % len(self.items)
                ctx.sound.play("menu_move")
                return None
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                ctx.sound.play("flashlight_click")
                return self.items[self.selected_idx][1]

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, rect in enumerate(self._hit_rects):
                if rect.collidepoint(event.pos):
                    self.selected_idx = idx
                    ctx.sound.play("flashlight_click")
                    return self.items[idx][1]
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self._sync_layout(ctx)
        for idx, rect in enumerate(self._hit_rects):
            if rect.collidepoint(mouse_pos) and idx != self.selected_idx:
                self.selected_idx = idx
                ctx.sound.play("menu_move")
                break

        rate = min(1.0, dt * 12.0)
        for i in range(len(self.items)):
            target = 1.0 if i == self.selected_idx else 0.0
            self._weights[i] += (target - self._weights[i]) * rate
        return None

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        self._sync_layout(ctx)
        self.gameplay_screen.draw(surface, ctx)

        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill((4, 6, 10, 195))
        surface.blit(dim, (0, 0))

        card = pygame.Surface((self.card_rect.width, self.card_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(card, (*_GLASS_BG, 238), card.get_rect(), border_radius=8)
        pygame.draw.rect(card, (*_GLASS_BORDER, 220), card.get_rect(), width=1, border_radius=8)
        pygame.draw.rect(card, (*MENU_BLOOD_RED, 215), pygame.Rect(0, 22, 3, self.card_rect.height - 44), border_radius=2)
        surface.blit(card, self.card_rect.topleft)

        title = self._font_title.render("Game Paused", True, MENU_OFF_WHITE)
        surface.blit(title, title.get_rect(center=(self.card_rect.centerx, self.card_rect.y + 66)))

        sub = self._font_sub.render("The undead still wait in the corridors.", True, _SLATE_MUTED)
        surface.blit(sub, sub.get_rect(center=(self.card_rect.centerx, self.card_rect.y + 104)))

        pygame.draw.line(
            surface,
            _GLASS_BORDER,
            (self.card_rect.x + 56, self.card_rect.y + 128),
            (self.card_rect.right - 56, self.card_rect.y + 128),
            1,
        )

        for i, (label, _) in enumerate(self.items):
            w = self._weights[i]
            shift_x = int(12.0 * _ease_out_cubic(w))
            r = int(MENU_DIM_TEXT[0] + (MENU_OFF_WHITE[0] - MENU_DIM_TEXT[0]) * w)
            g = int(MENU_DIM_TEXT[1] + (MENU_OFF_WHITE[1] - MENU_DIM_TEXT[1]) * w)
            b = int(MENU_DIM_TEXT[2] + (MENU_OFF_WHITE[2] - MENU_DIM_TEXT[2]) * w)

            font = self._font_item_active if w > 0.5 else self._font_item
            txt = font.render(label, True, (r, g, b))
            x = self.card_rect.x + 74 + shift_x
            y = self.card_rect.y + 148 + i * 54
            surface.blit(txt, (x, y))

            if w > 0.04:
                line_w = int(txt.get_width() * _ease_out_cubic(w))
                pygame.draw.line(
                    surface,
                    MENU_BLOOD_RED,
                    (x, y + txt.get_height() + 4),
                    (x + line_w, y + txt.get_height() + 4),
                    2,
                )

        foot = self._font_micro.render(
            f"Sector 0{ctx.run_state.level}  ·  {ctx.run_state.algorithm}  ·  {ctx.run_state.crystals_remaining} crystals remaining",
            True,
            MENU_AMBER_WARM,
        )
        surface.blit(foot, foot.get_rect(center=(self.card_rect.centerx, self.card_rect.bottom - 28)))
