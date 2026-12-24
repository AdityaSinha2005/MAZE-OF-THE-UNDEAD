"""Shared 540x960 portrait mobile UI primitives matching the dark horror theme."""

from __future__ import annotations

import math
import random
from typing import Callable, Dict, List, Optional, Sequence, Tuple
import pygame

from game.screens.menu_scene import (
    MENU_AMBER_CORE,
    MENU_AMBER_WARM,
    MENU_BG_BASE,
    MENU_BLOOD_RED,
    MENU_DIM_TEXT,
    MENU_OFF_WHITE,
    _load_serif_font,
)

MOBILE_WIDTH: int = 540
MOBILE_HEIGHT: int = 960


def build_portrait_corridor(w: int = MOBILE_WIDTH, h: int = MOBILE_HEIGHT) -> pygame.Surface:
    """Build a dark perspective corridor sized naturally for 540x960 portrait screens."""
    surf = pygame.Surface((w, h)).convert()
    surf.fill(MENU_BG_BASE)

    # Subtle vertical ambient depth gradient
    for y in range(0, h, 3):
        t = y / max(1, h - 1)
        shade = int(4 + 10 * math.sin(t * math.pi))
        pygame.draw.rect(surf, (shade, shade + 2, shade + 6), (0, y, w, 3))

    vx, vy = w // 2, int(h * 0.34)
    door_w, door_h = 56, 98
    door = pygame.Rect(vx - door_w // 2, vy - door_h // 2, door_w, door_h)

    # Perspective wall panels converging to the doorway
    wall_left = [(0, 0), (door.left, door.top), (door.left, door.bottom), (0, h)]
    wall_right = [(w, 0), (door.right, door.top), (door.right, door.bottom), (w, h)]
    pygame.draw.polygon(surf, (9, 12, 18), wall_left)
    pygame.draw.polygon(surf, (8, 11, 17), wall_right)

    # Ceiling and floor planes
    pygame.draw.polygon(surf, (6, 8, 13), [(0, 0), (w, 0), (door.right, door.top), (door.left, door.top)])
    pygame.draw.polygon(surf, (7, 10, 15), [(0, h), (door.left, door.bottom), (door.right, door.bottom), (w, h)])

    # Perspective ribs & stone courses
    for depth in (0.14, 0.28, 0.45, 0.66, 0.85):
        lx = int(door.left * depth)
        rx = int(w - (w - door.right) * depth)
        ty = int(door.top * depth)
        by = int(h - (h - door.bottom) * depth)
        col = (14 + int(8 * (1 - depth)), 18 + int(9 * (1 - depth)), 26 + int(10 * (1 - depth)))
        pygame.draw.line(surf, col, (lx, ty), (lx, by), 1)
        pygame.draw.line(surf, col, (rx, ty), (rx, by), 1)
        pygame.draw.line(surf, (12, 15, 22), (lx, by), (rx, by), 1)

    # Distant crooked ajar doorway light
    glow = pygame.Surface((220, 260), pygame.SRCALPHA)
    for r in range(105, 8, -7):
        alpha = int(18 * ((1.0 - r / 105.0) ** 2))
        pygame.draw.circle(glow, (*MENU_AMBER_WARM, alpha), (110, 130), r)
    surf.blit(glow, (vx - 110, vy - 130))

    pygame.draw.rect(surf, (4, 6, 10), door.inflate(8, 8))
    pygame.draw.rect(surf, (18, 14, 12), door)
    slit = [(door.right - 14, door.top + 3), (door.right - 2, door.top + 5), (door.right - 2, door.bottom - 3), (door.right - 18, door.bottom - 3)]
    pygame.draw.polygon(surf, (145, 98, 46), slit)

    # Subtle floor light spill
    spill = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(
        spill,
        (145, 95, 42, 18),
        [(door.right - 16, door.bottom), (door.right, door.bottom), (vx + 96, h), (vx - 40, h)],
    )
    surf.blit(spill, (0, 0))

    # Faint grain texture
    rng = random.Random(901)
    for _ in range(900):
        gx = rng.randint(0, w - 1)
        gy = rng.randint(0, h - 1)
        delta = rng.randint(5, 11)
        surf.set_at((gx, gy), (delta, delta + 2, delta + 5))

    return surf


def build_portrait_vignette(w: int = MOBILE_WIDTH, h: int = MOBILE_HEIGHT) -> pygame.Surface:
    """Create a dark soft radial vignette for 540x960 screens."""
    small_w, small_h = w // 6, h // 6
    vig = pygame.Surface((small_w, small_h), pygame.SRCALPHA)
    cx, cy = small_w * 0.5, small_h * 0.45
    for y in range(small_h):
        ny = (y - cy) / (small_h * 0.55)
        for x in range(small_w):
            nx = (x - cx) / (small_w * 0.52)
            d = math.sqrt(nx * nx + ny * ny)
            alpha = int(min(220, max(0, (d - 0.58) / 0.85) ** 1.45 * 220))
            if alpha > 0:
                vig.set_at((x, y), (3, 4, 7, alpha))
    return pygame.transform.smoothscale(vig, (w, h)).convert_alpha()


def draw_smoked_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    border_color: Tuple[int, int, int] = (40, 48, 62),
    fill_alpha: int = 212,
    radius: int = 10,
    glow_color: Optional[Tuple[int, int, int]] = None,
) -> None:
    """Render a smoked-glass dark horror panel with crisp border and optional outer glow."""
    if glow_color is not None:
        glow = pygame.Surface((rect.width + 16, rect.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*glow_color, 34), glow.get_rect(), border_radius=radius + 5)
        surface.blit(glow, (rect.x - 8, rect.y - 8))

    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, (10, 13, 20, fill_alpha), panel.get_rect(), border_radius=radius)
    # Subtle top edge shimmer
    pygame.draw.line(panel, (255, 255, 255, 16), (radius, 1), (rect.width - radius, 1), 1)
    surface.blit(panel, rect.topleft)
    pygame.draw.rect(surface, border_color, rect, width=1, border_radius=radius)


def draw_pill_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    font: pygame.font.Font,
    selected: bool = False,
    hovered: bool = False,
    accent: Tuple[int, int, int] = MENU_AMBER_WARM,
) -> None:
    """Render a touch-friendly compact smoked pill button."""
    if selected:
        border = accent
        text_col = accent
        glow = accent
        fill_alpha = 230
    elif hovered:
        border = (96, 108, 128)
        text_col = MENU_OFF_WHITE
        glow = None
        fill_alpha = 220
    else:
        border = (42, 50, 65)
        text_col = (165, 172, 184)
        glow = None
        fill_alpha = 198

    draw_smoked_panel(surface, rect, border_color=border, fill_alpha=fill_alpha, radius=8, glow_color=glow)
    txt = font.render(label, True, text_col)
    surface.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))


_FONT_CACHE: Dict[Tuple[str, int, bool], pygame.font.Font] = {}


def _cached_serif(size: int, bold: bool = True) -> pygame.font.Font:
    key = ("serif", size, bold)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = _load_serif_font(size, bold=bold)
    return _FONT_CACHE[key]


def _cached_sans(size: int, bold: bool = False) -> pygame.font.Font:
    key = ("sans", size, bold)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = pygame.font.SysFont("segoeui", size, bold=bold)
    return _FONT_CACHE[key]


def draw_mobile_header(
    surface: pygame.Surface,
    title_text: str,
    subtitle_text: str,
    title_size: int = 34,
    y_top: int = 24,
    margin_x: int = 24,
    accent_color: Tuple[int, int, int] = MENU_BLOOD_RED,
) -> int:
    """Draw a compact portrait serif header with crisp shadow and rule, returning bottom Y."""
    title_font = _cached_serif(title_size, bold=True)
    sub_font = _cached_sans(13, bold=False)

    # Crisp 1px crimson shadow (no soft alpha smudge)
    shadow_surf = title_font.render(title_text, True, (105, 18, 22))
    surface.blit(shadow_surf, (margin_x + 1, y_top + 2))

    title_surf = title_font.render(title_text, True, MENU_OFF_WHITE)
    surface.blit(title_surf, (margin_x, y_top))

    rule_y = y_top + title_surf.get_height() + 5
    pygame.draw.line(surface, accent_color, (margin_x, rule_y), (margin_x + 96, rule_y), 2)
    pygame.draw.line(surface, (48, 58, 76), (margin_x + 102, rule_y), (MOBILE_WIDTH - margin_x, rule_y), 1)

    sub_surf = sub_font.render(subtitle_text, True, (186, 193, 204))
    surface.blit(sub_surf, (margin_x, rule_y + 7))
    return rule_y + 7 + sub_surf.get_height()


class MobileActionBar:
    """Touch-friendly horizontal or wrapped action bar with red underline & smoked hover."""

    def __init__(self, items: Sequence[Tuple[str, str]], font_size: int = 19) -> None:
        self.items: List[Tuple[str, str]] = list(items)
        self.font = _load_serif_font(font_size, bold=True)
        self.selected_index: int = 0
        self.hovered_index: int = -1
        self.rects: List[pygame.Rect] = [pygame.Rect(0, 0, 0, 0) for _ in self.items]

    def layout_row(self, y: int, margin_x: int = 24, total_w: int = MOBILE_WIDTH, height: int = 42, gap: int = 10) -> None:
        n = len(self.items)
        if n == 0:
            return
        usable = total_w - 2 * margin_x - gap * (n - 1)
        btn_w = usable // n
        x = margin_x
        for i in range(n):
            self.rects[i] = pygame.Rect(x, y, btn_w, height)
            x += btn_w + gap

    def layout_grid(
        self,
        y: int,
        cols: int = 2,
        margin_x: int = 24,
        total_w: int = MOBILE_WIDTH,
        btn_h: int = 40,
        gap_x: int = 10,
        gap_y: int = 10,
    ) -> None:
        usable = total_w - 2 * margin_x - gap_x * (cols - 1)
        btn_w = usable // cols
        for i in range(len(self.items)):
            row = i // cols
            col = i % cols
            rx = margin_x + col * (btn_w + gap_x)
            ry = y + row * (btn_h + gap_y)
            self.rects[i] = pygame.Rect(rx, ry, btn_w, btn_h)

    def handle_mouse_motion(self, pos: Tuple[int, int]) -> bool:
        self.hovered_index = -1
        for i, rect in enumerate(self.rects):
            if rect.collidepoint(pos):
                self.hovered_index = i
                if self.selected_index != i:
                    self.selected_index = i
                    return True
                return False
        return False

    def hit_test(self, pos: Tuple[int, int]) -> Optional[str]:
        for i, (action_id, _) in enumerate(self.items):
            if self.rects[i].collidepoint(pos):
                self.selected_index = i
                return action_id
        return None

    def draw(
        self,
        surface: pygame.Surface,
        primary_id: Optional[str] = None,
        accent: Tuple[int, int, int] = MENU_AMBER_WARM,
    ) -> None:
        for i, (action_id, label) in enumerate(self.items):
            rect = self.rects[i]
            is_sel = i == self.selected_index or i == self.hovered_index
            is_primary = primary_id is not None and action_id == primary_id
            if is_primary:
                border = accent if is_sel else (120, 82, 38)
                glow = accent if is_sel else None
                text_col = MENU_AMBER_CORE if is_sel else MENU_AMBER_WARM
            else:
                border = MENU_BLOOD_RED if is_sel else (52, 62, 78)
                glow = None
                text_col = MENU_OFF_WHITE if is_sel else (182, 190, 204)
            draw_smoked_panel(surface, rect, border_color=border, fill_alpha=215, radius=8, glow_color=glow)
            txt = self.font.render(label, True, text_col)
            surface.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))
            if is_sel and not is_primary:
                pygame.draw.line(surface, MENU_BLOOD_RED, (rect.x + 14, rect.bottom - 4), (rect.right - 14, rect.bottom - 4), 2)


class TouchDPad:
    """Responsive horror touch D-pad for mobile gameplay (supports tap and press-and-hold)."""

    DIRS: Dict[str, Tuple[int, int]] = {
        "UP": (0, -1),
        "DOWN": (0, 1),
        "LEFT": (-1, 0),
        "RIGHT": (1, 0),
    }

    def __init__(self, center_x: int = 122, center_y: int = 842, btn_size: int = 50, gap: int = 8) -> None:
        step = btn_size + gap
        half = btn_size // 2
        self.rects: Dict[str, pygame.Rect] = {
            "UP": pygame.Rect(center_x - half, center_y - half - step, btn_size, btn_size),
            "DOWN": pygame.Rect(center_x - half, center_y - half + step, btn_size, btn_size),
            "LEFT": pygame.Rect(center_x - half - step, center_y - half, btn_size, btn_size),
            "RIGHT": pygame.Rect(center_x - half + step, center_y - half, btn_size, btn_size),
        }
        self.active_key: Optional[str] = None
        self.font = pygame.font.SysFont("segoeui", 20, bold=True)
        self.glyphs = {"UP": "▲", "DOWN": "▼", "LEFT": "◄", "RIGHT": "►"}

    def direction_for_pos(self, pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        for key, rect in self.rects.items():
            if rect.inflate(8, 8).collidepoint(pos):
                self.active_key = key
                return self.DIRS[key]
        return None

    def update_held(self, pos: Tuple[int, int], mouse_down: bool) -> Optional[Tuple[int, int]]:
        if not mouse_down:
            self.active_key = None
            return None
        return self.direction_for_pos(pos)

    def draw(self, surface: pygame.Surface, accent: Tuple[int, int, int] = MENU_AMBER_WARM) -> None:
        # Subtle cross base disc behind D-pad
        cx = self.rects["UP"].centerx
        cy = self.rects["LEFT"].centery
        base = pygame.Surface((188, 188), pygame.SRCALPHA)
        pygame.draw.circle(base, (8, 11, 17, 150), (94, 94), 88)
        pygame.draw.circle(base, (38, 46, 62, 120), (94, 94), 88, width=1)
        surface.blit(base, (cx - 94, cy - 94))

        for key, rect in self.rects.items():
            active = self.active_key == key
            border = accent if active else (58, 68, 86)
            glow = accent if active else None
            draw_smoked_panel(surface, rect, border_color=border, fill_alpha=225 if active else 205, radius=10, glow_color=glow)
            col = MENU_AMBER_CORE if active else (210, 214, 222)
            glyph = self.font.render(self.glyphs[key], True, col)
            surface.blit(glyph, (rect.centerx - glyph.get_width() // 2, rect.centery - glyph.get_height() // 2 - 1))
