"""Settings Screen for audio, pathfinding overlay, scanlines, and screen shake."""

from typing import Optional
import pygame

from game.config import (
    BG_PANEL,
    BG_PRIMARY,
    BG_SECONDARY,
    BORDER_DARK,
    MUTED_GREY,
    NEON_GREEN,
    SCREEN_WIDTH,
    WHITE,
)
from game.graphics.theme import NeonButton, draw_badge, draw_panel, draw_top_chrome
from game.screens.base import BaseScreen, ScreenContext


class SettingsScreen(BaseScreen):
    """Runtime toggles accessible from Main Menu and Pause Overlay."""

    def __init__(self) -> None:
        self.return_screen: str = "MAIN_MENU"
        cx = SCREEN_WIDTH // 2
        self.panel_rect = pygame.Rect(cx - 340, 140, 680, 560)

        self.btn_sound = NeonButton(pygame.Rect(cx + 100, 250, 190, 44), "ON", accent=NEON_GREEN)
        self.btn_paths = NeonButton(pygame.Rect(cx + 100, 330, 190, 44), "ON", accent=NEON_GREEN)
        self.btn_scanlines = NeonButton(pygame.Rect(cx + 100, 410, 190, 44), "ON", accent=NEON_GREEN)
        self.btn_shake = NeonButton(pygame.Rect(cx + 100, 490, 190, 44), "ON", accent=NEON_GREEN)
        self.btn_back = NeonButton(pygame.Rect(cx - 120, 610, 240, 52), "SAVE & BACK", accent=NEON_GREEN, filled=True)
        self.buttons = [self.btn_sound, self.btn_paths, self.btn_scanlines, self.btn_shake, self.btn_back]

    def on_enter(self, ctx: ScreenContext) -> None:
        self._sync_labels(ctx)

    def _sync_labels(self, ctx: ScreenContext) -> None:
        s = ctx.settings
        pairs = [
            (self.btn_sound, s.sound_enabled),
            (self.btn_paths, s.show_zombie_paths),
            (self.btn_scanlines, s.scanlines_enabled),
            (self.btn_shake, s.screen_shake),
        ]
        for btn, val in pairs:
            btn.text = "ENABLED" if val else "DISABLED"
            btn.accent = NEON_GREEN if val else MUTED_GREY
            btn.selected = val

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        s = ctx.settings
        if self.btn_sound.is_clicked(event):
            s.sound_enabled = not s.sound_enabled
            ctx.sound.set_enabled(s.sound_enabled)
            ctx.sound.play("ui_click")
            self._sync_labels(ctx)
        elif self.btn_paths.is_clicked(event):
            s.show_zombie_paths = not s.show_zombie_paths
            ctx.sound.play("ui_click")
            self._sync_labels(ctx)
        elif self.btn_scanlines.is_clicked(event):
            s.scanlines_enabled = not s.scanlines_enabled
            ctx.sound.play("ui_click")
            self._sync_labels(ctx)
        elif self.btn_shake.is_clicked(event):
            s.screen_shake = not s.screen_shake
            ctx.sound.play("ui_click")
            self._sync_labels(ctx)
        elif self.btn_back.is_clicked(event):
            ctx.sound.play("ui_click")
            return self.return_screen

        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            ctx.sound.play("ui_click")
            return self.return_screen
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        for btn in self.buttons:
            if btn.update(mouse_pos):
                ctx.sound.play("ui_hover")
        return None

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        surface.fill(BG_PRIMARY)
        draw_top_chrome(surface, fonts, "SYSTEM SETTINGS", ctx.settings.sound_enabled)

        draw_panel(surface, self.panel_rect, border_color=NEON_GREEN, bg_color=BG_SECONDARY, glow=True)
        draw_badge(surface, (self.panel_rect.x + 36, self.panel_rect.y + 28), "PROTOCOL CONFIGURATION", fonts.micro, NEON_GREEN)
        surface.blit(fonts.h1.render("SETTINGS", True, WHITE), (self.panel_rect.x + 36, self.panel_rect.y + 62))

        rows = [
            (250, "SYNTHESIZED SOUND FX", "Procedural retro horror audio generated in code"),
            (330, "ZOMBIE AI PATH OVERLAY", "Display live BFS/DFS path & visited cells during gameplay"),
            (410, "CRT ARCADE SCANLINES", "Subtle horizontal scanline atmosphere filter"),
            (490, "IMPACT SCREEN SHAKE", "Camera jolt when caught by an undead hunter"),
        ]
        for y, title, desc in rows:
            box = pygame.Rect(self.panel_rect.x + 36, y - 8, 440, 60)
            pygame.draw.rect(surface, BG_PANEL, box, border_radius=4)
            pygame.draw.rect(surface, BORDER_DARK, box, width=1, border_radius=4)
            surface.blit(fonts.mono_bold.render(title, True, WHITE), (box.x + 14, box.y + 10))
            surface.blit(fonts.small.render(desc, True, MUTED_GREY), (box.x + 14, box.y + 32))

        for btn in self.buttons:
            btn.draw(surface, fonts)
