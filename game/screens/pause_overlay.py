"""Screen 5: Translucent Pause Menu Overlay keeping the live maze dimly visible."""

from typing import Optional
import pygame

from game.config import (
    BG_SECONDARY,
    BLOOD_RED,
    MUTED_GREY,
    NEON_GREEN,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TOXIC_PURPLE,
    WHITE,
)
from game.graphics.theme import NeonButton, draw_badge, draw_panel
from game.screens.base import BaseScreen, ScreenContext
from game.screens.gameplay import GameplayScreen


class PauseOverlayScreen(BaseScreen):
    """Pause menu overlay rendered over the dimmed live GameplayScreen."""

    def __init__(self, gameplay_screen: GameplayScreen) -> None:
        self.gameplay_screen = gameplay_screen
        cx = SCREEN_WIDTH // 2
        self.card_rect = pygame.Rect(cx - 250, 220, 500, 440)
        self.btn_resume = NeonButton(pygame.Rect(cx - 190, 344, 380, 54), "RESUME", accent=NEON_GREEN, filled=True)
        self.btn_restart = NeonButton(pygame.Rect(cx - 190, 412, 380, 50), "RESTART MISSION", accent=TOXIC_PURPLE)
        self.btn_settings = NeonButton(pygame.Rect(cx - 190, 476, 380, 50), "SETTINGS", accent=MUTED_GREY)
        self.btn_menu = NeonButton(pygame.Rect(cx - 190, 540, 380, 50), "MAIN MENU", accent=BLOOD_RED)
        self.buttons = [self.btn_resume, self.btn_restart, self.btn_settings, self.btn_menu]

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if self.btn_resume.is_clicked(event):
            ctx.sound.play("ui_click")
            return "GAMEPLAY"
        if self.btn_restart.is_clicked(event):
            ctx.sound.play("ui_click")
            return "START_NEW_RUN"
        if self.btn_settings.is_clicked(event):
            ctx.sound.play("ui_click")
            return "SETTINGS_FROM_PAUSE"
        if self.btn_menu.is_clicked(event):
            ctx.sound.play("ui_click")
            return "MAIN_MENU"

        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p):
            ctx.sound.play("ui_click")
            return "GAMEPLAY"
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        for btn in self.buttons:
            if btn.update(mouse_pos):
                ctx.sound.play("ui_hover")
        return None

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        # Render live dark maze beneath the overlay
        self.gameplay_screen.draw(surface, ctx)

        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((6, 9, 12, 188))
        surface.blit(dim, (0, 0))

        draw_panel(surface, self.card_rect, border_color=NEON_GREEN, bg_color=BG_SECONDARY, glow=True, border_width=2)
        badge = draw_badge(
            surface,
            (self.card_rect.centerx - 95, self.card_rect.y + 24),
            f"SECTOR 0{ctx.run_state.level} // PAUSED",
            fonts.micro,
            NEON_GREEN,
        )
        _ = badge

        title = fonts.h1.render("GAME PAUSED", True, WHITE)
        surface.blit(title, title.get_rect(center=(self.card_rect.centerx, self.card_rect.y + 88)))
        sub = fonts.small.render("The undead await in the dark. Catch your breath.", True, MUTED_GREY)
        surface.blit(sub, sub.get_rect(center=(self.card_rect.centerx, self.card_rect.y + 116)))

        for btn in self.buttons:
            btn.draw(surface, fonts)

        foot = fonts.micro.render(
            f"ACTIVE AI: {ctx.run_state.algorithm}  ·  CRYSTALS LEFT: {ctx.run_state.crystals_remaining}",
            True,
            MUTED_GREY,
        )
        surface.blit(foot, foot.get_rect(center=(self.card_rect.centerx, self.card_rect.bottom - 26)))
