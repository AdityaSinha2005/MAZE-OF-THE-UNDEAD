"""Screen 6: Dramatic Horror-Themed Game Over Screen."""

from typing import Optional
import pygame

from game.config import (
    BG_PANEL,
    BG_PRIMARY,
    BG_SECONDARY,
    BLOOD_RED,
    BORDER_DARK,
    CRYSTAL_CYAN,
    MUTED_GREY,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
)
from game.graphics.sprites import draw_maze_bg_backdrop, draw_zombie_silhouette_art
from game.graphics.theme import NeonButton, draw_badge, draw_panel, draw_top_chrome
from game.screens.base import BaseScreen, ScreenContext


class GameOverScreen(BaseScreen):
    """Displayed when the survivor loses all lives to the undead."""

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.btn_restart = NeonButton(
            pygame.Rect(110, 650, 260, 56),
            "RESTART MISSION",
            accent=BLOOD_RED,
            filled=True,
        )
        self.btn_menu = NeonButton(
            pygame.Rect(390, 650, 270, 56),
            "RETURN TO MAIN MENU",
            accent=MUTED_GREY,
        )

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if self.btn_restart.is_clicked(event):
            ctx.sound.play("ui_click")
            return "START_NEW_RUN"
        if self.btn_menu.is_clicked(event):
            ctx.sound.play("ui_click")
            return "MAIN_MENU"
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                return "START_NEW_RUN"
            if event.key == pygame.K_ESCAPE:
                return "MAIN_MENU"
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        if self.btn_restart.update(mouse_pos) or self.btn_menu.update(mouse_pos):
            ctx.sound.play("ui_hover")
        return None

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        surface.fill((12, 6, 8))
        draw_maze_bg_backdrop(surface, pygame.Rect(0, 44, SCREEN_WIDTH, SCREEN_HEIGHT - 88), self.anim_time, accent=BLOOD_RED)
        draw_top_chrome(surface, fonts, "SIGNAL LOST // GAME OVER", ctx.settings.sound_enabled)

        # Right horror zombie silhouette showcase
        art_box = pygame.Rect(780, 110, 560, 660)
        draw_panel(surface, art_box, border_color=BLOOD_RED, bg_color=(18, 9, 11), glow=True)
        draw_zombie_silhouette_art(
            surface,
            center=(art_box.centerx, art_box.centery - 20),
            scale=1.65,
            anim_time=self.anim_time,
            accent=BLOOD_RED,
            eye_color=BLOOD_RED,
        )
        sig = fonts.micro.render("BIO-SIGNAL // TERMINATED", True, BLOOD_RED)
        surface.blit(sig, sig.get_rect(center=(art_box.centerx, art_box.bottom - 34)))

        # Left summary & actions
        draw_badge(surface, (110, 140), "VITALS // CRITICAL FAILURE", fonts.micro, BLOOD_RED)
        surface.blit(fonts.hero.render("YOU HAVE", True, WHITE), (110, 194))
        surface.blit(fonts.hero.render("BEEN CAUGHT", True, BLOOD_RED), (110, 260))
        surface.blit(
            fonts.body.render("The maze claimed another survivor. Analyze the hunter's path and try again.", True, MUTED_GREY),
            (110, 344),
        )

        # Run summary panel
        summary = pygame.Rect(110, 408, 550, 200)
        draw_panel(surface, summary, border_color=BLOOD_RED, bg_color=BG_SECONDARY)
        surface.blit(fonts.micro.render("MISSION FAILURE REPORT", True, BLOOD_RED), (136, 430))

        cols = [
            ("FINAL SCORE", f"{ctx.run_state.score:06d}", WHITE),
            ("TOTAL CRYSTALS COLLECTED", f"{ctx.run_state.total_crystals_collected}", CRYSTAL_CYAN),
            ("SECTOR REACHED", f"LEVEL {ctx.run_state.level} / 3", WHITE),
            ("ZOMBIE PATHFINDING", f"{ctx.run_state.algorithm} · {ctx.run_state.difficulty}", BLOOD_RED),
        ]
        for idx, (lbl, val, col) in enumerate(cols):
            bx = 136 + (idx % 2) * 265
            by = 474 + (idx // 2) * 64
            box = pygame.Rect(bx, by, 240, 52)
            pygame.draw.rect(surface, BG_PANEL, box, border_radius=4)
            pygame.draw.rect(surface, BORDER_DARK, box, width=1, border_radius=4)
            surface.blit(fonts.micro.render(lbl, True, MUTED_GREY), (bx + 12, by + 6))
            surface.blit(fonts.mono_bold.render(val, True, col), (bx + 12, by + 26))

        self.btn_restart.draw(surface, fonts)
        self.btn_menu.draw(surface, fonts)
