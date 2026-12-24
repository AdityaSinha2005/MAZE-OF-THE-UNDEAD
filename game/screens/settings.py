"""Dark-Horror Settings Screen for audio, path overlay, torchlight mode, shake & scanlines."""

import math
from typing import List, Optional, Tuple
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
    MENU_AMBER_WARM,
    MENU_BG_BASE,
    MENU_BLOOD_RED,
    MENU_OFF_WHITE,
    _clamp,
    _ease_out_cubic,
    _load_serif_font,
)

_SLATE_MUTED: Tuple[int, int, int] = (192, 198, 208)
_GLASS_BG: Tuple[int, int, int] = (10, 14, 21)
_GLASS_BORDER: Tuple[int, int, int] = (48, 60, 78)


def _load_sans(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("segoeui", "arial", "calibri", "georgia"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("arial", size, bold=bold)


class SettingsScreen(BaseScreen):
    """Runtime settings accessible from Main Menu and Pause Overlay."""

    MARGIN: int = 52

    def __init__(self) -> None:
        self.return_screen: str = "MAIN_MENU"
        self.fade_time: float = 0.0
        self.selected_row: int = 0
        self.hovered_row: Optional[int] = None
        self.hover_back: bool = False

        self.fog = Fog(seed=43)
        self._font_title = _load_serif_font(48, bold=True)
        self._font_sub = _load_sans(17, bold=False)
        self._font_row = _load_sans(17, bold=True)
        self._font_desc = _load_sans(15, bold=False)
        self._font_toggle = _load_serif_font(20, bold=True)
        self._font_back = _load_serif_font(25, bold=True)
        self._font_micro = _load_sans(13, bold=True)

        self._backdrop = self._build_corridor_backdrop()
        self._vignette = self._build_vignette()

        self.panel_rect = pygame.Rect(SCREEN_WIDTH // 2 - 380, 172, 760, 490)
        self.row_rects: List[pygame.Rect] = [
            pygame.Rect(self.panel_rect.x + 28, self.panel_rect.y + 34 + i * 88, self.panel_rect.width - 56, 72)
            for i in range(5)
        ]
        self.back_rect = pygame.Rect(SCREEN_WIDTH // 2 - 120, 720, 240, 46)

        # Mobile 540x960 portrait layout state
        self._m_panel_rect = pygame.Rect(20, 118, 500, 610)
        self._m_row_rects: List[pygame.Rect] = [
            pygame.Rect(self._m_panel_rect.x + 16, self._m_panel_rect.y + 20 + i * 114, self._m_panel_rect.width - 32, 100)
            for i in range(5)
        ]
        self._m_action_bar = MobileActionBar([("BACK", "Save & Back")], font_size=19)
        self._m_action_bar.layout_row(y=780, margin_x=110, total_w=MOBILE_WIDTH, height=48, gap=0)
        self._m_backdrop: Optional[pygame.Surface] = None
        self._m_vignette: Optional[pygame.Surface] = None

    def on_enter(self, ctx: ScreenContext) -> None:
        self.fade_time = 0.0

    def _build_corridor_backdrop(self) -> pygame.Surface:
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        surf.fill(MENU_BG_BASE)
        vx, vy = 720, 380
        pygame.draw.polygon(surf, (5, 7, 12), [(0, 0), (SCREEN_WIDTH, 0), (vx + 70, vy - 60), (vx - 70, vy - 60)])
        pygame.draw.polygon(
            surf,
            (9, 13, 20),
            [(0, SCREEN_HEIGHT), (SCREEN_WIDTH, SCREEN_HEIGHT), (vx + 70, vy + 75), (vx - 70, vy + 75)],
        )
        pygame.draw.polygon(surf, (11, 16, 24), [(0, 0), (vx - 70, vy - 60), (vx - 70, vy + 75), (0, SCREEN_HEIGHT)])
        pygame.draw.polygon(
            surf,
            (11, 16, 24),
            [(SCREEN_WIDTH, 0), (vx + 70, vy - 60), (vx + 70, vy + 75), (SCREEN_WIDTH, SCREEN_HEIGHT)],
        )
        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((4, 6, 10, 162))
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

    def _toggle_index(self, idx: int, ctx: ScreenContext) -> None:
        s = ctx.settings
        if idx == 0:
            s.sound_enabled = not s.sound_enabled
            ctx.sound.set_enabled(s.sound_enabled)
        elif idx == 1:
            s.show_zombie_paths = not s.show_zombie_paths
        elif idx == 2:
            s.torchlight_mode = not s.torchlight_mode
        elif idx == 3:
            s.screen_shake = not s.screen_shake
        elif idx == 4:
            s.scanlines_enabled = not s.scanlines_enabled
        ctx.sound.play("flashlight_click")

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        rows = self._m_row_rects if ctx.is_mobile else self.row_rects
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, rect in enumerate(rows):
                if rect.collidepoint(event.pos):
                    self.selected_row = idx
                    self._toggle_index(idx, ctx)
                    return None
            if ctx.is_mobile:
                if self._m_action_bar.hit_test(event.pos) == "BACK":
                    ctx.sound.play("menu_move")
                    return self.return_screen
            elif self.back_rect.collidepoint(event.pos):
                ctx.sound.play("menu_move")
                return self.return_screen

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_row = (self.selected_row - 1) % 5
                ctx.sound.play("menu_move")
                return None
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_row = (self.selected_row + 1) % 5
                ctx.sound.play("menu_move")
                return None
            if event.key == pygame.K_SPACE:
                self._toggle_index(self.selected_row, ctx)
                return None
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                ctx.sound.play("menu_move")
                return self.return_screen
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.fade_time += dt
        self.fog.update(dt)

        rows = self._m_row_rects if ctx.is_mobile else self.row_rects
        prev_row = self.hovered_row
        self.hovered_row = None
        for idx, rect in enumerate(rows):
            if rect.collidepoint(mouse_pos):
                self.hovered_row = idx
                break
        if self.hovered_row is not None and self.hovered_row != prev_row:
            self.selected_row = self.hovered_row
            ctx.sound.play("menu_move")

        if ctx.is_mobile:
            if self._m_action_bar.handle_mouse_motion(mouse_pos):
                ctx.sound.play("menu_move")
        else:
            prev_back = self.hover_back
            self.hover_back = self.back_rect.collidepoint(mouse_pos)
            if self.hover_back and not prev_back:
                ctx.sound.play("menu_move")
        return None

    def _draw_mobile(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        if self._m_backdrop is None:
            self._m_backdrop = build_portrait_corridor()
            veil = pygame.Surface(self._m_backdrop.get_size(), pygame.SRCALPHA)
            veil.fill((4, 6, 10, 152))
            self._m_backdrop.blit(veil, (0, 0))
            self._m_vignette = build_portrait_vignette()

        surface.blit(self._m_backdrop, (0, 0))
        if self._m_vignette is not None:
            surface.blit(self._m_vignette, (0, 0))

        draw_mobile_header(surface, "Settings", "Audio, darkness atmosphere & overlays.", title_size=32, y_top=22)
        draw_smoked_panel(surface, self._m_panel_rect, border_color=_GLASS_BORDER, fill_alpha=212, radius=10)
        pygame.draw.rect(surface, MENU_BLOOD_RED, pygame.Rect(self._m_panel_rect.x, self._m_panel_rect.y + 18, 3, self._m_panel_rect.height - 36), border_radius=2)

        s = ctx.settings
        rows = [
            ("Synthesized Sound FX", "Horror audio & proximity heartbeat", s.sound_enabled),
            ("Zombie AI Path Overlay", "Show live BFS / DFS search paths", s.show_zombie_paths),
            ("Torchlight Darkness Mode", "Limit visibility to flashlight cone", s.torchlight_mode),
            ("Impact Screen Shake", "Camera jolt when caught by zombie", s.screen_shake),
            ("Retro Scanlines", "Subtle CRT overlay effect", s.scanlines_enabled),
        ]
        for idx, (rect, (title, desc, enabled)) in enumerate(zip(self._m_row_rects, rows)):
            hov = self.hovered_row == idx or self.selected_row == idx
            draw_smoked_panel(surface, rect, border_color=(76, 88, 108) if hov else _GLASS_BORDER, fill_alpha=220, radius=8)
            surface.blit(self._font_row.render(title, True, MENU_OFF_WHITE), (rect.x + 14, rect.y + 14))
            surface.blit(self._font_desc.render(desc, True, _SLATE_MUTED), (rect.x + 14, rect.y + 42))
            state_lbl = "Enabled" if enabled else "Disabled"
            st = self._font_toggle.render(state_lbl, True, MENU_AMBER_WARM if enabled else (126, 132, 144))
            surface.blit(st, (rect.right - st.get_width() - 16, rect.y + 28))
            if enabled:
                pygame.draw.line(surface, MENU_BLOOD_RED, (rect.right - st.get_width() - 16, rect.y + 54), (rect.right - 16, rect.y + 54), 2)

        self._m_action_bar.draw(surface, primary_id="BACK", accent=MENU_AMBER_WARM)

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        if ctx.is_mobile:
            self._draw_mobile(surface, ctx)
            return
        fade = _ease_out_cubic(_clamp(self.fade_time / 0.30))

        surface.fill(MENU_BG_BASE)
        surface.blit(self._backdrop, (0, 0))
        self.fog.draw(surface, visibility=0.70 * fade)
        surface.blit(self._vignette, (0, 0))

        # Centered Header
        t_main = self._font_title.render("Settings", True, MENU_OFF_WHITE)
        t_shad = self._font_title.render("Settings", True, (112, 18, 22))
        tx = self.panel_rect.x
        surface.blit(t_shad, (tx + 1, 52))
        surface.blit(t_main, (tx, 50))
        sub = self._font_sub.render("Configure audio, visual atmosphere, and gameplay overlays.", True, _SLATE_MUTED)
        surface.blit(sub, (tx, 114))

        # Smoked-glass Settings Container
        panel = pygame.Surface((self.panel_rect.width, self.panel_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (*_GLASS_BG, int(205 * fade)), panel.get_rect(), border_radius=8)
        pygame.draw.rect(panel, (*_GLASS_BORDER, int(190 * fade)), panel.get_rect(), width=1, border_radius=8)
        pygame.draw.rect(panel, (*MENU_BLOOD_RED, int(195 * fade)), pygame.Rect(0, 24, 3, self.panel_rect.height - 48), border_radius=2)
        surface.blit(panel, self.panel_rect.topleft)

        s = ctx.settings
        rows = [
            ("Synthesized Sound FX", "Procedural horror audio & proximity heartbeat", s.sound_enabled),
            ("Zombie AI Path Overlay", "Show live BFS / DFS path lines during gameplay", s.show_zombie_paths),
            ("Torchlight Darkness Mode", "Limit maze visibility to your flashlight cone (or press F)", s.torchlight_mode),
            ("Impact Screen Shake", "Brief camera jolt when caught by an undead hunter", s.screen_shake),
            ("Retro Scanlines", "Subtle CRT lines on overlay screens", s.scanlines_enabled),
        ]

        for idx, (rect, (title, desc, enabled)) in enumerate(zip(self.row_rects, rows)):
            is_hover = self.hovered_row == idx or self.selected_row == idx
            row_s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            bg = (16, 22, 32) if is_hover else (12, 17, 25)
            bd = (72, 84, 102) if is_hover else _GLASS_BORDER
            pygame.draw.rect(row_s, (*bg, 220), row_s.get_rect(), border_radius=6)
            pygame.draw.rect(row_s, (*bd, 200), row_s.get_rect(), width=1, border_radius=6)
            surface.blit(row_s, rect.topleft)

            surface.blit(self._font_row.render(title, True, MENU_OFF_WHITE), (rect.x + 20, rect.y + 13))
            surface.blit(self._font_desc.render(desc, True, _SLATE_MUTED), (rect.x + 20, rect.y + 39))

            state_lbl = "Enabled" if enabled else "Disabled"
            state_col = MENU_AMBER_WARM if enabled else (126, 132, 144)
            st = self._font_toggle.render(state_lbl, True, state_col)
            surface.blit(st, (rect.right - st.get_width() - 24, rect.y + 22))
            if enabled:
                pygame.draw.line(
                    surface,
                    MENU_BLOOD_RED,
                    (rect.right - st.get_width() - 24, rect.y + 49),
                    (rect.right - 24, rect.y + 49),
                    2,
                )

        # Borderless Save & Back link
        back_col = MENU_OFF_WHITE if self.hover_back else MENU_AMBER_WARM
        b_txt = self._font_back.render("Save & Back", True, back_col)
        b_rect = b_txt.get_rect(center=self.back_rect.center)
        surface.blit(b_txt, b_rect)
        pygame.draw.line(
            surface,
            MENU_BLOOD_RED if self.hover_back else MENU_AMBER_WARM,
            (b_rect.left, b_rect.bottom + 4),
            (b_rect.right, b_rect.bottom + 4),
            2,
        )

        hint = self._font_micro.render("Up / Down  Select   ·   Space / Click  Toggle   ·   Enter / Esc  Save & Back", True, (164, 172, 184))
        surface.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 56)))
