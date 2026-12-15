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
    """Draw a large dramatic procedural zombie silhouette illustration for Menu & Game Over."""
    cx, cy = center
    bob = math.sin(anim_time * 1.8) * 5.0 * scale
    cy = int(cy + bob)

    # Eerie radial aura behind silhouette
    aura_r = int(170 * scale)
    aura = pygame.Surface((aura_r * 2, aura_r * 2), pygame.SRCALPHA)
    pygame.draw.circle(aura, (*accent, 22), (aura_r, aura_r), aura_r)
    pygame.draw.circle(aura, (*accent, 34), (aura_r, aura_r), int(aura_r * 0.65))
    surface.blit(aura, (cx - aura_r, cy - aura_r))

    # Hunched shoulders & coat silhouette
    body_pts = [
        (cx - int(95 * scale), cy + int(190 * scale)),
        (cx - int(80 * scale), cy + int(45 * scale)),
        (cx - int(45 * scale), cy + int(10 * scale)),
        (cx + int(45 * scale), cy + int(10 * scale)),
        (cx + int(85 * scale), cy + int(50 * scale)),
        (cx + int(95 * scale), cy + int(190 * scale)),
    ]
    pygame.draw.polygon(surface, (18, 24, 30), body_pts)
    pygame.draw.polygon(surface, (36, 48, 60), body_pts, width=2)

    # Reaching foreground claw arm
    arm_pts = [
        (cx - int(48 * scale), cy + int(70 * scale)),
        (cx - int(95 * scale), cy + int(105 * scale)),
        (cx - int(118 * scale), cy + int(142 * scale)),
        (cx - int(68 * scale), cy + int(152 * scale)),
        (cx - int(32 * scale), cy + int(105 * scale)),
    ]
    pygame.draw.polygon(surface, (28, 36, 44), arm_pts)
    pygame.draw.polygon(surface, (52, 66, 80), arm_pts, width=1)

    # Skull / Head
    head_rect = pygame.Rect(
        cx - int(44 * scale),
        cy - int(95 * scale),
        int(88 * scale),
        int(104 * scale),
    )
    pygame.draw.ellipse(surface, (38, 46, 54), head_rect)
    pygame.draw.ellipse(surface, (74, 88, 102), head_rect, width=2)

    # Jawline shadow
    jaw_rect = pygame.Rect(
        cx - int(30 * scale),
        cy - int(32 * scale),
        int(60 * scale),
        int(44 * scale),
    )
    pygame.draw.ellipse(surface, (24, 30, 36), jaw_rect)

    # Glowing undead eyes
    eye_pulse = 0.75 + 0.25 * math.sin(anim_time * 4.0)
    eye_w = max(8, int(18 * scale))
    eye_h = max(4, int(9 * scale))
    left_eye = (cx - int(22 * scale), cy - int(52 * scale))
    right_eye = (cx + int(8 * scale), cy - int(52 * scale))

    for ex, ey in (left_eye, right_eye):
        eg = pygame.Surface((eye_w * 3, eye_h * 4), pygame.SRCALPHA)
        pygame.draw.ellipse(
            eg,
            (*eye_color, int(110 * eye_pulse)),
            pygame.Rect(0, 0, eye_w * 3, eye_h * 4),
        )
        surface.blit(eg, (ex - eye_w, ey - eye_h))
        pygame.draw.ellipse(surface, eye_color, pygame.Rect(ex, ey, eye_w, eye_h))

    # Jagged mouth teeth
    mouth_y = cy - int(18 * scale)
    pygame.draw.rect(
        surface,
        (10, 12, 15),
        pygame.Rect(cx - int(20 * scale), mouth_y, int(40 * scale), int(14 * scale)),
        border_radius=3,
    )
    for t in range(-2, 3):
        tx = cx + int(t * 7 * scale)
        pygame.draw.line(
            surface,
            (180, 190, 200),
            (tx, mouth_y + 1),
            (tx, mouth_y + int(12 * scale)),
            max(1, int(2 * scale)),
        )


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
