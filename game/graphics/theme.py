"""Reusable indie-horror arcade UI components, typography, and theme helpers."""

from typing import Optional, Tuple
import pygame

from game.config import (
    BG_CARD_HOVER,
    BG_PANEL,
    BG_PRIMARY,
    BG_SECONDARY,
    BORDER_DARK,
    BUILD_TAG,
    MUTED_GREY,
    NEON_GREEN,
    SCREEN_WIDTH,
    WHITE,
)


class FontBook:
    """Centralized typography scale for crisp 1440x900 arcade rendering."""

    def __init__(self) -> None:
        self.hero = self._load(["bahnschrift", "impact", "arialblack", "consolas"], 64, bold=True)
        self.h1 = self._load(["bahnschrift", "segoeui", "arial", "consolas"], 42, bold=True)
        self.h2 = self._load(["bahnschrift", "segoeui", "arial", "consolas"], 26, bold=True)
        self.h3 = self._load(["bahnschrift", "segoeui", "consolas"], 19, bold=True)
        self.body = self._load(["segoeui", "arial", "calibri"], 16, bold=False)
        self.body_bold = self._load(["segoeui", "arial", "calibri"], 16, bold=True)
        self.mono = self._load(["consolas", "lucidaconsole", "couriernew"], 15, bold=False)
        self.mono_bold = self._load(["consolas", "lucidaconsole", "couriernew"], 16, bold=True)
        self.mono_lg = self._load(["consolas", "lucidaconsole", "couriernew"], 24, bold=True)
        self.small = self._load(["consolas", "segoeui", "arial"], 13, bold=False)
        self.micro = self._load(["consolas", "arial"], 11, bold=True)

    @staticmethod
    def _load(candidates: list[str], size: int, bold: bool = False) -> pygame.font.Font:
        for name in candidates:
            path = pygame.font.match_font(name, bold=bold)
            if path:
                return pygame.font.Font(path, size)
        return pygame.font.SysFont("arial", size, bold=bold)


def draw_glow_rect(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: Tuple[int, int, int],
    radius: int = 4,
    layers: int = 3,
    max_alpha: int = 55,
) -> None:
    """Draw a soft multi-layered neon outer glow around `rect`."""
    pad = layers * 4
    glow_surf = pygame.Surface((rect.width + pad * 2, rect.height + pad * 2), pygame.SRCALPHA)
    for i in range(layers, 0, -1):
        expand = i * 3
        alpha = max(8, int(max_alpha * (1.0 - (i - 1) / layers) * 0.65))
        r = pygame.Rect(
            pad - expand,
            pad - expand,
            rect.width + expand * 2,
            rect.height + expand * 2,
        )
        pygame.draw.rect(glow_surf, (*color, alpha), r, width=2, border_radius=radius + expand)
    surface.blit(glow_surf, (rect.x - pad, rect.y - pad))


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    border_color: Tuple[int, int, int] = BORDER_DARK,
    bg_color: Tuple[int, int, int] = BG_SECONDARY,
    corner_cut: int = 10,
    glow: bool = False,
    border_width: int = 1,
    alpha: int = 245,
) -> None:
    """Draw a sleek chamfered sci-fi horror panel with crisp border accents."""
    if glow:
        draw_glow_rect(surface, rect, border_color, radius=2, layers=2, max_alpha=48)

    pts = [
        (rect.left + corner_cut, rect.top),
        (rect.right - corner_cut, rect.top),
        (rect.right, rect.top + corner_cut),
        (rect.right, rect.bottom - corner_cut),
        (rect.right - corner_cut, rect.bottom),
        (rect.left + corner_cut, rect.bottom),
        (rect.left, rect.bottom - corner_cut),
        (rect.left, rect.top + corner_cut),
    ]
    panel_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    local_pts = [(x - rect.left, y - rect.top) for x, y in pts]
    pygame.draw.polygon(panel_surf, (*bg_color, alpha), local_pts)
    surface.blit(panel_surf, rect.topleft)

    pygame.draw.polygon(surface, border_color, pts, width=border_width)

    # Subtle top-left corner accent bracket
    b = min(14, corner_cut + 8)
    pygame.draw.line(
        surface, border_color, (rect.left + corner_cut, rect.top + 1), (rect.left + b + 12, rect.top + 1), 2
    )


def draw_badge(
    surface: pygame.Surface,
    pos: Tuple[int, int],
    text: str,
    font: pygame.font.Font,
    color: Tuple[int, int, int] = NEON_GREEN,
    bg_color: Tuple[int, int, int] = BG_PANEL,
) -> pygame.Rect:
    """Draw a compact tactical tag badge (e.g., 'SECTOR 01 // BREACH')."""
    label = font.render(text, True, color)
    rect = pygame.Rect(pos[0], pos[1], label.get_width() + 20, label.get_height() + 10)
    pygame.draw.rect(surface, bg_color, rect, border_radius=3)
    pygame.draw.rect(surface, color, rect, width=1, border_radius=3)
    surface.blit(label, (rect.x + 10, rect.y + 5))
    return rect


def draw_top_chrome(
    surface: pygame.Surface,
    fonts: FontBook,
    section_label: str,
    sound_enabled: bool = True,
) -> None:
    """Draw the consistent top arcade header bar across screens."""
    bar_rect = pygame.Rect(0, 0, SCREEN_WIDTH, 44)
    pygame.draw.rect(surface, (10, 14, 18), bar_rect)
    pygame.draw.line(surface, BORDER_DARK, (0, 44), (SCREEN_WIDTH, 44), 1)

    # Left 'M' emblem box
    emblem = pygame.Rect(24, 9, 26, 26)
    pygame.draw.rect(surface, (14, 34, 18), emblem, border_radius=3)
    pygame.draw.rect(surface, NEON_GREEN, emblem, width=1, border_radius=3)
    m_txt = fonts.mono_bold.render("M", True, NEON_GREEN)
    surface.blit(m_txt, m_txt.get_rect(center=emblem.center))

    title_txt = fonts.micro.render(f"{BUILD_TAG}  //  {section_label}", True, MUTED_GREY)
    surface.blit(title_txt, (62, 16))

    audio_str = "AUDIO: ON" if sound_enabled else "AUDIO: MUTED"
    audio_col = NEON_GREEN if sound_enabled else MUTED_GREY
    right_txt = fonts.micro.render(f"1440x900  ·  {audio_str}", True, audio_col)
    surface.blit(right_txt, (SCREEN_WIDTH - right_txt.get_width() - 28, 16))


class ScanlineOverlay:
    """Cached subtle CRT scanline overlay for horror arcade atmosphere."""

    def __init__(self, width: int, height: int) -> None:
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA)
        for y in range(0, height, 4):
            pygame.draw.line(self.surface, (0, 0, 0, 28), (0, y), (width, y))

    def draw(self, target: pygame.Surface) -> None:
        target.blit(self.surface, (0, 0))


class NeonButton:
    """Interactive reusable arcade button with hover, active, and glow states."""

    def __init__(
        self,
        rect: pygame.Rect,
        text: str,
        accent: Tuple[int, int, int] = NEON_GREEN,
        filled: bool = False,
        font: Optional[pygame.font.Font] = None,
        subtext: str = "",
    ) -> None:
        self.rect = rect
        self.text = text
        self.accent = accent
        self.filled = filled
        self.font = font
        self.subtext = subtext
        self.hovered: bool = False
        self.selected: bool = False
        self.enabled: bool = True

    def update(self, mouse_pos: Tuple[int, int]) -> bool:
        """Update hover state; returns True on the frame hover begins."""
        was_hovered = self.hovered
        self.hovered = self.enabled and self.rect.collidepoint(mouse_pos)
        return self.hovered and not was_hovered

    def is_clicked(self, event: pygame.event.Event) -> bool:
        """Return True if a left mouse click lands inside this enabled button."""
        if not self.enabled:
            return False
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )

    def draw(self, surface: pygame.Surface, fonts: FontBook) -> None:
        font = self.font or fonts.h3
        is_lit = self.hovered or self.selected

        if not self.enabled:
            bg = BG_PANEL
            border = BORDER_DARK
            fg = MUTED_GREY
        elif self.filled:
            bg = self.accent if not self.hovered else tuple(min(255, c + 25) for c in self.accent)
            border = WHITE if self.hovered else self.accent
            fg = BG_PRIMARY
        else:
            bg = BG_CARD_HOVER if is_lit else BG_SECONDARY
            border = self.accent if is_lit else BORDER_DARK
            fg = WHITE if is_lit else WHITE

        if is_lit and self.enabled:
            draw_glow_rect(surface, self.rect, self.accent, radius=4, layers=2, max_alpha=65)

        pygame.draw.rect(surface, bg, self.rect, border_radius=4)
        pygame.draw.rect(surface, border, self.rect, width=2 if is_lit or self.filled else 1, border_radius=4)

        # Left accent indicator strip on outline buttons
        if not self.filled:
            bar_col = self.accent if is_lit else tuple(max(20, c // 2) for c in self.accent)
            pygame.draw.rect(
                surface,
                bar_col,
                pygame.Rect(self.rect.x + 2, self.rect.y + 6, 3, self.rect.height - 12),
                border_radius=2,
            )

        label = font.render(self.text, True, fg)
        if self.subtext:
            sub = fonts.micro.render(self.subtext, True, BG_PRIMARY if self.filled else MUTED_GREY)
            surface.blit(label, label.get_rect(center=(self.rect.centerx, self.rect.centery - 7)))
            surface.blit(sub, sub.get_rect(center=(self.rect.centerx, self.rect.centery + 12)))
        else:
            surface.blit(label, label.get_rect(center=self.rect.center))
