"""Screen 7: Glowing Neon-Green Victory Screen."""

import math
from typing import Optional
import pygame

from game.config import (
    BG_PANEL,
    BG_PRIMARY,
    BG_SECONDARY,
    BORDER_DARK,
    CRYSTAL_CYAN,
    MUTED_GREY,
    NEON_GREEN,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
)
from game.graphics.theme import NeonButton, draw_badge, draw_panel, draw_top_chrome
from game.screens.base import BaseScreen, ScreenContext


class VictoryScreen(BaseScreen):
    """Displayed upon clearing Level 3 and escaping the maze."""

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.btn_restart = NeonButton(
            pygame.Rect(110, 650, 240, 56),
            "RESTART",
            accent=NEON_GREEN,
            filled=True,
        )
        self.btn_menu = NeonButton(
            pygame.Rect(370, 650, 260, 56),
            "MAIN MENU",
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

    def _draw_safe_zone_portal(self, surface: pygame.Surface, rect: pygame.Rect, fonts) -> None:
        draw_panel(surface, rect, border_color=NEON_GREEN, bg_color=(10, 20, 14), glow=True)
        cx, cy = rect.center
        pulse = 0.5 + 0.5 * math.sin(self.anim_time * 3.0)

        # Glowing circular radar aura
        aura = pygame.Surface((420, 420), pygame.SRCALPHA)
        pygame.draw.circle(aura, (*NEON_GREEN, int(22 + 18 * pulse)), (210, 210), 190)
        pygame.draw.circle(aura, (*NEON_GREEN, 55), (210, 210), 140, width=2)
        surface.blit(aura, (cx - 210, cy - 230))

        # Stylized open exit blast gate
        gate = pygame.Rect(cx - 110, cy - 170, 220, 280)
        pygame.draw.rect(surface, (12, 26, 17), gate, border_radius=8)
        pygame.draw.rect(surface, NEON_GREEN, gate, width=3, border_radius=8)
        for i in range(1, 5):
            bx = gate.x + i * 44
            pygame.draw.line(surface, (28, 92, 42), (bx, gate.y + 18), (bx, gate.bottom - 18), 2)

        pygame.draw.rect(surface, NEON_GREEN, pygame.Rect(cx - 125, gate.bottom + 8, 250, 10), border_radius=3)
        tag = fonts.micro.render("EXIT // SAFE ZONE BREACHED", True, NEON_GREEN)
        surface.blit(tag, tag.get_rect(center=(cx, rect.bottom - 42)))

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        surface.fill(BG_PRIMARY)
        draw_top_chrome(surface, fonts, "RUN COMPLETE // VICTORY", ctx.settings.sound_enabled)

        self._draw_safe_zone_portal(surface, pygame.Rect(790, 110, 540, 660), fonts)

        draw_badge(surface, (110, 140), "EXIT GATE // BREACHED", fonts.micro, NEON_GREEN)
        surface.blit(fonts.hero.render("MAZE ESCAPED!", True, NEON_GREEN), (110, 194))
        surface.blit(fonts.h1.render("YOU SURVIVED THE UNDEAD", True, WHITE), (110, 276))
        surface.blit(
            fonts.body.render("All 3 quarantine sectors cleared. The undead pathfinders are behind you.", True, MUTED_GREY),
            (110, 336),
        )

        # Run summary
        summary = pygame.Rect(110, 408, 560, 200)
        draw_panel(surface, summary, border_color=NEON_GREEN, bg_color=BG_SECONDARY)
        surface.blit(fonts.micro.render("SURVIVAL TELEMETRY SUMMARY", True, NEON_GREEN), (136, 430))

        mins = int(ctx.run_state.elapsed_time_sec) // 60
        secs = int(ctx.run_state.elapsed_time_sec) % 60
        cols = [
            ("FINAL SCORE", f"{ctx.run_state.score:06d}", NEON_GREEN),
            ("COMPLETION TIME", f"{mins:02d}:{secs:02d}", WHITE),
            ("CRYSTALS COLLECTED", f"{ctx.run_state.total_crystals_collected}", CRYSTAL_CYAN),
            ("PATHFINDER DEFEATED", f"{ctx.run_state.algorithm} · {ctx.run_state.difficulty}", WHITE),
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
