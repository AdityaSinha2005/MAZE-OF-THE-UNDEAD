"""Screen 1: Cinematic Horror-Arcade Main Menu."""

from typing import Optional
import pygame

from game.config import (
    ALGO_BFS,
    BG_PRIMARY,
    BLOOD_RED,
    GAME_SUBTITLE,
    MUTED_GREY,
    NEON_GREEN,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TOXIC_PURPLE,
    WHITE,
)
from game.graphics.sprites import draw_maze_bg_backdrop, draw_zombie_silhouette_art
from game.graphics.theme import (
    NeonButton,
    draw_badge,
    draw_panel,
    draw_top_chrome,
)
from game.screens.base import BaseScreen, ScreenContext


class MainMenuScreen(BaseScreen):
    """Cinematic main menu with glowing title, maze backdrop, and zombie silhouette."""

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.btn_start = NeonButton(
            pygame.Rect(92, 430, 260, 56),
            "START GAME",
            accent=NEON_GREEN,
            filled=True,
        )
        self.btn_algo_lab = NeonButton(
            pygame.Rect(372, 430, 260, 56),
            "ALGORITHM LAB",
            accent=TOXIC_PURPLE,
        )
        self.btn_how_to_play = NeonButton(
            pygame.Rect(92, 508, 170, 48),
            "HOW TO PLAY",
            accent=NEON_GREEN,
        )
        self.btn_settings = NeonButton(
            pygame.Rect(276, 508, 170, 48),
            "SETTINGS",
            accent=MUTED_GREY,
        )
        self.btn_exit = NeonButton(
            pygame.Rect(460, 508, 172, 48),
            "EXIT GAME",
            accent=BLOOD_RED,
        )
        self.buttons = [
            self.btn_start,
            self.btn_algo_lab,
            self.btn_how_to_play,
            self.btn_settings,
            self.btn_exit,
        ]

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if self.btn_start.is_clicked(event):
            ctx.sound.play("ui_click")
            return "START_NEW_RUN"
        if self.btn_algo_lab.is_clicked(event):
            ctx.sound.play("ui_click")
            return "ALGORITHM_LAB"
        if self.btn_how_to_play.is_clicked(event):
            ctx.sound.play("ui_click")
            return "HOW_TO_PLAY"
        if self.btn_settings.is_clicked(event):
            ctx.sound.play("ui_click")
            return "SETTINGS_FROM_MENU"
        if self.btn_exit.is_clicked(event):
            ctx.sound.play("ui_click")
            return "QUIT"

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                ctx.sound.play("ui_click")
                return "START_NEW_RUN"
            if event.key == pygame.K_l:
                ctx.sound.play("ui_click")
                return "ALGORITHM_LAB"
            if event.key == pygame.K_v:
                ctx.sound.play("ui_click")
                return "VISUALIZER"
            if event.key == pygame.K_h:
                ctx.sound.play("ui_click")
                return "HOW_TO_PLAY"
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        for btn in self.buttons:
            if btn.update(mouse_pos):
                ctx.sound.play("ui_hover")
        return None

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        surface.fill(BG_PRIMARY)

        # Atmospheric maze grid backdrop
        draw_maze_bg_backdrop(
            surface,
            pygame.Rect(0, 44, SCREEN_WIDTH, SCREEN_HEIGHT - 84),
            self.anim_time,
            accent=NEON_GREEN,
        )
        draw_top_chrome(surface, fonts, "MAIN MENU", ctx.settings.sound_enabled)

        # Right-side horror showcase frame with zombie silhouette
        art_panel = pygame.Rect(730, 96, 630, 710)
        draw_panel(surface, art_panel, border_color=(28, 42, 34), bg_color=(10, 14, 17), alpha=210)

        # Faint wireframe maze inside right panel
        draw_maze_bg_backdrop(surface, art_panel.inflate(-24, -24), self.anim_time * 1.2, accent=NEON_GREEN)

        draw_zombie_silhouette_art(
            surface,
            center=(art_panel.centerx, art_panel.centery - 20),
            scale=1.55,
            anim_time=self.anim_time,
            accent=NEON_GREEN,
            eye_color=NEON_GREEN,
        )

        threat_txt = fonts.micro.render("UNDEAD SIGNATURE // NEARBY CORRIDOR", True, BLOOD_RED)
        surface.blit(threat_txt, (art_panel.right - threat_txt.get_width() - 22, art_panel.bottom - 30))

        # Left-side hero title & controls
        draw_badge(surface, (92, 132), "SECTOR 01 // BIO-CONTAINMENT BREACH", fonts.micro, BLOOD_RED)

        title_top = fonts.hero.render("MAZE OF", True, WHITE)
        title_bot = fonts.hero.render("THE UNDEAD", True, NEON_GREEN)
        surface.blit(title_top, (92, 186))
        surface.blit(title_bot, (92, 254))

        sub = fonts.h3.render(GAME_SUBTITLE, True, WHITE)
        surface.blit(sub, (92, 336))
        sub2 = fonts.body.render(
            "Collect every energy crystal. Outsmart BFS & DFS hunters. Escape alive.",
            True,
            MUTED_GREY,
        )
        surface.blit(sub2, (92, 372))

        for btn in self.buttons:
            btn.draw(surface, fonts)

        # Active mission config summary pill
        algo_col = NEON_GREEN if ctx.run_state.algorithm == ALGO_BFS else TOXIC_PURPLE
        cfg_panel = pygame.Rect(92, 588, 540, 68)
        draw_panel(surface, cfg_panel, border_color=(32, 46, 58), bg_color=(12, 17, 22), corner_cut=8)
        lbl = fonts.micro.render("ACTIVE MISSION CONFIGURATION", True, MUTED_GREY)
        val = fonts.mono_bold.render(
            f"HUNTER AI: {ctx.run_state.algorithm}   ·   DIFFICULTY: {ctx.run_state.difficulty}   ·   3 SECTORS",
            True,
            algo_col,
        )
        surface.blit(lbl, (cfg_panel.x + 18, cfg_panel.y + 12))
        surface.blit(val, (cfg_panel.x + 18, cfg_panel.y + 34))

        # Bottom keyboard hints bar
        pygame.draw.line(surface, (24, 34, 44), (0, SCREEN_HEIGHT - 44), (SCREEN_WIDTH, SCREEN_HEIGHT - 44), 1)
        hints = fonts.micro.render(
            "[ ENTER ] START GAME    [ L ] ALGORITHM LAB    [ V ] BFS vs DFS VISUALIZER    [ H ] HOW TO PLAY    [ ESC ] QUIT",
            True,
            MUTED_GREY,
        )
        surface.blit(hints, (92, SCREEN_HEIGHT - 28))
