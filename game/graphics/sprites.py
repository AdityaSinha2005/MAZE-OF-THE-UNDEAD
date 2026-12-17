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
    """Draw a recognizable top-down/3Q human survivor holding a warm flashlight."""
    if invuln_timer > 0.0 and int(anim_time * 14) % 2 == 0:
        return

    fx, fy = facing
    if (fx, fy) == (0, 0):
        fx, fy = (1, 0)
    ang = math.atan2(fy, fx)

    # Render at 2x scale onto a local square canvas for crisp limbs & rotation
    sz = max(28, int(tile_size * 1.15))
    cs = sz * 2
    canvas = pygame.Surface((cs, cs), pygame.SRCALPHA)
    m = cs // 2
    stride = math.sin(anim_time * 11.0) * (cs * 0.07)

    # Subtle ground shadow
    pygame.draw.ellipse(canvas, (3, 5, 8, 120), pygame.Rect(int(m - cs * 0.24), int(m - cs * 0.16), int(cs * 0.48), int(cs * 0.36)))

    # Unit vectors along facing (fwd) and sideways (right)
    fwd_x, fwd_y = math.cos(ang), math.sin(ang)
    side_x, side_y = -fwd_y, fwd_x

    def pt(fwd: float, side: float) -> Tuple[int, int]:
        return (
            int(m + (fwd_x * fwd + side_x * side) * cs * 0.5),
            int(m + (fwd_y * fwd + side_y * side) * cs * 0.5),
        )

    # Stepping boots
    boot_col = (34, 30, 28)
    l_boot = pt(stride / (cs * 0.5) * 0.9, -0.18)
    r_boot = pt(-stride / (cs * 0.5) * 0.9, 0.18)
    pygame.draw.circle(canvas, boot_col, l_boot, max(3, int(cs * 0.085)))
    pygame.draw.circle(canvas, boot_col, r_boot, max(3, int(cs * 0.085)))

    # Backpack behind shoulders
    pack_pts = [pt(-0.34, -0.22), pt(-0.14, -0.24), pt(-0.14, 0.24), pt(-0.34, 0.22)]
    pygame.draw.polygon(canvas, (76, 62, 44), pack_pts)
    pygame.draw.polygon(canvas, (112, 92, 64), pack_pts, width=2)

    # Left arm (bent at side) & Right arm (extended holding flashlight)
    skin = (218, 178, 146)
    sleeve = (146, 114, 72)
    pygame.draw.line(canvas, sleeve, pt(0.0, -0.28), pt(0.20, -0.32), max(4, int(cs * 0.10)))
    pygame.draw.circle(canvas, skin, pt(0.24, -0.30), max(3, int(cs * 0.065)))

    pygame.draw.line(canvas, sleeve, pt(0.02, 0.28), pt(0.38, 0.24), max(4, int(cs * 0.10)))
    pygame.draw.circle(canvas, skin, pt(0.40, 0.24), max(3, int(cs * 0.065)))

    # Cylindrical metal flashlight in right hand
    torch_start = pt(0.34, 0.24)
    torch_tip = pt(0.58, 0.24)
    pygame.draw.line(canvas, (48, 56, 68), torch_start, torch_tip, max(3, int(cs * 0.075)))
    pygame.draw.circle(canvas, (255, 214, 140), torch_tip, max(2, int(cs * 0.05)))

    # Survivor jacket / shoulders
    torso_pts = [pt(-0.18, -0.32), pt(0.14, -0.34), pt(0.20, 0.0), pt(0.14, 0.34), pt(-0.18, 0.32)]
    pygame.draw.polygon(canvas, (182, 140, 80), torso_pts)
    pygame.draw.polygon(canvas, (226, 184, 118), torso_pts, width=2)

    # Human head (warm skin + dark brown hair/cap silhouette)
    head_c = pt(0.06, 0.0)
    hr = max(6, int(cs * 0.175))
    pygame.draw.circle(canvas, skin, head_c, hr)
    # Hair/beanie covering back/top of head facing away from beam
    hair_c = pt(-0.04, 0.0)
    pygame.draw.circle(canvas, (54, 42, 36), hair_c, max(5, int(hr * 0.92)))
    # Subtle warm rim on front of face/forehead
    pygame.draw.circle(canvas, (238, 198, 162), pt(0.12, 0.0), max(3, int(hr * 0.45)))

    smooth = pygame.transform.smoothscale(canvas, (sz, sz))
    surface.blit(smooth, (int(cx - sz * 0.5), int(cy - sz * 0.5)))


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
    """Draw a creepy hunched undead zombie with reaching clawed arms and glowing eyes."""
    fx, fy = facing
    if (fx, fy) == (0, 0):
        fx, fy = (-1, 0)
    ang = math.atan2(fy, fx)

    sz = max(34, int(tile_size * 1.36))
    cs = sz * 2
    canvas = pygame.Surface((cs, cs), pygame.SRCALPHA)
    m = cs // 2

    shamble = math.sin(anim_time * 7.5) * 0.08
    fwd_x, fwd_y = math.cos(ang), math.sin(ang)
    side_x, side_y = -fwd_y, fwd_x

    def pt(fwd: float, side: float) -> Tuple[int, int]:
        return (
            int(m + (fwd_x * fwd + side_x * side) * cs * 0.5),
            int(m + (fwd_y * fwd + side_y * side) * cs * 0.5),
        )

    # Menacing crimson ground aura so zombie threat reads immediately
    aura_col = (185, 34, 38) if not dormant else (96, 82, 86)
    pygame.draw.circle(canvas, (*aura_col, 72 if not dormant else 28), (m, m), int(cs * 0.46))

    # Corpse-grey-green decayed skin & tattered dark bloodstained coat
    skin_col = (146, 166, 142) if not dormant else (104, 112, 106)
    coat_dark = (52, 46, 48) if not dormant else (52, 54, 58)
    coat_torn = (118, 28, 32)
    eye_col = (255, 58, 58) if algorithm == ALGO_BFS else (112, 192, 255)

    # Outstretched crooked zombie arms reaching forward with claws
    arm_reach_l = 0.60 + shamble * 0.7
    arm_reach_r = 0.56 - shamble * 0.7
    pygame.draw.line(canvas, coat_dark, pt(0.04, -0.32), pt(0.36, -0.30), max(4, int(cs * 0.11)))
    pygame.draw.line(canvas, skin_col, pt(0.34, -0.30), pt(arm_reach_l, -0.22), max(3, int(cs * 0.09)))
    pygame.draw.line(canvas, coat_dark, pt(0.04, 0.32), pt(0.34, 0.28), max(4, int(cs * 0.11)))
    pygame.draw.line(canvas, skin_col, pt(0.32, 0.28), pt(arm_reach_r, 0.20), max(3, int(cs * 0.09)))

    # Splayed zombie claw fingers
    for reach, side_sign in ((arm_reach_l, -0.22), (arm_reach_r, 0.20)):
        hand = pt(reach, side_sign)
        for s_off in (-0.08, 0.0, 0.08):
            claw_tip = pt(reach + 0.14, side_sign + s_off)
            pygame.draw.line(canvas, (196, 208, 192), hand, claw_tip, max(1, int(cs * 0.028)))

    # Hunched tattered shoulders & torso
    torso_pts = [pt(-0.24, -0.35), pt(0.14, -0.37), pt(0.22, 0.0), pt(0.14, 0.37), pt(-0.24, 0.35)]
    pygame.draw.polygon(canvas, coat_dark, torso_pts)
    pygame.draw.polygon(canvas, (94, 42, 46), torso_pts, width=2)
    # Bloodstain smear on shoulder/chest
    pygame.draw.circle(canvas, coat_torn, pt(0.04, -0.14), max(3, int(cs * 0.10)))

    # Gaunt cocked zombie skull/head
    head_c = pt(0.12, shamble * 0.5)
    hr = max(7, int(cs * 0.20))
    pygame.draw.circle(canvas, skin_col, head_c, hr)
    pygame.draw.circle(canvas, (76, 84, 76), head_c, hr, width=2)

    # Hollow dark eye sockets + bright glowing undead eyes aimed forward
    socket_l = pt(0.23, -0.095 + shamble * 0.5)
    socket_r = pt(0.23, 0.095 + shamble * 0.5)
    pygame.draw.circle(canvas, (12, 14, 16), socket_l, max(2, int(cs * 0.065)))
    pygame.draw.circle(canvas, (12, 14, 16), socket_r, max(2, int(cs * 0.065)))
    pygame.draw.circle(canvas, eye_col, socket_l, max(2, int(cs * 0.042)))
    pygame.draw.circle(canvas, eye_col, socket_r, max(2, int(cs * 0.042)))

    # Snarling mouth gash
    pygame.draw.line(canvas, (92, 18, 22), pt(0.28, -0.06), pt(0.28, 0.06), max(2, int(cs * 0.03)))

    if dormant:
        ring_r = int(cs * (0.40 + 0.05 * math.sin(anim_time * 8.0)))
        pygame.draw.circle(canvas, (190, 48, 48, 175), (m, m), ring_r, width=2)

    smooth = pygame.transform.smoothscale(canvas, (sz, sz))
    surface.blit(smooth, (int(cx - sz * 0.5), int(cy - sz * 0.5)))


def draw_crystal(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    tile_size: int,
    anim_time: float,
    phase: float,
) -> None:
    """Draw a glowing faceted warm-amber energy crystal shard."""
    pulse = 0.5 + 0.5 * math.sin(anim_time * 4.2 + phase)
    r = max(5, int(tile_size * (0.23 + 0.04 * pulse)))
    ix, iy = int(cx), int(cy - pulse * 2.0)

    # Warm amber-gold halo
    halo = pygame.Surface((r * 4, r * 4), pygame.SRCALPHA)
    pygame.draw.circle(halo, (242, 174, 82, int(36 + 26 * pulse)), (r * 2, r * 2), int(r * 1.65))
    surface.blit(halo, (ix - r * 2, iy - r * 2))

    # Outer faceted shard
    pts = [(ix, iy - r), (ix + int(r * 0.72), iy), (ix, iy + r), (ix - int(r * 0.72), iy)]
    pygame.draw.polygon(surface, (238, 168, 76), pts)
    pygame.draw.polygon(surface, (255, 224, 160), pts, width=1)

    inner_r = max(2, r // 2)
    inner_pts = [(ix, iy - inner_r), (ix + int(inner_r * 0.6), iy), (ix, iy + inner_r), (ix - int(inner_r * 0.6), iy)]
    pygame.draw.polygon(surface, (255, 244, 220), inner_pts)


def draw_exit_door(
    surface: pygame.Surface,
    rect: pygame.Rect,
    unlocked: bool,
    anim_time: float,
) -> None:
    """Draw the containment exit gate (crimson locked bars vs warm-gold open doorway)."""
    color = (242, 186, 88) if unlocked else (196, 44, 48)
    pulse = 0.5 + 0.5 * math.sin(anim_time * (5.5 if unlocked else 2.2))

    pad = max(2, rect.width // 10)
    door_rect = rect.inflate(-pad * 2, -pad * 2)

    glow = pygame.Surface((rect.width + 18, rect.height + 18), pygame.SRCALPHA)
    pygame.draw.rect(
        glow,
        (*color, int(55 + 42 * pulse) if unlocked else 28),
        pygame.Rect(4, 4, rect.width + 10, rect.height + 10),
        border_radius=6,
    )
    surface.blit(glow, (rect.x - 9, rect.y - 9))

    pygame.draw.rect(surface, (36, 26, 16) if unlocked else (28, 12, 14), door_rect, border_radius=4)
    pygame.draw.rect(surface, color, door_rect, width=2, border_radius=4)

    if unlocked:
        inner = door_rect.inflate(-6, -6)
        pygame.draw.rect(surface, (255, 230, 170), inner, width=2, border_radius=3)
        cx, cy = door_rect.center
        s = max(4, door_rect.width // 4)
        pygame.draw.line(surface, WHITE, (cx - s // 2, cy - s // 2), (cx + s // 2, cy), 2)
        pygame.draw.line(surface, WHITE, (cx + s // 2, cy), (cx - s // 2, cy + s // 2), 2)
    else:
        for i in range(1, 4):
            bx = door_rect.x + int(door_rect.width * (i / 4.0))
            pygame.draw.line(surface, (150, 36, 40), (bx, door_rect.y + 3), (bx, door_rect.bottom - 3), 2)
        pygame.draw.line(
            surface,
            (225, 58, 58),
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

    # Soft feathered radial mist behind zombie (no hard vector circle edge)
    mist_col = (18, 66, 23) if accent == NEON_GREEN else (92, 18, 24)
    center_p = p(0, -10)
    for ring in range(12):
        rt = ring / 11.0
        rad = int((175 - 115 * rt) * s)
        alpha = int(16 + 18 * rt)
        pygame.draw.circle(canvas, (*mist_col, alpha), center_p, max(8, rad))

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
