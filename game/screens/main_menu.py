"""Screen 1: Cinematic Horror-Arcade Main Menu (matching Survival Protocol layout)."""

from typing import Optional
import pygame

from game.config import (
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
from game.graphics.sprites import draw_zombie_silhouette_art
from game.graphics.theme import FontBook, draw_glow_rect
from game.screens.base import BaseScreen, ScreenContext


class _MenuButton:
    """Clean rounded arcade button matching the Main Menu reference aesthetic."""

    def __init__(
        self,
        rect: pygame.Rect,
        text: str,
        border_color: tuple[int, int, int],
        text_color: tuple[int, int, int],
        bg_color: tuple[int, int, int],
        filled: bool = False,
        font_size: int = 18,
    ) -> None:
        self.rect = rect
        self.text = text
        self.border_color = border_color
        self.text_color = text_color
        self.bg_color = bg_color
        self.filled = filled
        self.font_size = font_size
        self.hovered = False

    def update(self, mouse_pos: tuple[int, int]) -> bool:
        was = self.hovered
        self.hovered = self.rect.collidepoint(mouse_pos)
        return self.hovered and not was

    def is_clicked(self, event: pygame.event.Event) -> bool:
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )

    def draw(self, surface: pygame.Surface, fonts: FontBook) -> None:
        font = fonts.h3 if self.font_size >= 18 else fonts.body_bold
        if self.filled:
            bg = (88, 255, 58) if self.hovered else self.bg_color
            draw_glow_rect(surface, self.rect, NEON_GREEN, radius=8, layers=2, max_alpha=58 if self.hovered else 36)
            pygame.draw.rect(surface, bg, self.rect, border_radius=8)
        else:
            bg = tuple(min(255, c + 12) for c in self.bg_color) if self.hovered else self.bg_color
            if self.hovered:
                draw_glow_rect(surface, self.rect, self.border_color, radius=8, layers=2, max_alpha=46)
            pygame.draw.rect(surface, bg, self.rect, border_radius=8)
            pygame.draw.rect(
                surface,
                WHITE if self.hovered else self.border_color,
                self.rect,
                width=2 if self.hovered else 1,
                border_radius=8,
            )

        lbl = font.render(self.text, True, self.text_color)
        surface.blit(lbl, lbl.get_rect(center=self.rect.center))


def _draw_scifi_title_text(
    surface: pygame.Surface,
    text: str,
    topleft: tuple[int, int],
    color: tuple[int, int, int],
    letter_h: int = 58,
    letter_w: int = 52,
    gap: int = 12,
    stroke: int = 8,
) -> int:
    """Draw wide, chamfered futuristic sci-fi display lettering at 2x supersampling."""
    glyph_strokes: dict[str, list[list[tuple[float, float]]]] = {
        "M": [[(0.0, 1.0), (0.0, 0.0), (0.5, 0.56), (1.0, 0.0), (1.0, 1.0)]],
        "A": [
            [(0.0, 1.0), (0.0, 0.24), (0.24, 0.0), (0.76, 0.0), (1.0, 0.24), (1.0, 1.0)],
            [(0.04, 0.62), (0.96, 0.62)],
        ],
        "Z": [[(0.04, 0.0), (0.96, 0.0), (0.04, 1.0), (0.96, 1.0)]],
        "E": [
            [(0.96, 0.0), (0.16, 0.0), (0.0, 0.18), (0.0, 0.82), (0.16, 1.0), (0.96, 1.0)],
            [(0.04, 0.5), (0.78, 0.5)],
        ],
        "O": [[(0.18, 0.0), (0.82, 0.0), (1.0, 0.2), (1.0, 0.8), (0.82, 1.0), (0.18, 1.0), (0.0, 0.8), (0.0, 0.2), (0.18, 0.0)]],
        "F": [
            [(0.96, 0.0), (0.16, 0.0), (0.0, 0.18), (0.0, 1.0)],
            [(0.04, 0.5), (0.78, 0.5)],
        ],
        "T": [[(0.0, 0.0), (1.0, 0.0)], [(0.5, 0.0), (0.5, 1.0)]],
        "H": [[(0.0, 0.0), (0.0, 1.0)], [(1.0, 0.0), (1.0, 1.0)], [(0.0, 0.5), (1.0, 0.5)]],
        "U": [[(0.0, 0.0), (0.0, 0.82), (0.18, 1.0), (0.82, 1.0), (1.0, 0.82), (1.0, 0.0)]],
        "N": [[(0.0, 1.0), (0.0, 0.0), (1.0, 1.0), (1.0, 0.0)]],
        "D": [[(0.0, 0.0), (0.78, 0.0), (1.0, 0.22), (1.0, 0.78), (0.78, 1.0), (0.0, 1.0), (0.0, 0.0)]],
    }

    scale = 2
    total_w = 0
    for ch in text:
        total_w += (int(letter_w * 0.58) if ch == " " else letter_w) + gap
    total_w = max(1, total_w - gap)

    pad = stroke * 2
    canvas = pygame.Surface(((total_w + pad * 2) * scale, (letter_h + pad * 2) * scale), pygame.SRCALPHA)

    cursor_x = pad
    for ch in text:
        if ch == " ":
            cursor_x += int(letter_w * 0.58) + gap
            continue
        strokes = glyph_strokes.get(ch, [])
        for polyline in strokes:
            pts = [
                (
                    int((cursor_x + px * letter_w) * scale),
                    int((pad + py * letter_h) * scale),
                )
                for px, py in polyline
            ]
            pygame.draw.lines(canvas, color, False, pts, stroke * scale)
            for pt in pts:
                pygame.draw.circle(canvas, color, pt, (stroke * scale) // 2)
        cursor_x += letter_w + gap

    smooth = pygame.transform.smoothscale(canvas, (total_w + pad * 2, letter_h + pad * 2))
    surface.blit(smooth, (topleft[0] - pad, topleft[1] - pad))
    return total_w


class MainMenuScreen(BaseScreen):
    """Cinematic main menu matching the Nightshift Games Survival Protocol design."""

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self._grid_bg: Optional[pygame.Surface] = None

        # Exact button geometry matching reference proportions (1440x900)
        self.btn_start = _MenuButton(
            pygame.Rect(88, 608, 280, 62),
            "START GAME",
            border_color=NEON_GREEN,
            text_color=BG_PRIMARY,
            bg_color=NEON_GREEN,
            filled=True,
        )
        self.btn_algo_lab = _MenuButton(
            pygame.Rect(386, 608, 280, 62),
            "ALGORITHM LAB",
            border_color=TOXIC_PURPLE,
            text_color=TOXIC_PURPLE,
            bg_color=(14, 15, 24),
        )
        self.btn_how_to_play = _MenuButton(
            pygame.Rect(88, 686, 180, 50),
            "HOW TO PLAY",
            border_color=(82, 98, 114),
            text_color=WHITE,
            bg_color=(14, 18, 23),
            font_size=16,
        )
        self.btn_settings = _MenuButton(
            pygame.Rect(284, 686, 174, 50),
            "SETTINGS",
            border_color=(82, 98, 114),
            text_color=WHITE,
            bg_color=(14, 18, 23),
            font_size=16,
        )
        self.btn_exit = _MenuButton(
            pygame.Rect(474, 686, 192, 50),
            "EXIT GAME",
            border_color=BLOOD_RED,
            text_color=BLOOD_RED,
            bg_color=(22, 13, 15),
            font_size=16,
        )
        self.buttons = [
            self.btn_start,
            self.btn_algo_lab,
            self.btn_how_to_play,
            self.btn_settings,
            self.btn_exit,
        ]

    def _ensure_bg(self) -> pygame.Surface:
        if self._grid_bg is not None:
            return self._grid_bg
        bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        bg.fill(BG_PRIMARY)

        # Ultra-subtle uniform grid matching the reference backdrop
        step = 36
        for x in range(0, SCREEN_WIDTH, step):
            pygame.draw.line(bg, (13, 18, 21), (x, 0), (x, SCREEN_HEIGHT), 1)
        for y in range(0, SCREEN_HEIGHT, step):
            pygame.draw.line(bg, (13, 18, 21), (0, y), (SCREEN_WIDTH, y), 1)

        # Outer arcade frame border
        frame = pygame.Rect(14, 14, SCREEN_WIDTH - 28, SCREEN_HEIGHT - 28)
        pygame.draw.rect(bg, (28, 42, 34), frame, width=1, border_radius=12)

        self._grid_bg = bg
        return bg

    def _draw_header(self, surface: pygame.Surface, fonts: FontBook) -> None:
        # Left [M] rounded icon
        emblem = pygame.Rect(40, 34, 42, 42)
        pygame.draw.rect(surface, (13, 30, 17), emblem, border_radius=7)
        pygame.draw.rect(surface, NEON_GREEN, emblem, width=1, border_radius=7)
        m_txt = fonts.h3.render("M", True, NEON_GREEN)
        surface.blit(m_txt, m_txt.get_rect(center=emblem.center))

        # Two-line header label
        surface.blit(fonts.micro.render("NIGHTSHIFT GAMES  /  SURVIVAL PROTOCOL", True, MUTED_GREY), (96, 37))
        surface.blit(fonts.micro.render("MAIN MENU", True, (186, 198, 210)), (96, 56))

        # Right build label + glowing green status dot
        right_lbl = fonts.micro.render("FIELD BUILD 0.9.4  ·  1P", True, (176, 188, 198))
        surface.blit(right_lbl, (SCREEN_WIDTH - right_lbl.get_width() - 68, 48))
        pygame.draw.circle(surface, NEON_GREEN, (SCREEN_WIDTH - 46, 54), 5)

        # Crisp green horizontal divider line under header
        pygame.draw.line(surface, (46, 186, 32), (34, 94), (SCREEN_WIDTH - 34, 94), 1)

    def _draw_right_maze_motifs(self, surface: pygame.Surface) -> None:
        """Draw the clean dark-green 3x3 L-shaped maze corner brackets behind the zombie."""
        ox, oy = 854, 188
        col_gap = 128
        row_gap = 128
        arm = 64
        line_col = (20, 42, 26)
        conn_col = (24, 52, 32)

        for r in range(3):
            for c in range(3):
                x = ox + c * col_gap
                y = oy + r * row_gap
                pygame.draw.line(surface, line_col, (x, y), (x + arm, y), 3)
                pygame.draw.line(surface, line_col, (x, y), (x, y + arm), 3)
                # Connecting horizontal ticks like reference
                if c in (0, 2) and r in (0, 1):
                    pygame.draw.line(surface, conn_col, (x + arm + 14, y + arm // 2), (x + arm + 52, y + arm // 2), 3)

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
        surface.blit(self._ensure_bg(), (0, 0))
        self._draw_header(surface, fonts)

        # Right side: subtle green maze corners + layered zombie artwork
        self._draw_right_maze_motifs(surface)
        draw_zombie_silhouette_art(
            surface,
            center=(1140, 488),
            scale=1.52,
            anim_time=self.anim_time,
            accent=NEON_GREEN,
            eye_color=NEON_GREEN,
        )
        sig = fonts.micro.render("UNDEAD SIGNATURE // NEAR", True, BLOOD_RED)
        surface.blit(sig, (SCREEN_WIDTH - sig.get_width() - 96, 774))

        # Left side: Sector pill badge
        pill = pygame.Rect(88, 204, 206, 28)
        pygame.draw.rect(surface, (28, 14, 16), pill, border_radius=6)
        pygame.draw.rect(surface, BLOOD_RED, pill, width=1, border_radius=6)
        pill_txt = fonts.micro.render("SECTOR 07  /  BREACH", True, BLOOD_RED)
        surface.blit(pill_txt, pill_txt.get_rect(center=pill.center))

        # Hero geometric sci-fi title
        _draw_scifi_title_text(
            surface,
            "MAZE OF",
            (88, 276),
            color=WHITE,
            letter_h=56,
            letter_w=54,
            gap=14,
            stroke=11,
        )
        title_w = _draw_scifi_title_text(
            surface,
            "THE UNDEAD",
            (88, 366),
            color=NEON_GREEN,
            letter_h=62,
            letter_w=52,
            gap=12,
            stroke=11,
        )

        # Iconic neon green underline bar beneath THE UNDEAD
        bar_w = min(500, title_w - 60)
        pygame.draw.rect(surface, NEON_GREEN, pygame.Rect(88, 456, bar_w, 4), border_radius=2)

        # Tagline & subcopy
        surface.blit(fonts.h3.render(GAME_SUBTITLE, True, WHITE), (88, 486))
        surface.blit(
            fonts.small.render("COLLECT THE CRYSTALS. OUTRUN WHAT FOLLOWS.", True, MUTED_GREY),
            (88, 522),
        )

        # Action buttons
        for btn in self.buttons:
            btn.draw(surface, fonts)

        # Clean bottom-left prompt line
        audio_state = "AUDIO ON" if ctx.settings.sound_enabled else "AUDIO MUTED"
        footer = fonts.micro.render(
            f"[ ENTER ] SELECT   [ ESC ] RETURN   //   {audio_state}",
            True,
            MUTED_GREY,
        )
        surface.blit(footer, (88, 796))
