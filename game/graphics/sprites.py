"""100% code-drawn pixel-art sprites, maze artwork, and horror silhouettes."""

import math
from typing import Tuple
import pygame

from game.config import (
    ALGO_BFS,
    BG_PRIMARY,
    BLOOD_RED,
    CRYSTAL_CYAN,
    EXIT_LOCKED,
    EXIT_UNLOCKED,
    MUTED_GREY,
    NEON_GREEN,
    SURVIVOR_GLOW,
    SURVIVOR_YELLOW,
    TOXIC_PURPLE,
    WHITE,
)


def draw_survivor(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    tile_size: int,
    facing: Tuple[int, int],
    anim_time: float,
    invuln_timer: float = 0.0,
) -> None:
    """Draw the yellow pixel-art survivor with glowing visor and bobbing stride."""
    # Blink during invulnerability frames
    if invuln_timer > 0.0 and int(anim_time * 14) % 2 == 0:
        return

    bob = math.sin(anim_time * 10.0) * max(1.0, tile_size * 0.04)
    radius = max(7, int(tile_size * 0.34))
    ix, iy = int(cx), int(cy + bob)

    # Ambient survivor aura
    aura = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
    pygame.draw.circle(aura, (*SURVIVOR_YELLOW, 38), (radius * 2, radius * 2), int(radius * 1.65))
    surface.blit(aura, (ix - radius * 2, iy - radius * 2))

    # Pixel-art jacket & helmet silhouette
    u = max(2, radius // 4)
    # Body
    pygame.draw.rect(
        surface,
        (202, 138, 4),
        pygame.Rect(ix - u * 2, iy + u // 2, u * 4, u * 3),
        border_radius=2,
    )
    # Head / Helmet
    pygame.draw.rect(
        surface,
        SURVIVOR_YELLOW,
        pygame.Rect(ix - u * 3, iy - u * 3, u * 6, u * 5),
        border_radius=3,
    )
    pygame.draw.rect(
        surface,
        SURVIVOR_GLOW,
        pygame.Rect(ix - u * 3, iy - u * 3, u * 6, u * 5),
        width=1,
        border_radius=3,
    )

    # Directional tactical visor
    fx, fy = facing
    vx = ix + fx * u
    vy = iy - u + fy * u
    visor = pygame.Rect(vx - u * 2, vy - u // 2, u * 4, max(3, u + 1))
    pygame.draw.rect(surface, (15, 23, 42), visor, border_radius=2)
    pygame.draw.rect(surface, (56, 189, 248), visor.inflate(-2, -2), border_radius=1)


def draw_zombie(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    tile_size: int,
    facing: Tuple[int, int],
    anim_time: float,
    algorithm: str = ALGO_BFS,
    dormant: bool = False,
) -> None:
    """Draw a menacing red pixel-art zombie with glowing eyes and outstretched claws."""
    shamble = math.sin(anim_time * 7.0) * max(1.0, tile_size * 0.05)
    radius = max(7, int(tile_size * 0.35))
    ix, iy = int(cx), int(cy + shamble)

    glow_col = BLOOD_RED if not dormant else MUTED_GREY
    aura = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
    pygame.draw.circle(aura, (*glow_col, 48 if not dormant else 22), (radius * 2, radius * 2), int(radius * 1.7))
    surface.blit(aura, (ix - radius * 2, iy - radius * 2))

    u = max(2, radius // 4)
    body_col = (153, 27, 27) if not dormant else (82, 42, 46)
    head_col = BLOOD_RED if not dormant else (148, 68, 68)
    eye_col = NEON_GREEN if algorithm == ALGO_BFS else TOXIC_PURPLE

    # Outstretched zombie arms toward facing direction
    fx, fy = facing
    arm_dx = fx * u * 2
    arm_dy = fy * u * 2
    pygame.draw.rect(
        surface,
        body_col,
        pygame.Rect(ix - u * 2 + arm_dx, iy - u + arm_dy, u * 4, u * 2),
        border_radius=2,
    )

    # Torso
    pygame.draw.rect(
        surface,
        body_col,
        pygame.Rect(ix - u * 2, iy, u * 4, u * 3),
        border_radius=2,
    )
    # Skull / Head
    pygame.draw.rect(
        surface,
        head_col,
        pygame.Rect(ix - u * 3, iy - u * 3, u * 6, u * 5),
        border_radius=3,
    )
    # Glowing eyes
    eye_y = iy - u
    pygame.draw.rect(surface, BG_PRIMARY, pygame.Rect(ix - u * 2, eye_y - 1, u * 4, u + 2))
    pygame.draw.rect(surface, eye_col, pygame.Rect(ix - u * 2 + 1, eye_y, max(2, u), max(2, u)))
    pygame.draw.rect(surface, eye_col, pygame.Rect(ix + u - 1, eye_y, max(2, u), max(2, u)))

    if dormant:
        # Pulsing wake-up warning ring
        ring_r = int(radius * (1.2 + 0.2 * math.sin(anim_time * 8.0)))
        pygame.draw.circle(surface, BLOOD_RED, (ix, iy), ring_r, width=1)


def draw_crystal(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    tile_size: int,
    anim_time: float,
    phase: float,
) -> None:
    """Draw a glowing faceted energy crystal."""
    pulse = 0.5 + 0.5 * math.sin(anim_time * 4.5 + phase)
    r = max(5, int(tile_size * (0.22 + 0.04 * pulse)))
    ix, iy = int(cx), int(cy - pulse * 2.0)

    # Glow halo
    halo = pygame.Surface((r * 4, r * 4), pygame.SRCALPHA)
    pygame.draw.circle(halo, (*NEON_GREEN, int(30 + 25 * pulse)), (r * 2, r * 2), int(r * 1.7))
    surface.blit(halo, (ix - r * 2, iy - r * 2))

    # Outer diamond
    pts = [(ix, iy - r), (ix + int(r * 0.78), iy), (ix, iy + r), (ix - int(r * 0.78), iy)]
    pygame.draw.polygon(surface, CRYSTAL_CYAN, pts)
    pygame.draw.polygon(surface, NEON_GREEN, pts, width=1)

    # Inner bright facet
    inner_r = max(2, r // 2)
    inner_pts = [(ix, iy - inner_r), (ix + int(inner_r * 0.65), iy), (ix, iy + inner_r), (ix - int(inner_r * 0.65), iy)]
    pygame.draw.polygon(surface, WHITE, inner_pts)


def draw_exit_door(
    surface: pygame.Surface,
    rect: pygame.Rect,
    unlocked: bool,
    anim_time: float,
) -> None:
    """Draw the containment exit gate (locked amber bars vs unlocked neon green portal)."""
    color = EXIT_UNLOCKED if unlocked else EXIT_LOCKED
    pulse = 0.5 + 0.5 * math.sin(anim_time * (6.0 if unlocked else 2.5))

    pad = max(2, rect.width // 10)
    door_rect = rect.inflate(-pad * 2, -pad * 2)

    glow = pygame.Surface((rect.width + 16, rect.height + 16), pygame.SRCALPHA)
    pygame.draw.rect(
        glow,
        (*color, int(45 + 40 * pulse) if unlocked else 28),
        pygame.Rect(4, 4, rect.width + 8, rect.height + 8),
        border_radius=6,
    )
    surface.blit(glow, (rect.x - 8, rect.y - 8))

    pygame.draw.rect(surface, (14, 24, 18) if unlocked else (28, 18, 12), door_rect, border_radius=4)
    pygame.draw.rect(surface, color, door_rect, width=2, border_radius=4)

    if unlocked:
        inner = door_rect.inflate(-6, -6)
        pygame.draw.rect(surface, (*NEON_GREEN, 180), inner, width=2, border_radius=3)
        # Open portal chevron
        cx, cy = door_rect.center
        s = max(4, door_rect.width // 4)
        pygame.draw.line(surface, WHITE, (cx - s // 2, cy - s // 2), (cx + s // 2, cy), 2)
        pygame.draw.line(surface, WHITE, (cx + s // 2, cy), (cx - s // 2, cy + s // 2), 2)
    else:
        # Containment lock bars
        for i in range(1, 4):
            bx = door_rect.x + int(door_rect.width * (i / 4.0))
            pygame.draw.line(surface, EXIT_LOCKED, (bx, door_rect.y + 3), (bx, door_rect.bottom - 3), 2)
        pygame.draw.line(
            surface,
            BLOOD_RED,
            (door_rect.x + 3, door_rect.centery),
            (door_rect.right - 3, door_rect.centery),
            2,
        )


def draw_zombie_silhouette_art(
    surface: pygame.Surface,
    center: Tuple[int, int],
    scale: float,
    anim_time: float,
    accent: Tuple[int, int, int] = NEON_GREEN,
    eye_color: Tuple[int, int, int] = NEON_GREEN,
) -> None:
    """Draw a detailed, supersampled cel-shaded horror zombie illustration."""
    cx, cy = center
    bob = math.sin(anim_time * 1.6) * 3.5 * scale

    # Render into a 2x supersampled canvas for crisp anti-aliased polygons
    w = int(420 * scale)
    h = int(520 * scale)
    if w < 40 or h < 40:
        return

    s = 2.0 * scale
    cw, ch = int(420 * s), int(520 * s)
    canvas = pygame.Surface((cw, ch), pygame.SRCALPHA)
    ox = cw // 2
    oy = int(ch * 0.48)

    def p(dx: float, dy: float) -> Tuple[int, int]:
        return (int(ox + dx * s), int(oy + dy * s))

    def poly(pts: list[Tuple[float, float]], col: Tuple[int, int, int]) -> None:
        pygame.draw.polygon(canvas, col, [p(x, y) for x, y in pts])

    # Deep circular aura disc behind zombie (matching reference)
    disc_col = (18, 66, 23) if accent == NEON_GREEN else (68, 16, 20)
    pygame.draw.circle(canvas, disc_col, p(0, -10), int(146 * s))

    # Color ramp (slate-charcoal robe + pale corpse grey skin)
    coat_dark = (20, 25, 30)
    coat_mid = (34, 41, 48)
    coat_light = (52, 61, 70)
    skin_dark = (52, 60, 67)
    skin_mid = (86, 97, 106)
    skin_light = (122, 134, 144)

    # --- Hanging right arm (viewer's right) ---
    poly([(52, -32), (82, 15), (96, 86), (72, 108), (54, 92), (48, 22)], coat_mid)
    poly([(70, 12), (96, 86), (78, 106), (66, 62)], coat_dark)
    # Right hand claws
    poly([(58, 96), (76, 100), (80, 126), (72, 136), (64, 122), (56, 138), (50, 118)], skin_mid)
    poly([(66, 102), (76, 104), (77, 124), (70, 128)], skin_light)

    # --- Main Tattered Coat / Torso ---
    poly(
        [
            (-70, -40),
            (-28, -56),
            (32, -56),
            (72, -30),
            (86, 98),
            (92, 178),
            (74, 164),
            (58, 186),
            (38, 168),
            (18, 190),
            (-4, 172),
            (-26, 192),
            (-48, 170),
            (-72, 186),
            (-86, 154),
            (-82, 40),
        ],
        coat_dark,
    )
    # Coat fold facets
    poly([(-66, -34), (-28, -52), (-14, 12), (-32, 160), (-70, 172), (-78, 40)], coat_mid)
    poly([(28, -48), (68, -26), (78, 92), (66, 166), (38, 162), (24, 18)], coat_mid)
    poly([(-58, -26), (-36, -42), (-28, 18), (-54, 48)], coat_light)
    poly([(44, -22), (66, -12), (68, 44), (48, 32)], coat_light)
    # Inner dark V-neck chest cavity
    poly([(-24, -52), (26, -52), (8, 38), (-12, 34)], (12, 15, 18))
    poly([(-18, -46), (0, -24), (-10, 26)], coat_mid)

    # --- Neck & Head / Skull (hunched slightly into coat collar) ---
    poly([(-22, -66), (24, -66), (28, -42), (-24, -42)], skin_dark)
    # Head base silhouette
    poly(
        [
            (-32, -148),
            (-8, -168),
            (22, -162),
            (40, -134),
            (40, -96),
            (26, -68),
            (10, -54),
            (-16, -56),
            (-30, -76),
            (-36, -114),
        ],
        skin_dark,
    )
    # Forehead & cheekbone cel-shading planes
    poly([(-28, -144), (-6, -162), (20, -156), (34, -130), (24, -114), (-24, -116)], skin_mid)
    poly([(-18, -158), (10, -158), (24, -140), (-10, -136)], skin_light)
    # Skull crack lines
    pygame.draw.line(canvas, (30, 36, 40), p(-2, -154), p(6, -136), max(1, int(2 * s)))
    pygame.draw.line(canvas, (30, 36, 40), p(6, -136), p(18, -130), max(1, int(1.5 * s)))
    # Cheek highlights
    poly([(-32, -108), (-16, -112), (-14, -88), (-28, -82)], skin_light)
    poly([(16, -112), (36, -108), (34, -82), (16, -86)], skin_mid)

    # Deep eye sockets
    poly([(-28, -124), (-4, -118), (-6, -102), (-26, -104)], (12, 15, 18))
    poly([(6, -118), (32, -124), (30, -104), (8, -102)], (12, 15, 18))

    # Glowing slanted zombie eyes
    eye_pulse = 0.8 + 0.2 * math.sin(anim_time * 3.5)
    eg_col = tuple(min(255, int(c * eye_pulse)) for c in eye_color)
    poly([(-24, -118), (-8, -114), (-10, -108), (-22, -110)], eg_col)
    poly([(10, -114), (28, -118), (26, -110), (12, -108)], eg_col)
    pygame.draw.circle(canvas, WHITE, p(-15, -113), max(2, int(2.2 * s)))
    pygame.draw.circle(canvas, WHITE, p(19, -113), max(2, int(2.2 * s)))

    # Nasal cavity
    poly([(-2, -100), (6, -100), (8, -88), (2, -91), (-5, -88)], (14, 17, 20))

    # Snarling jaw & jagged teeth
    poly([(-18, -82), (20, -82), (16, -62), (-14, -62)], (14, 16, 19))
    for tx in (-12, -5, 2, 9, 14):
        poly([(tx, -82), (tx + 5, -82), (tx + 2.5, -73)], (198, 206, 212))
    for tx in (-10, -3, 4, 11):
        poly([(tx, -62), (tx + 5, -62), (tx + 2.5, -70)], (172, 180, 188))

    # Subtle crimson gash on cheek/jaw (like reference)
    poly([(18, -84), (28, -90), (24, -78)], (196, 42, 42))

    # --- Foreshortened Reaching Left Arm & Hand (viewer's left) ---
    # Billowing sleeve cuff coming forward
    poly([(-72, -32), (-46, -10), (-42, 68), (-64, 118), (-106, 108), (-104, 38)], coat_mid)
    poly([(-92, 34), (-64, 18), (-56, 98), (-96, 104)], coat_light)
    poly([(-88, 66), (-48, 56), (-52, 106), (-98, 108)], (16, 20, 24))

    # Forearm / Palm reaching into foreground
    poly([(-96, 86), (-54, 82), (-38, 128), (-54, 152), (-102, 146), (-112, 116)], skin_mid)
    poly([(-92, 88), (-60, 86), (-54, 122), (-96, 122)], skin_light)

    # 5 Clawed fingers splayed forward
    fingers = [
        # Thumb (right side of hand)
        [(-56, 112), (-38, 122), (-26, 146), (-36, 154), (-52, 134)],
        # Index
        [(-64, 138), (-52, 164), (-56, 186), (-66, 178), (-72, 144)],
        # Middle
        [(-78, 142), (-74, 174), (-80, 198), (-88, 186), (-88, 144)],
        # Ring
        [(-94, 138), (-96, 168), (-104, 188), (-110, 174), (-102, 138)],
        # Pinky
        [(-106, 126), (-114, 152), (-122, 166), (-124, 152), (-114, 124)],
    ]
    for f_pts in fingers:
        poly(f_pts, skin_mid)
        # Lighter knuckle highlight on top
        poly([f_pts[0], f_pts[1], f_pts[4]], skin_light)

    # Smooth downscale onto destination surface
    scaled = pygame.transform.smoothscale(canvas, (w, h))
    surface.blit(scaled, (cx - w // 2, int(cy + bob - h * 0.48)))


def draw_maze_bg_backdrop(
    surface: pygame.Surface,
    rect: pygame.Rect,
    anim_time: float,
    accent: Tuple[int, int, int] = NEON_GREEN,
) -> None:
    """Render a subtle glowing wireframe maze corridor backdrop behind menus."""
    cell = 44
    cols = rect.width // cell + 2
    rows = rect.height // cell + 2
    bg = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)

    for r in range(rows):
        for c in range(cols):
            h = (c * 73856093 ^ r * 19349663) & 0xFF
            x = c * cell
            y = r * cell
            if h % 5 == 0:
                pygame.draw.rect(bg, (*accent, 16), (x, y, cell, cell))
            if h % 2 == 0:
                pygame.draw.line(bg, (*accent, 34), (x, y), (x + cell, y), 1)
            if h % 3 == 0:
                pygame.draw.line(bg, (*accent, 34), (x, y), (x, y + cell), 1)

    # Subtle animated radar pulse node
    px = rect.width // 2 + int(math.cos(anim_time * 0.4) * 180)
    py = rect.height // 2 + int(math.sin(anim_time * 0.3) * 110)
    pygame.draw.circle(bg, (*accent, 22), (px, py), 90, width=1)
    pygame.draw.circle(bg, (*accent, 12), (px, py), 150, width=1)

    surface.blit(bg, rect.topleft)
