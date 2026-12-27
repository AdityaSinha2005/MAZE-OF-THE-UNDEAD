"""Cinematic Horror Main Menu Scene for MAZE OF THE UNDEAD.

Handcrafted 60 FPS perspective maze corridor featuring:
- True smooth Gaussian flashlight lightmap compositing (no hard circles/banding)
- Weathered perspective masonry, floor cracks, damp stains, puddle reflection,
  hanging ceiling cables, and an ajar distant exit door spilling crooked light
- Organic asymmetrical survivor silhouette (seen from behind) & lurking zombies
  visible only inside the warm amber cone, with pulsing faint red eyes
- Cosine-feathered parallax fog, beam-only dust motes, subtle vignette & grain
- Masked worn serif title (wear strictly inside letterforms) & boxless MenuList

Classes:
    Fog            -- Smooth cosine-feathered horizontal parallax mist bands.
    Particles      -- Dust & ash motes visible only inside the flashlight beam.
    Flashlight     -- Pre-baked Gaussian cone lightmap + eased mouse tracking.
    TitleCard      -- Worn Georgia serif title with interior-masked distress.
    MenuList       -- Borderless vertical menu with eased shift & red underline.
    MainMenuScreen -- Full scene coordinator implementing BaseScreen.
"""

import math
import random
import sys
from typing import List, Optional, Tuple
import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH
from game.screens.base import BaseScreen, ScreenContext

# Palette strictly for the Main Menu: near-black blue/charcoal, warm dim amber, blood-red accent.
MENU_BG_BASE: Tuple[int, int, int] = (5, 7, 11)
MENU_AMBER_WARM: Tuple[int, int, int] = (238, 168, 82)
MENU_AMBER_CORE: Tuple[int, int, int] = (255, 208, 136)
MENU_OFF_WHITE: Tuple[int, int, int] = (242, 238, 230)
MENU_DIM_TEXT: Tuple[int, int, int] = (148, 156, 168)
MENU_BLOOD_RED: Tuple[int, int, int] = (190, 28, 32)
TITLE_BLOOD_RED: Tuple[int, int, int] = (165, 30, 36)  # #A51E24 muted blood-red accent


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _ease_out_cubic(t: float) -> float:
    t = _clamp(t)
    return 1.0 - (1.0 - t) ** 3


def _load_serif_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Load an atmospheric serif/condensed system font (Georgia / Times / Impact)."""
    for name in ("georgia", "timesnewroman", "palatinolinotype", "cambria", "impact"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("serif", size, bold=bold)


def _load_display_title_font(size: int, bold: bool = True) -> pygame.font.Font:
    """Load Cinzel Decorative / Cinzel or classic Roman carved display serif fallback."""
    for name in (
        "cinzeldecorative",
        "cinzel",
        "trajanpro",
        "palatinolinotype",
        "bookantiqua",
        "georgia",
    ):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("serif", size, bold=bold)


def _load_menu_serif_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Load Cormorant Garamond or Garamond literary serif for menu items."""
    for name in ("cormorantgaramond", "cormorant", "garamond", "palatinolinotype", "georgia"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("serif", size, bold=bold)


def _load_subtitle_sans_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Load Montserrat Medium or clean geometric sans fallback for uppercase subtitle."""
    for name in (
        "montserratmedium",
        "montserrat",
        "centurygothic",
        "segoeuisemibold",
        "segoeui",
    ):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("sans", size, bold=bold)


def _render_tracked_text(
    font: pygame.font.Font,
    text: str,
    color: Tuple[int, int, int],
    tracking: int = 0,
) -> pygame.Surface:
    """Render crisp text with fine letter-spacing (kerning/tracking)."""
    if tracking <= 0 or len(text) <= 1:
        return font.render(text, True, color)
    glyphs = [font.render(ch, True, color) for ch in text]
    total_w = sum(g.get_width() for g in glyphs) + tracking * (len(glyphs) - 1)
    max_h = max(g.get_height() for g in glyphs)
    surf = pygame.Surface((max(1, total_w), max(1, max_h)), pygame.SRCALPHA)
    cx = 0
    for g in glyphs:
        surf.blit(g, (cx, 0))
        cx += g.get_width() + tracking
    return surf


def _make_soft_puff(width: int, height: int, color: Tuple[int, int, int], max_alpha: int) -> pygame.Surface:
    """Build a smooth cosine-falloff cloud puff (zero hard oval edges)."""
    small_w, small_h = max(16, width // 6), max(12, height // 6)
    puff = pygame.Surface((small_w, small_h), pygame.SRCALPHA)
    cx, cy = small_w * 0.5, small_h * 0.5
    for y in range(small_h):
        ny = (y - cy) / cy
        for x in range(small_w):
            nx = (x - cx) / cx
            r2 = nx * nx + ny * ny
            if r2 < 1.0:
                falloff = (0.5 + 0.5 * math.cos(math.pi * math.sqrt(r2))) ** 1.6
                a = int(max_alpha * falloff)
                if a > 0:
                    puff.set_at((x, y), (*color, a))
    return pygame.transform.smoothscale(puff, (width, height))


class Fog:
    """Smooth cosine-feathered parallax fog bands drifting across the corridor."""

    def __init__(self, seed: int = 17) -> None:
        rng = random.Random(seed)
        self.layers: List[dict] = []
        configs = [
            (310, 190, 8.5, 22, (20, 27, 38)),
            (450, 230, -14.0, 28, (17, 23, 33)),
            (590, 260, 21.0, 32, (21, 27, 37)),
        ]
        for y_base, band_h, speed, max_alpha, color in configs:
            strip = pygame.Surface((SCREEN_WIDTH, band_h), pygame.SRCALPHA)
            for _ in range(9):
                pw = rng.randint(360, 620)
                ph = rng.randint(band_h // 2, band_h)
                puff = _make_soft_puff(pw, ph, color, max_alpha)
                cx = rng.randint(0, SCREEN_WIDTH)
                cy = rng.randint(0, band_h - ph // 2)
                strip.blit(puff, (cx - pw // 2, cy))
                strip.blit(puff, (cx - pw // 2 - SCREEN_WIDTH, cy))
                strip.blit(puff, (cx - pw // 2 + SCREEN_WIDTH, cy))
            self.layers.append(
                {
                    "surface": strip,
                    "y": y_base,
                    "speed": speed,
                    "offset": rng.uniform(0.0, float(SCREEN_WIDTH)),
                    "phase": rng.uniform(0.0, math.tau),
                }
            )

    def update(self, dt: float) -> None:
        for layer in self.layers:
            layer["offset"] = (layer["offset"] + layer["speed"] * dt) % SCREEN_WIDTH
            layer["phase"] += dt * 0.42

    def draw(self, surface: pygame.Surface, visibility: float = 1.0, sway_x: float = 0.0, sway_y: float = 0.0) -> None:
        if visibility <= 0.01:
            return
        for layer in self.layers:
            ox = int(layer["offset"] + sway_x * 0.5) % SCREEN_WIDTH
            wy = int(layer["y"] + math.sin(layer["phase"]) * 7.0 + sway_y)
            strip = layer["surface"]
            strip.set_alpha(int(255 * visibility) if visibility < 0.99 else 255)
            surface.blit(strip, (ox - SCREEN_WIDTH, wy))
            surface.blit(strip, (ox, wy))


class Particles:
    """Floating dust & ash motes visible strictly inside the flashlight cone."""

    def __init__(self, count: int = 85, seed: int = 42) -> None:
        rng = random.Random(seed)
        self._overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.specks: List[dict] = []
        for _ in range(count):
            self.specks.append(
                {
                    "x": rng.uniform(260.0, float(SCREEN_WIDTH - 20)),
                    "y": rng.uniform(40.0, float(SCREEN_HEIGHT - 20)),
                    "vx": rng.uniform(-7.0, 10.0),
                    "vy": rng.uniform(-13.0, -3.0),
                    "r": rng.choice((1, 1, 1, 2, 2)),
                    "phase": rng.uniform(0.0, math.tau),
                }
            )

    def update(self, dt: float) -> None:
        for s in self.specks:
            s["phase"] += dt * 1.5
            s["x"] += (s["vx"] + math.sin(s["phase"]) * 4.5) * dt
            s["y"] += s["vy"] * dt
            if s["y"] < -8:
                s["y"] = float(SCREEN_HEIGHT + 8)
            if s["x"] < 240:
                s["x"] = float(SCREEN_WIDTH + 6)
            elif s["x"] > SCREEN_WIDTH + 8:
                s["x"] = 244.0

    def draw(self, surface: pygame.Surface, flashlight: "Flashlight", global_alpha: float) -> None:
        if global_alpha <= 0.02 or flashlight.effective_power <= 0.04:
            return
        self._overlay.fill((0, 0, 0, 0))
        for s in self.specks:
            lit = flashlight.illumination_at(s["x"], s["y"])
            # Keep darkness pitch-black: hide specks outside the warm beam
            if lit < 0.08:
                continue
            alpha = int(175 * ((lit - 0.08) / 0.92) * global_alpha)
            if alpha <= 4:
                continue
            pygame.draw.circle(
                self._overlay,
                (*MENU_AMBER_CORE, min(210, alpha)),
                (int(s["x"]), int(s["y"])),
                s["r"],
            )
        surface.blit(self._overlay, (0, 0))


class Flashlight:
    """Mouse-tracked warm amber flashlight using a smooth Gaussian cone lightmap."""

    HALF_W: int = SCREEN_WIDTH // 2
    HALF_H: int = SCREEN_HEIGHT // 2

    def __init__(self, origin: Tuple[float, float]) -> None:
        self.origin = origin
        self.aim_x: float = 955.0
        self.aim_y: float = 405.0
        self.power: float = 0.0
        self.flicker: float = 1.0
        self.cone_half_angle: float = math.radians(23.5)
        self.max_range: float = 880.0

        self._flicker_cooldown: float = 5.5
        self._flicker_timer: float = 0.0
        self._rng = random.Random(91)

        # Pre-baked smooth Gaussian cone textures (for surface light mask + dusty air haze)
        self._cone_mask_tex, self._cone_haze_tex = self._build_gaussian_cone_textures()
        self._mask_buffer = pygame.Surface((self.HALF_W, self.HALF_H))

    def _build_gaussian_cone_textures(self) -> Tuple[pygame.Surface, pygame.Surface]:
        """Compute smooth pixel-level Gaussian cone falloff with micro-dither (zero banding)."""
        # Compute at compact grid (190x130) with origin near left-center (x=12, y=65), then smoothscale
        gw, gh = 190, 130
        ox, oy = 12.0, gh * 0.5
        max_r = gw - ox - 4.0
        half_ang = self.cone_half_angle

        mask_small = pygame.Surface((gw, gh))
        mask_small.fill((0, 0, 0))
        haze_small = pygame.Surface((gw, gh), pygame.SRCALPHA)
        rng = random.Random(1234)

        for y in range(gh):
            dy = y - oy
            for x in range(gw):
                dx = x - ox
                if dx < 0:
                    continue
                dist = math.hypot(dx, dy)
                if dist > max_r:
                    continue

                if dist < 4.5:
                    ang_fall = 1.0
                else:
                    ang = abs(math.atan2(dy, dx))
                    norm_a = ang / (half_ang * 1.25)
                    if norm_a >= 1.0:
                        continue
                    # Smooth Gaussian angular bell
                    ang_fall = math.exp(-3.2 * (norm_a * norm_a)) * (1.0 - norm_a ** 3)

                norm_d = dist / max_r
                dist_fall = (1.0 - norm_d ** 1.45) * (0.35 + 0.65 * math.exp(-1.1 * norm_d))
                # Subtle organic lens hotspot ring without hard boundary
                val = _clamp(ang_fall * dist_fall * 1.15 + rng.uniform(-0.008, 0.008))

                # Mask intensity for multiplying lit corridor texture
                m = int(255 * val)
                mask_small.set_at((x, y), (m, m, m))

                # Soft dusty amber volumetric haze
                h_alpha = int(34 * (val ** 1.15))
                if h_alpha > 0:
                    haze_small.set_at((x, y), (*MENU_AMBER_WARM, h_alpha))

        # Target half-res rotated cone size (~430x295 -> maps to 860x590 on 1440x900)
        tw, th = 440, 300
        return (
            pygame.transform.smoothscale(mask_small, (tw, th)),
            pygame.transform.smoothscale(haze_small, (tw, th)),
        )

    def reset(self) -> None:
        self.aim_x = 955.0
        self.aim_y = 405.0
        self.power = 0.0
        self.flicker = 1.0
        self._flicker_cooldown = 5.5
        self._flicker_timer = 0.0

    def update(self, dt: float, mouse_pos: Tuple[int, int]) -> None:
        follow = 1.0 - math.exp(-9.0 * dt)
        tx = float(max(240, min(SCREEN_WIDTH - 40, mouse_pos[0])))
        ty = float(max(50, min(SCREEN_HEIGHT - 50, mouse_pos[1])))
        self.aim_x += (tx - self.aim_x) * follow
        self.aim_y += (ty - self.aim_y) * follow

        if self._flicker_timer > 0.0:
            self._flicker_timer -= dt
            self.flicker = self._rng.choice((0.20, 0.90, 0.36, 1.0, 0.58))
            if self._flicker_timer <= 0.0:
                self.flicker = 1.0
                self._flicker_cooldown = self._rng.uniform(6.5, 12.0)
        else:
            self._flicker_cooldown -= dt
            if self._flicker_cooldown <= 0.0:
                self._flicker_timer = self._rng.uniform(0.14, 0.28)

    @property
    def effective_power(self) -> float:
        return _clamp(self.power * self.flicker)

    @property
    def angle(self) -> float:
        return math.atan2(self.aim_y - self.origin[1], self.aim_x - self.origin[0])

    def illumination_at(self, x: float, y: float) -> float:
        """Return [0..1] Gaussian illumination factor at screen coordinate (x, y)."""
        eff = self.effective_power
        if eff <= 0.01:
            return 0.0
        dx = x - self.origin[0]
        dy = y - self.origin[1]
        dist = math.hypot(dx, dy)
        if dist < 24.0:
            return eff
        if dist > self.max_range:
            return 0.0

        ang = math.atan2(dy, dx)
        diff = abs((ang - self.angle + math.pi) % math.tau - math.pi)
        norm_a = diff / (self.cone_half_angle * 1.25)
        if norm_a >= 1.0:
            return 0.0

        ang_factor = math.exp(-3.2 * (norm_a * norm_a)) * (1.0 - norm_a ** 3)
        norm_d = dist / self.max_range
        dist_factor = (1.0 - norm_d ** 1.45) * (0.35 + 0.65 * math.exp(-1.1 * norm_d))
        return _clamp(eff * ang_factor * dist_factor * 1.15)

    def _cone_blit_pos(self, tex: pygame.Surface, rotated: pygame.Surface, eff_origin: Tuple[float, float]) -> Tuple[int, int]:
        """Compute top-left position so the cone's local origin aligns with `eff_origin`."""
        ang = self.angle
        # Local offset from texture center to its flashlight lens origin (at x = 12/190 of width)
        dx_local = -(tex.get_width() * (0.5 - 12.0 / 190.0))
        rot_dx = dx_local * math.cos(ang)
        rot_dy = dx_local * math.sin(ang)
        cx = eff_origin[0] - rot_dx
        cy = eff_origin[1] - rot_dy
        return (int(cx - rotated.get_width() * 0.5), int(cy - rotated.get_height() * 0.5))

    def draw_lit_surface(
        self,
        surface: pygame.Surface,
        lit_delta_half: pygame.Surface,
        sway_x: float = 0.0,
        sway_y: float = 0.0,
    ) -> None:
        """Composite smooth beam-lit corridor walls, masonry, cracks & puddles onto `surface`."""
        eff = self.effective_power
        if eff <= 0.02:
            return

        ang_deg = -math.degrees(self.angle)
        rot_mask = pygame.transform.rotozoom(self._cone_mask_tex, ang_deg, 1.0)
        if eff < 0.99:
            rot_mask.set_alpha(int(255 * eff))

        self._mask_buffer.fill((0, 0, 0))
        half_origin = ((self.origin[0] + sway_x) * 0.5, (self.origin[1] + sway_y) * 0.5)
        pos = self._cone_blit_pos(self._cone_mask_tex, rot_mask, half_origin)
        self._mask_buffer.blit(rot_mask, pos)
        # Multiply smooth grayscale cone mask with pre-lit corridor texture delta
        self._mask_buffer.blit(lit_delta_half, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

        lit_full = pygame.transform.smoothscale(self._mask_buffer, (SCREEN_WIDTH, SCREEN_HEIGHT))
        surface.blit(lit_full, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def draw_air_haze(self, surface: pygame.Surface, sway_x: float = 0.0, sway_y: float = 0.0) -> None:
        """Draw subtle warm dusty volumetric air haze + lens hotspot at the barrel tip."""
        eff = self.effective_power
        if eff <= 0.02:
            return

        ang_deg = -math.degrees(self.angle)
        rot_haze = pygame.transform.rotozoom(self._cone_haze_tex, ang_deg, 1.0)
        rot_haze.set_alpha(int(255 * eff))

        half_haze = pygame.Surface((self.HALF_W, self.HALF_H), pygame.SRCALPHA)
        half_origin = ((self.origin[0] + sway_x) * 0.5, (self.origin[1] + sway_y) * 0.5)
        pos = self._cone_blit_pos(self._cone_haze_tex, rot_haze, half_origin)
        half_haze.blit(rot_haze, pos)

        # Tiny lens glow at barrel tip
        pygame.draw.circle(
            half_haze,
            (*MENU_AMBER_CORE, int(135 * eff)),
            (int(half_origin[0]), int(half_origin[1])),
            3,
        )
        full_haze = pygame.transform.smoothscale(half_haze, (SCREEN_WIDTH, SCREEN_HEIGHT))
        surface.blit(full_haze, (0, 0))


def _apply_vertical_gradient(
    text_surf: pygame.Surface,
    top_col: Tuple[int, int, int],
    mid_col: Tuple[int, int, int],
    bot_col: Tuple[int, int, int],
) -> pygame.Surface:
    """Apply a crisp vertical metallic/crimson gradient strictly onto glyph pixels."""
    w, h = text_surf.get_size()
    if w <= 0 or h <= 0:
        return text_surf
    grad = pygame.Surface((w, h), pygame.SRCALPHA)
    half_h = max(1, h // 2)
    for y in range(h):
        if y < half_h:
            t = y / half_h
            col = (
                int(top_col[0] + (mid_col[0] - top_col[0]) * t),
                int(top_col[1] + (mid_col[1] - top_col[1]) * t),
                int(top_col[2] + (mid_col[2] - top_col[2]) * t),
            )
        else:
            t = (y - half_h) / max(1, h - half_h)
            col = (
                int(mid_col[0] + (bot_col[0] - mid_col[0]) * t),
                int(mid_col[1] + (bot_col[1] - mid_col[1]) * t),
                int(mid_col[2] + (bot_col[2] - mid_col[2]) * t),
            )
        pygame.draw.line(grad, (*col, 255), (0, y), (w - 1, y))
    out = text_surf.copy()
    out.blit(grad, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return out


def _render_gothic_segment(
    font_cap: pygame.font.Font,
    font_rest: pygame.font.Font,
    first_ch: str,
    rest_text: str,
    top_col: Tuple[int, int, int],
    mid_col: Tuple[int, int, int],
    bot_col: Tuple[int, int, int],
    tracking: int = 3,
    flared_cap: bool = True,
) -> Tuple[pygame.Surface, int]:
    """Render a Gothic drop-cap segment with flared upper-left horn & vertical gradient."""
    white = (255, 255, 255)
    cap_pad_x = int(font_cap.get_height() * 0.22) if flared_cap else 0
    cap_pad_top = int(font_cap.get_height() * 0.14) if flared_cap else 0

    cap_raw = font_cap.render(first_ch, True, white)
    rest_raw = _render_tracked_text(font_rest, rest_text, white, tracking=tracking) if rest_text else None

    # Find exact top-left ink corner of cap_raw so any Gothic serif spur merges seamlessly
    ink_x, ink_y = 0, 0
    found_ink = False
    cw_raw, ch_raw = cap_raw.get_size()
    for py in range(ch_raw):
        for px in range(cw_raw // 2):
            if cap_raw.get_at((px, py)).a > 128:
                ink_x, ink_y = px, py
                found_ink = True
                break
        if found_ink:
            break

    cap_asc = font_cap.get_ascent()
    rest_asc = font_rest.get_ascent()
    baseline_y = cap_pad_top + cap_asc
    cap_y = cap_pad_top
    rest_y = baseline_y - rest_asc

    total_w = cap_pad_x + cap_raw.get_width() + (tracking + rest_raw.get_width() if rest_raw else 0)
    total_h = max(cap_y + cap_raw.get_height(), (rest_y + rest_raw.get_height()) if rest_raw else 0) + 2

    canvas = pygame.Surface((max(1, total_w), max(1, total_h)), pygame.SRCALPHA)
    canvas.blit(cap_raw, (cap_pad_x, cap_y))

    # Sleek, needle-sharp Cinzel-Decorative spur tapering seamlessly from the top-left serif
    if flared_cap and found_ink and first_ch in ("M", "T"):
        sx = cap_pad_x + ink_x
        sy = cap_y + ink_y
        spur_w = max(8, int(font_cap.get_height() * 0.16))
        spur_h = max(6, int(font_cap.get_height() * 0.13))
        tip = (max(0, sx - spur_w), max(0, sy - spur_h))
        pts = [
            tip,
            (sx + 4, sy + 1),
            (sx + 2, sy + max(3, spur_h // 2)),
            (max(0, sx - int(spur_w * 0.42)), sy - int(spur_h * 0.35)),
        ]
        pygame.draw.polygon(canvas, (255, 255, 255, 255), pts)

    if rest_raw is not None:
        canvas.blit(rest_raw, (cap_pad_x + cap_raw.get_width() + tracking, rest_y))

    shaded = _apply_vertical_gradient(canvas, top_col, mid_col, bot_col)
    return shaded, cap_pad_x


class TitleCard:
    """Worn Georgia serif title with interior-masked distress, fade-in, and micro-glitch."""

    def __init__(self, pos: Tuple[int, int]) -> None:
        self.desktop_pos = pos
        self.mobile_pos = (24, 48)
        self.pos = pos
        self.is_mobile: bool = False
        self.alpha: float = 0.0
        self._glitch_cooldown: float = 4.5
        self._glitch_timer: float = 0.0
        self._glitch_dx: int = 0
        self._rng = random.Random(303)
        self._cached_surface = self._build_distressed_title(mobile=False)
        self._cached_mobile_surface: Optional[pygame.Surface] = None

    def set_mobile(self, is_mobile: bool) -> None:
        self.is_mobile = is_mobile
        self.pos = self.mobile_pos if is_mobile else self.desktop_pos
        if is_mobile and self._cached_mobile_surface is None:
            self._cached_mobile_surface = self._build_distressed_title(mobile=True)

    def _build_distressed_title(self, mobile: bool = False) -> pygame.Surface:
        cap_sz = 46 if mobile else 72
        rest_sz = 36 if mobile else 56
        undead_sz = 39 if mobile else 60
        font_cap = _load_display_title_font(cap_sz, bold=True)
        font_rest = _load_display_title_font(rest_sz, bold=True)
        font_undead = _load_display_title_font(undead_sz, bold=True)
        font_tag = _load_subtitle_sans_font(10 if mobile else 13, bold=True)

        track = 2 if mobile else 3
        ivory_cols = ((246, 242, 236), (222, 216, 208), (154, 148, 140))
        blood_cols = ((222, 44, 48), (180, 26, 30), (112, 14, 18))

        # Line 1: drop-cap "M" + "AZE OF" (aged silver-ivory)
        w1, w1_pad = _render_gothic_segment(font_cap, font_rest, "M", "AZE OF", *ivory_cols, tracking=track, flared_cap=True)

        # Line 2: drop-cap "T" + "HE" (ivory) + "  " + "UNDEAD" (deep blood-red metallic)
        w2_the, w2_pad = _render_gothic_segment(font_cap, font_rest, "T", "HE", *ivory_cols, tracking=track, flared_cap=True)
        w2_undead, _ = _render_gothic_segment(font_undead, font_undead, "U", "NDEAD", *blood_cols, tracking=track, flared_cap=False)

        gap_words = 14 if mobile else 22
        line2_w = w2_the.get_width() + gap_words + w2_undead.get_width()
        line2_h = max(w2_the.get_height(), w2_undead.get_height())
        line2_surf = pygame.Surface((line2_w, line2_h), pygame.SRCALPHA)
        line2_surf.blit(w2_the, (0, 0))
        undead_y = w2_the.get_height() - w2_undead.get_height()
        line2_surf.blit(w2_undead, (w2_the.get_width() + gap_words, max(0, undead_y)))

        # Center Line 1 optically above Line 2
        align_x1 = max(10, (line2_w - w1.get_width()) // 2 - (4 if not mobile else 2))
        align_x2 = 8

        tag_text = "ESCAPE THE DARKNESS. SURVIVE THE MAZE."
        tag = _render_tracked_text(
            font_tag,
            tag_text,
            (226, 224, 220),
            tracking=1 if mobile else 3,
        )

        content_w = max(align_x1 + w1.get_width(), align_x2 + line2_w, tag.get_width()) + 24
        y1 = 4
        y2 = y1 + w1.get_height() - (6 if mobile else 10)
        div_y = y2 + line2_h + (12 if mobile else 16)
        tag_y = div_y + (16 if mobile else 20)
        total_h = tag_y + tag.get_height() + 12

        surf = pygame.Surface((content_w, total_h), pygame.SRCALPHA)

        # Subtle dark drop shadow behind carved letters
        shad1 = _apply_vertical_gradient(w1, (6, 4, 5), (6, 4, 5), (6, 4, 5))
        shad2 = _apply_vertical_gradient(line2_surf, (8, 3, 4), (8, 3, 4), (8, 3, 4))
        surf.blit(shad1, (align_x1 + 2, y1 + 3))
        surf.blit(shad2, (align_x2 + 2, y2 + 3))

        # Subtle crimson aura behind "UNDEAD" only
        undead_glow = _apply_vertical_gradient(w2_undead, (195, 28, 34), (160, 20, 24), (120, 14, 18))
        undead_glow.set_alpha(46)
        surf.blit(undead_glow, (align_x2 + w2_the.get_width() + gap_words, y2 + max(0, undead_y)))

        # Crisp main title layers with faint stone texture inside letters
        text_layer = pygame.Surface((content_w, total_h), pygame.SRCALPHA)
        text_layer.blit(w1, (align_x1, y1))
        text_layer.blit(line2_surf, (align_x2, y2))

        wear_mask = pygame.Surface((content_w, total_h), pygame.SRCALPHA)
        wear_mask.fill((255, 255, 255, 255))
        rng = random.Random(515)
        for _ in range(75):
            sx = rng.randint(6, content_w - 10)
            sy = rng.randint(y1, y2 + line2_h)
            pygame.draw.line(
                wear_mask,
                (255, 255, 255, rng.randint(226, 246)),
                (sx, sy),
                (sx + rng.randint(-6, 6), sy + rng.randint(-2, 2)),
                1,
            )
        text_layer.blit(wear_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(text_layer, (0, 0))

        # Centered symmetrical tapered crimson divider + 4-point Gothic compass diamond
        span_center = align_x2 + line2_w // 2
        div_half = min(content_w // 2 - 12, (line2_w // 2) + (4 if mobile else 12))
        for dx in range(-div_half, div_half + 1):
            t = 1.0 - abs(dx) / max(1, div_half)
            alpha = int(215 * (t ** 1.25))
            if alpha > 2:
                surf.set_at((span_center + dx, div_y), (188, 28, 34, alpha))
                surf.set_at((span_center + dx, div_y + 1), (138, 18, 24, alpha // 2))

        # Ornate crimson diamond emblem centered on the divider
        d_rad = 6 if mobile else 8
        diamond = [
            (span_center, div_y - d_rad),
            (span_center + d_rad, div_y),
            (span_center, div_y + d_rad),
            (span_center - d_rad, div_y),
        ]
        pygame.draw.polygon(surf, (186, 28, 34, 235), diamond)
        inner_r = max(2, d_rad // 2)
        pygame.draw.polygon(
            surf,
            (12, 8, 10, 240),
            [
                (span_center, div_y - inner_r),
                (span_center + inner_r, div_y),
                (span_center, div_y + inner_r),
                (span_center - inner_r, div_y),
            ],
        )
        pygame.draw.circle(surf, (235, 65, 70, 240), (span_center, div_y), 1)

        # Wide-tracked uppercase subtitle centered cleanly under the emblem
        tag_x = max(8, span_center - tag.get_width() // 2)
        surf.blit(tag, (tag_x, tag_y))
        return surf

    def reset(self) -> None:
        self.alpha = 0.0
        self._glitch_cooldown = 4.5
        self._glitch_timer = 0.0
        self._glitch_dx = 0

    def update(self, dt: float, target_alpha: float) -> None:
        self.alpha += (target_alpha - self.alpha) * min(1.0, dt * 3.5)

        if self._glitch_timer > 0.0:
            self._glitch_timer -= dt
            self._glitch_dx = self._rng.choice((-2, -1, 1, 2, 0))
            if self._glitch_timer <= 0.0:
                self._glitch_dx = 0
                self._glitch_cooldown = self._rng.uniform(5.0, 9.5)
        else:
            self._glitch_cooldown -= dt
            if self._glitch_cooldown <= 0.0 and self.alpha > 0.85:
                self._glitch_timer = self._rng.uniform(0.07, 0.14)

    def draw(self, surface: pygame.Surface) -> None:
        if self.alpha <= 0.01:
            return
        base_surf = (
            self._cached_mobile_surface
            if self.is_mobile and self._cached_mobile_surface is not None
            else self._cached_surface
        )
        x, y = self.pos
        if self.alpha >= 0.99 and self._glitch_dx == 0:
            surface.blit(base_surf, (x, y))
            return

        img = base_surf.copy()
        img.set_alpha(int(255 * _clamp(self.alpha)))
        if self._glitch_dx != 0:
            ghost = base_surf.copy()
            ghost.fill((170, 22, 26, 75), special_flags=pygame.BLEND_RGBA_MULT)
            ghost.set_alpha(int(110 * _clamp(self.alpha)))
            surface.blit(ghost, (x - self._glitch_dx, y + 1))
        surface.blit(img, (x + self._glitch_dx, y))


class MenuList:
    """Boxless vertical menu list with eased shift-right highlight and blood-red line."""

    def __init__(self, origin: Tuple[int, int]) -> None:
        self.desktop_origin = origin
        self.mobile_origin = (32, 488)
        self.origin = origin
        self.is_mobile: bool = False
        self.items: List[Tuple[str, str]] = [
            ("Start Game", "ALGORITHM_LAB"),
            ("Pathfinding Lab", "VISUALIZER"),
            ("How to Play", "HOW_TO_PLAY"),
            ("Settings", "SETTINGS_FROM_MENU"),
            ("Exit", "QUIT"),
        ]
        self.selected_index: int = 0
        self.alpha: float = 0.0
        self.item_spacing: int = 58
        self._font = _load_menu_serif_font(31, bold=False)
        self._font_active = _load_menu_serif_font(33, bold=True)
        self._anim_weights: List[float] = [1.0 if i == 0 else 0.0 for i in range(len(self.items))]
        self._hit_rects: List[pygame.Rect] = self._build_hit_rects()
        self._active_glow = self._build_active_glow()
        self._chevron_tex = self._build_chevron_tex()
        self._divider_tex = self._build_tapered_divider(290)
        self._text_cache: dict[tuple[str, bool, Tuple[int, int, int]], pygame.Surface] = {}

    def _get_item_surface(self, label: str, is_bold: bool, color: Tuple[int, int, int]) -> pygame.Surface:
        key = (label, is_bold, color)
        surf = self._text_cache.get(key)
        if surf is None:
            if len(self._text_cache) >= 96:
                self._text_cache.clear()
            font = self._font_active if is_bold else self._font
            surf = _render_tracked_text(font, label, color, tracking=1)
            self._text_cache[key] = surf
        return surf

    def _build_chevron_tex(self) -> pygame.Surface:
        """Build sharp deep-red beveled chevron '>' with subtle crimson outer glow."""
        cw, ch = 36, 36
        surf = pygame.Surface((cw, ch), pygame.SRCALPHA)
        pts = [(11, 9), (24, 18), (11, 27), (15, 18)]
        # Soft outer bloom behind arrowhead
        glow = pygame.Surface((cw, ch), pygame.SRCALPHA)
        for rad, alpha in ((11, 32), (8, 52), (5, 78)):
            pygame.draw.circle(glow, (220, 28, 34, alpha), (17, 18), rad)
        surf.blit(glow, (0, 0))
        pygame.draw.polygon(surf, (228, 36, 44, 255), pts)
        pygame.draw.line(surf, (255, 110, 115, 220), (11, 9), (23, 18), 1)
        return surf

    def _build_tapered_divider(self, width: int) -> pygame.Surface:
        """Build tapered crimson glow divider matching the reference menu underline."""
        bar = pygame.Surface((width, 9), pygame.SRCALPHA)
        mid = width * 0.36
        for x in range(width):
            dist = abs(x - mid) / (width * 0.64)
            t = max(0.0, 1.0 - dist) ** 1.35
            if t > 0.01:
                bar.set_at((x, 4), (210, 32, 38, int(230 * t)))
                bar.set_at((x, 3), (175, 24, 30, int(90 * t)))
                bar.set_at((x, 5), (175, 24, 30, int(90 * t)))
                bar.set_at((x, 2), (140, 18, 22, int(35 * t)))
                bar.set_at((x, 6), (140, 18, 22, int(35 * t)))
        return bar

    def _build_active_glow(self) -> pygame.Surface:
        """Build a very subtle atmospheric horizontal crimson/amber bloom for active item."""
        gw, gh = 260, 44
        small = pygame.Surface((65, 11), pygame.SRCALPHA)
        for y in range(11):
            ny = (y - 5.0) / 5.0
            for x in range(65):
                nx = (x - 32.0) / 32.0
                d = math.hypot(nx * 0.85, ny * 1.15)
                if d < 1.0:
                    fall = (0.5 + 0.5 * math.cos(math.pi * d)) ** 2.0
                    a = int(34 * fall)
                    if a > 0:
                        small.set_at((x, y), (*TITLE_BLOOD_RED, a))
        return pygame.transform.smoothscale(small, (gw, gh))

    def _build_hit_rects(self) -> List[pygame.Rect]:
        ox, oy = self.origin
        w = 340 if self.is_mobile else 290
        return [
            pygame.Rect(ox - 12, oy + i * self.item_spacing - 8, w, 48)
            for i in range(len(self.items))
        ]

    def set_mobile(self, is_mobile: bool) -> None:
        if self.is_mobile == is_mobile:
            return
        self.is_mobile = is_mobile
        self.origin = self.mobile_origin if is_mobile else self.desktop_origin
        self.item_spacing = 54 if is_mobile else 58
        self._hit_rects = self._build_hit_rects()

    def reset(self) -> None:
        self.selected_index = 0
        self.alpha = 0.0
        self._anim_weights = [1.0 if i == 0 else 0.0 for i in range(len(self.items))]

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_index = (self.selected_index - 1) % len(self.items)
                ctx.sound.play("menu_move")
                return None
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_index = (self.selected_index + 1) % len(self.items)
                ctx.sound.play("menu_move")
                return None
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                ctx.sound.play("flashlight_click")
                return self.items[self.selected_index][1]
            if event.key == pygame.K_l:
                ctx.sound.play("menu_move")
                return "ALGORITHM_LAB"
            if event.key == pygame.K_v:
                ctx.sound.play("menu_move")
                return "VISUALIZER"
            if event.key == pygame.K_h:
                ctx.sound.play("menu_move")
                return "HOW_TO_PLAY"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, rect in enumerate(self._hit_rects):
                if rect.collidepoint(event.pos):
                    self.selected_index = idx
                    ctx.sound.play("flashlight_click")
                    return self.items[idx][1]
        return None

    def update(self, dt: float, mouse_pos: Tuple[int, int], target_alpha: float, ctx: ScreenContext) -> None:
        self.alpha += (target_alpha - self.alpha) * min(1.0, dt * 4.0)

        for idx, rect in enumerate(self._hit_rects):
            if rect.collidepoint(mouse_pos) and idx != self.selected_index:
                self.selected_index = idx
                ctx.sound.play("menu_move")
                break

        rate = min(1.0, dt * 11.0)
        for i in range(len(self.items)):
            target = 1.0 if i == self.selected_index else 0.0
            self._anim_weights[i] += (target - self._anim_weights[i]) * rate

    def draw(self, surface: pygame.Surface) -> None:
        if self.alpha <= 0.02:
            return

        ox, oy = self.origin
        for i, (label, _) in enumerate(self.items):
            w = self._anim_weights[i]
            shift_x = int(20.0 * _ease_out_cubic(w))
            y = oy + i * self.item_spacing

            r = int(MENU_DIM_TEXT[0] + (MENU_OFF_WHITE[0] - MENU_DIM_TEXT[0]) * w)
            g = int(MENU_DIM_TEXT[1] + (MENU_OFF_WHITE[1] - MENU_DIM_TEXT[1]) * w)
            b = int(MENU_DIM_TEXT[2] + (MENU_OFF_WHITE[2] - MENU_DIM_TEXT[2]) * w)

            txt_surf = self._get_item_surface(label, w > 0.5, (r, g, b))
            if self.alpha < 0.99:
                txt_surf = txt_surf.copy()
                txt_surf.set_alpha(int(255 * _clamp(self.alpha)))

            draw_x = ox + shift_x

            # Very subtle glow behind the active menu option
            if w > 0.08:
                glow = self._active_glow.copy()
                glow.set_alpha(int(255 * w * _clamp(self.alpha)))
                surface.blit(glow, (draw_x - 24, y + txt_surf.get_height() // 2 - glow.get_height() // 2))

            # Glowing deep-red chevron '>' beside the active option
            if w > 0.05:
                chev = self._chevron_tex.copy()
                chev.set_alpha(int(255 * _ease_out_cubic(w) * _clamp(self.alpha)))
                cx_off = int(-34 + 4 * (1.0 - _ease_out_cubic(w)))
                cy_mid = y + txt_surf.get_height() // 2 - chev.get_height() // 2
                surface.blit(chev, (draw_x + cx_off, cy_mid))

            surface.blit(txt_surf, (draw_x, y))

            # Tapered crimson glow divider below active option (and faint bottom anchor on Exit)
            if w > 0.04:
                div = self._divider_tex.copy()
                div.set_alpha(int(255 * _ease_out_cubic(w) * _clamp(self.alpha)))
                surface.blit(div, (draw_x - 24, y + txt_surf.get_height() + 2))
            elif i == len(self.items) - 1:
                div_dim = self._divider_tex.copy()
                div_dim.set_alpha(int(72 * _clamp(self.alpha)))
                surface.blit(div_dim, (draw_x - 10, y + txt_surf.get_height() + 2))


class MainMenuScreen(BaseScreen):
    """Perspective dark maze corridor main menu with survivor, zombies, fog & audio."""

    VANISHING_PT: Tuple[int, int] = (935, 390)
    SURVIVOR_POS: Tuple[int, int] = (835, 760)
    FLASHLIGHT_ORIGIN: Tuple[float, float] = (878.0, 678.0)

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.intro_time: float = 0.0
        self._click_played: bool = False
        self._pending_nav: Optional[str] = None
        self._exit_fade: float = 0.0

        self.fog = Fog()
        self.particles = Particles()
        self.flashlight = Flashlight(self.FLASHLIGHT_ORIGIN)
        self.title_card = TitleCard((88, 128))
        self.menu_list = MenuList((92, 404))

        self._heartbeat_timer: float = 1.0
        self._rng = random.Random(707)

        # Hidden zombies/ghosts lurking along the receding corridor (sorted back-to-front)
        self._zombies = [
            {"x": 848.0, "y": 444.0, "scale": 0.34, "phase": 1.3, "tilt": 0.18},
            {"x": 968.0, "y": 465.0, "scale": 0.42, "phase": 0.4, "tilt": -0.14},
            {"x": 1044.0, "y": 478.0, "scale": 0.50, "phase": 3.1, "tilt": 0.15},
            {"x": 772.0, "y": 488.0, "scale": 0.56, "phase": 2.1, "tilt": 0.16},
            {"x": 1126.0, "y": 532.0, "scale": 0.72, "phase": 4.0, "tilt": -0.12},
        ]

        # Pre-baked dark base & lit-delta half-res layer for smooth Gaussian lighting
        self._dark_corridor, self._lit_delta_half = self._build_corridor_layers()
        self._vignette = self._build_vignette()
        self._grain_tile = self._build_film_grain()
        self._mobile_scene_buf: Optional[pygame.Surface] = None
        self._mobile_vignette: Optional[pygame.Surface] = None

    def _map_mouse_for_scene(self, pos: Tuple[int, int], ctx: ScreenContext) -> Tuple[int, int]:
        if not ctx.is_mobile:
            return pos
        # Crop (585, 0, 600, 900) scaled to (540, 960)
        mx, my = pos
        return (int(585 + mx * (600.0 / 540.0)), int(my * (900.0 / 960.0)))

    def on_enter(self, ctx: ScreenContext) -> None:
        self.anim_time = 0.0
        self.intro_time = 0.0
        self._click_played = False
        self._pending_nav = None
        self._exit_fade = 0.0
        self._heartbeat_timer = 1.1
        self.flashlight.reset()
        self.title_card.reset()
        self.menu_list.reset()

    def _build_corridor_layers(self) -> Tuple[pygame.Surface, pygame.Surface]:
        """Bake dark base corridor and warm-amber weathered masonry/puddle lit delta."""
        dark = self._render_corridor_pass(lit=False)
        lit = self._render_corridor_pass(lit=True)

        # Compute lit - dark delta and downscale to half-res for 60 FPS lightmap multiply
        delta = lit.copy()
        delta.blit(dark, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
        delta_half = pygame.transform.smoothscale(delta, (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        return dark, delta_half

    def _render_corridor_pass(self, lit: bool) -> pygame.Surface:
        """Render the perspective maze corridor either in ambient dark or warm-lit detail."""
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        vx, vy = self.VANISHING_PT
        rng = random.Random(404)

        if lit:
            bg = (16, 13, 12)
            ceil_col = (22, 18, 15)
            floor_col = (44, 34, 24)
            wall_col = (52, 39, 27)
            seam_col = (28, 20, 14)
            rib_col = (74, 54, 35)
            alcove_col = (10, 9, 11)
            stain_col = (26, 20, 15)
            cable_col = (18, 15, 14)
        else:
            bg = MENU_BG_BASE
            ceil_col = (4, 6, 10)
            floor_col = (8, 11, 17)
            wall_col = (10, 14, 21)
            seam_col = (7, 10, 16)
            rib_col = (15, 21, 31)
            alcove_col = (4, 6, 9)
            stain_col = (6, 9, 14)
            cable_col = (5, 7, 11)

        surf.fill(bg)

        # Main perspective ceiling, floor, left & right walls
        pygame.draw.polygon(surf, ceil_col, [(0, 0), (SCREEN_WIDTH, 0), (vx + 60, vy - 55), (vx - 60, vy - 55)])
        pygame.draw.polygon(
            surf,
            floor_col,
            [(0, SCREEN_HEIGHT), (SCREEN_WIDTH, SCREEN_HEIGHT), (vx + 60, vy + 70), (vx - 60, vy + 70)],
        )
        pygame.draw.polygon(surf, wall_col, [(0, 0), (vx - 60, vy - 55), (vx - 60, vy + 70), (0, SCREEN_HEIGHT)])
        pygame.draw.polygon(
            surf,
            wall_col,
            [(SCREEN_WIDTH, 0), (vx + 60, vy - 55), (vx + 60, vy + 70), (SCREEN_WIDTH, SCREEN_HEIGHT)],
        )

        # Perspective masonry horizontal courses converging toward vanishing point
        for k in range(1, 7):
            frac = k / 7.0
            ly0 = int(SCREEN_HEIGHT * frac)
            ly1 = int((vy - 55) + 125 * frac)
            pygame.draw.line(surf, seam_col, (0, ly0), (vx - 60, ly1), 1)
            pygame.draw.line(surf, seam_col, (SCREEN_WIDTH, ly0), (vx + 60, ly1), 1)

        # Perspective ribs, floor stone joints, damp baseboard stains & side-maze alcoves
        depths = [0.16, 0.34, 0.52, 0.68, 0.81, 0.91]
        for idx, t in enumerate(depths):
            lx = int((vx - 60) * t)
            rx = int(SCREEN_WIDTH + ((vx + 60) - SCREEN_WIDTH) * t)
            ty = int((vy - 55) * t)
            by = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t)

            pygame.draw.line(surf, rib_col, (lx, ty), (lx, by), max(1, 3 - idx // 2))
            pygame.draw.line(surf, rib_col, (rx, ty), (rx, by), max(1, 3 - idx // 2))
            pygame.draw.line(surf, seam_col, (lx, by), (rx, by), 1)
            pygame.draw.line(surf, seam_col, (lx, ty), (rx, ty), 1)

            # Side-maze alcove openings
            if idx in (1, 3):
                t2 = depths[idx + 1]
                lx2 = int((vx - 60) * t2)
                ty2 = int((vy - 55) * t2)
                by2 = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t2)
                pygame.draw.polygon(surf, alcove_col, [(lx, ty + 18), (lx2, ty2 + 12), (lx2, by2), (lx, by)])
            if idx in (2, 4) and idx + 1 < len(depths):
                t2 = depths[idx + 1]
                rx2 = int(SCREEN_WIDTH + ((vx + 60) - SCREEN_WIDTH) * t2)
                ty2 = int((vy - 55) * t2)
                by2 = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * t2)
                pygame.draw.polygon(surf, alcove_col, [(rx, ty + 18), (rx2, ty2 + 12), (rx2, by2), (rx, by)])

        # Soft weathered damp stains along wall bases (feathered alpha, no hard dots)
        stain_layer = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for _ in range(16):
            dt = rng.uniform(0.15, 0.85)
            side = rng.choice((-1, 1))
            bx = int((vx - 60) * dt) if side < 0 else int(SCREEN_WIDTH + ((vx + 60) - SCREEN_WIDTH) * dt)
            by = int(SCREEN_HEIGHT + ((vy + 70) - SCREEN_HEIGHT) * dt)
            rw = int(rng.randint(36, 84) * (1.0 - dt * 0.5))
            rh = int(rng.randint(24, 62) * (1.0 - dt * 0.5))
            pygame.draw.ellipse(stain_layer, (*stain_col, 75), pygame.Rect(bx - rw // 2, by - rh, rw, rh))
        surf.blit(stain_layer, (0, 0))

        # Jagged floor cracks
        crack_sets = [
            [(640, 740), (705, 705), (735, 682), (790, 675)],
            [(985, 635), (1035, 610), (1068, 616), (1125, 590)],
            [(850, 520), (885, 505), (902, 492)],
        ]
        for pts in crack_sets:
            pygame.draw.lines(surf, seam_col, False, pts, 2 if lit else 1)

        # Subtle dark floor puddle catching warm light reflection
        puddle_pts = [(880, 618), (948, 598), (1026, 608), (1048, 632), (985, 646), (902, 640)]
        pygame.draw.polygon(surf, (64, 52, 38) if lit else (7, 10, 16), puddle_pts)
        if lit:
            pygame.draw.lines(surf, (116, 88, 56), False, [(918, 612), (975, 608), (1018, 618)], 2)

        # Asymmetrical hanging ceiling cables/wires breaking clean geometry
        cables = [
            [(620, 82), (690, 195), (765, 222), (835, 168)],
            [(1035, 130), (1095, 248), (1175, 268), (1260, 175)],
            [(845, 210), (868, 286), (898, 295), (928, 240)],
        ]
        for c_pts in cables:
            pygame.draw.lines(surf, cable_col, False, c_pts, 2)

        # Far-end wall & ajar heavy doorway spilling crooked light across the far floor
        far_rect = pygame.Rect(vx - 60, vy - 55, 120, 125)
        pygame.draw.rect(surf, (4, 6, 10), far_rect)

        # Softly tapered warm light spilling onto the far stone floor + wet floor shimmer
        spill_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        spill_base = (182, 146, 94) if lit else (128, 102, 68)
        for step in range(7):
            reach = 48 + step * 38
            alpha = max(6, 56 - step * 8)
            pygame.draw.polygon(
                spill_surf,
                (*spill_base, alpha),
                [
                    (vx + 1, vy + 64),
                    (vx + 13, vy + 64),
                    (vx + 36 + step * 11, vy + 64 + reach),
                    (vx - 14 - step * 6, vy + 64 + reach),
                ],
            )
        surf.blit(spill_surf, (0, 0))
        # Door frame + bright warm doorway slit
        frame_rect = pygame.Rect(vx - 14, vy - 18, 28, 82)
        pygame.draw.rect(surf, (18, 17, 18), frame_rect)
        pygame.draw.polygon(
            surf,
            (224, 192, 134) if not lit else (245, 214, 152),
            [(vx + 3, vy - 14), (vx + 13, vy - 16), (vx + 13, vy + 64), (vx + 3, vy + 62)],
        )
        # Heavy door panel swung slightly inward
        pygame.draw.polygon(
            surf,
            (14, 16, 22) if not lit else (34, 28, 22),
            [(vx - 12, vy - 16), (vx + 5, vy - 11), (vx + 5, vy + 61), (vx - 12, vy + 64)],
        )

        # Soft distant doorway haze
        glow_surf = pygame.Surface((150, 150), pygame.SRCALPHA)
        for gr in range(7):
            rad = 64 - gr * 8
            pygame.draw.circle(glow_surf, (150, 126, 92, 3 + gr * 2), (75, 75), rad)
        surf.blit(glow_surf, (vx - 70, vy - 56))
        return surf

    def _build_vignette(self) -> pygame.Surface:
        vig = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for i in range(11):
            pad = i * 26
            alpha = int(165 * (1.0 - i / 11.0) ** 1.8)
            rect = pygame.Rect(pad, pad, SCREEN_WIDTH - pad * 2, SCREEN_HEIGHT - pad * 2)
            if rect.width > 40 and rect.height > 40:
                pygame.draw.rect(vig, (2, 3, 6, alpha), rect, width=32)
        return vig

    def _build_film_grain(self) -> pygame.Surface:
        rng = random.Random(88)
        tile = pygame.Surface((256, 256), pygame.SRCALPHA)
        for _ in range(1800):
            gx = rng.randrange(0, 256)
            gy = rng.randrange(0, 256)
            v = rng.randint(180, 255)
            tile.set_at((gx, gy), (v, v, v, rng.randint(6, 14)))
        return tile

    def _draw_hidden_zombies(
        self,
        surface: pygame.Surface,
        global_alpha: float,
        sway_x: float = 0.0,
        sway_y: float = 0.0,
    ) -> float:
        """Draw asymmetrical zombie silhouettes inside the beam with pulsing faint red eyes."""
        max_threat = 0.0
        for z in self._zombies:
            zx = z["x"] + sway_x * (0.4 + z["scale"] * 0.4)
            zy = z["y"] + sway_y * 0.6
            sc = z["scale"]
            lit = self.flashlight.illumination_at(zx, zy)
            max_threat = max(max_threat, lit)

            sway = math.sin(self.anim_time * 1.2 + z["phase"]) * 4.5 * sc
            px = int(zx + sway)
            py = int(zy)
            tilt = z["tilt"]

            # Body silhouette visible strictly inside flashlight cone
            body_alpha = int(242 * (lit ** 1.05) * global_alpha)
            if body_alpha > 6:
                zw = int(165 * sc)
                zh = int(240 * sc)
                z_surf = pygame.Surface((zw, zh), pygame.SRCALPHA)
                cx = zw // 2
                hx = int(cx + tilt * 34 * sc)

                # Crooked hunched shoulders, tattered hem & asymmetrical reaching arm
                torso = [
                    (cx - int(42 * sc), zh),
                    (cx - int(62 * sc), int(146 * sc)),
                    (cx - int(54 * sc), int(76 * sc)),
                    (cx - int(24 * sc), int(48 * sc)),
                    (cx + int(16 * sc), int(42 * sc)),
                    (cx + int(50 * sc), int(62 * sc)),
                    (cx + int(68 * sc), int(128 * sc)),
                    (cx + int(56 * sc), int(154 * sc)),
                    (cx + int(44 * sc), zh),
                ]
                pygame.draw.polygon(z_surf, (8, 9, 13, body_alpha), torso)

                # Asymmetrical cocked skull/head
                head_pts = [
                    (hx - int(17 * sc), int(14 * sc)),
                    (hx + int(4 * sc), int(4 * sc)),
                    (hx + int(20 * sc), int(18 * sc)),
                    (hx + int(16 * sc), int(46 * sc)),
                    (hx - int(12 * sc), int(48 * sc)),
                ]
                pygame.draw.polygon(z_surf, (12, 13, 18, body_alpha), head_pts)

                # Subtle warm rim highlight only on shoulder edge facing the flashlight
                pygame.draw.line(
                    z_surf,
                    (*MENU_AMBER_WARM, int(body_alpha * 0.34)),
                    (cx - int(24 * sc), int(48 * sc)),
                    (cx - int(54 * sc), int(76 * sc)),
                    max(1, int(2 * sc)),
                )
                surface.blit(z_surf, (px - cx, py - int(32 * sc)))

            # Faint blood-red eyes appearing and fading in the dark
            blink = max(0.0, math.sin(self.anim_time * 0.85 + z["phase"]) * 0.55 + 0.35)
            eye_alpha = int((85 * blink + 170 * lit) * global_alpha)
            if eye_alpha > 8:
                hx_off = int(tilt * 34 * sc)
                eye_y = py - int(10 * sc)
                eye_dx = max(3, int(6.5 * sc))
                er = max(1, int(2.1 * sc))
                eye_surf = pygame.Surface((eye_dx * 4 + 10, 14), pygame.SRCALPHA)
                pygame.draw.circle(eye_surf, (*MENU_BLOOD_RED, min(230, eye_alpha)), (eye_dx + 5, 7), er)
                pygame.draw.circle(eye_surf, (*MENU_BLOOD_RED, min(230, eye_alpha)), (eye_dx * 3 + 5, 7), er)
                surface.blit(eye_surf, (px + hx_off - eye_dx * 2 - 5, eye_y - 7))

        return max_threat

    def _draw_survivor_from_behind(
        self,
        surface: pygame.Surface,
        global_alpha: float,
        sway_x: float = 0.0,
        sway_y: float = 0.0,
    ) -> None:
        """Draw organic hooded survivor silhouette with visible flashlight barrel."""
        if global_alpha <= 0.02:
            return

        sx = int(self.SURVIVOR_POS[0] + sway_x * 1.15)
        sy = int(self.SURVIVOR_POS[1] + sway_y * 1.15)
        eff = self.flashlight.effective_power

        fig = pygame.Surface((280, 280), pygame.SRCALPHA)
        cx = 124
        a = int(250 * global_alpha)

        # Draped asymmetric hooded coat & shoulder folds seen from behind
        coat = [
            (cx - 78, 280),
            (cx - 64, 152),
            (cx - 52, 118),
            (cx - 24, 102),
            (cx + 28, 100),
            (cx + 58, 124),
            (cx + 76, 178),
            (cx + 80, 280),
        ]
        pygame.draw.polygon(fig, (8, 10, 15, a), coat)

        # Hood / tousled head contour (asymmetrical, not a clean oval)
        head_pts = [
            (cx - 26, 98),
            (cx - 28, 66),
            (cx - 14, 48),
            (cx + 12, 46),
            (cx + 26, 62),
            (cx + 24, 96),
        ]
        pygame.draw.polygon(fig, (11, 14, 20, a), head_pts)
        # Hood collar fold
        pygame.draw.polygon(
            fig,
            (15, 19, 27, a),
            [(cx - 32, 106), (cx - 18, 92), (cx + 18, 90), (cx + 34, 108), (cx, 118)],
        )

        # Raised right arm + visible cylindrical flashlight barrel pointing toward aim
        hand_x = int(self.FLASHLIGHT_ORIGIN[0] + sway_x - (sx - cx))
        hand_y = int(self.FLASHLIGHT_ORIGIN[1] + sway_y - (sy - 148))
        pygame.draw.line(fig, (12, 15, 21, a), (cx + 38, 134), (hand_x - 6, hand_y + 10), 17)

        # Flashlight barrel oriented along beam angle
        ang = self.flashlight.angle
        bx0 = hand_x - int(math.cos(ang) * 16)
        by0 = hand_y - int(math.sin(ang) * 16)
        pygame.draw.line(fig, (26, 30, 38, a), (bx0, by0), (hand_x, hand_y), 8)

        # Warm rim light along hood & barrel when flashlight is active
        if eff > 0.05:
            rim_a = int(90 * eff * global_alpha)
            pygame.draw.lines(fig, (*MENU_AMBER_WARM, rim_a), False, [(cx + 12, 46), (cx + 26, 62), (cx + 24, 96)], 2)
            pygame.draw.line(fig, (*MENU_AMBER_WARM, rim_a), (cx + 28, 100), (cx + 58, 124), 2)
            pygame.draw.line(fig, (*MENU_AMBER_CORE, int(130 * eff * global_alpha)), (bx0, by0), (hand_x, hand_y), 2)

        surface.blit(fig, (sx - cx, sy - 148))

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        self.menu_list.set_mobile(ctx.is_mobile)
        if self._pending_nav is not None:
            return None

        if self.intro_time < 2.2 and event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
            self.intro_time = 2.2
            self.flashlight.power = 1.0
            if not self._click_played:
                self._click_played = True
                ctx.sound.play("flashlight_click")

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and sys.platform != "emscripten":
            ctx.sound.play("flashlight_click")
            self._pending_nav = "QUIT"
            return None

        nav = self.menu_list.handle_event(event, ctx)
        if nav is not None and not (nav == "QUIT" and sys.platform == "emscripten"):
            self._pending_nav = nav
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        self.intro_time += dt

        if self._pending_nav is not None:
            self._exit_fade += dt / 0.38
            self.flashlight.power = max(0.0, 1.0 - self._exit_fade * 1.15)
            self.fog.update(dt)
            self.particles.update(dt)
            if self._exit_fade >= 1.0:
                target = self._pending_nav
                self._pending_nav = None
                return target
            return None

        if self.intro_time >= 0.45 and not self._click_played:
            self._click_played = True
            ctx.sound.play("flashlight_click")

        if self.intro_time < 0.45:
            self.flashlight.power = 0.0
        elif self.intro_time < 0.95:
            t = (self.intro_time - 0.45) / 0.50
            self.flashlight.power = _ease_out_cubic(t) * (0.45 if 0.22 < t < 0.34 else 1.0)
        else:
            self.flashlight.power = 1.0

        title_target = _clamp((self.intro_time - 0.85) / 1.15)
        menu_target = _clamp((self.intro_time - 1.55) / 0.90)

        self.title_card.set_mobile(ctx.is_mobile)
        self.menu_list.set_mobile(ctx.is_mobile)
        scene_mouse = self._map_mouse_for_scene(mouse_pos, ctx)

        self.fog.update(dt)
        self.particles.update(dt)
        self.flashlight.update(dt, scene_mouse)
        self.title_card.update(dt, title_target)
        self.menu_list.update(dt, mouse_pos, menu_target, ctx)

        threat = max(self.flashlight.illumination_at(z["x"], z["y"]) for z in self._zombies)
        if self.intro_time > 1.2:
            interval = 1.28 - 0.86 * _clamp(threat * 1.25)
            self._heartbeat_timer -= dt
            if self._heartbeat_timer <= 0.0:
                self._heartbeat_timer = interval
                ctx.sound.play("heartbeat", volume_scale=0.32 + 0.58 * threat)

        return None

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        self.title_card.set_mobile(ctx.is_mobile)
        self.menu_list.set_mobile(ctx.is_mobile)
        scene_vis = _clamp(1.0 - self._exit_fade)
        intro_vis = _clamp((self.intro_time - 0.35) / 0.35)
        global_alpha = min(scene_vis, intro_vis)

        surface.fill(MENU_BG_BASE)

        if global_alpha > 0.01:
            # Subtle 2.5px breathing camera drift (text stays pinned steady)
            sway_x = math.sin(self.anim_time * 0.7) * 2.5
            sway_y = math.cos(self.anim_time * 1.1) * 2.0

            if ctx.is_mobile:
                if self._mobile_scene_buf is None:
                    self._mobile_scene_buf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)).convert()
                if self._mobile_vignette is None:
                    vig_w, vig_h = surface.get_size()
                    self._mobile_vignette = pygame.transform.smoothscale(self._vignette, (vig_w, vig_h))
                scene_target = self._mobile_scene_buf
                scene_target.fill(MENU_BG_BASE)
            else:
                scene_target = surface

            # 1. Near-black corridor + smooth Gaussian beam-lit masonry/puddles
            scene_target.blit(self._dark_corridor, (int(sway_x), int(sway_y)))
            self.flashlight.draw_lit_surface(scene_target, self._lit_delta_half, sway_x, sway_y)

            # 2. Dusty volumetric air haze & smooth parallax fog
            self.flashlight.draw_air_haze(scene_target, sway_x, sway_y)
            self.fog.draw(scene_target, global_alpha, sway_x, sway_y)

            # 3. Hidden zombies inside beam & beam-lit dust specks
            self._draw_hidden_zombies(scene_target, global_alpha, sway_x, sway_y)
            self.particles.draw(scene_target, self.flashlight, global_alpha)

            # 4. Foreground hooded survivor seen from behind
            self._draw_survivor_from_behind(scene_target, global_alpha, sway_x, sway_y)

            if ctx.is_mobile:
                mw, mh = surface.get_size()
                cropped = scene_target.subsurface(pygame.Rect(585, 0, 600, SCREEN_HEIGHT))
                scaled_bg = pygame.transform.smoothscale(cropped, (mw, mh))
                surface.blit(scaled_bg, (0, 0))
                if self._mobile_vignette is not None:
                    surface.blit(self._mobile_vignette, (0, 0))
                # Soft left-edge dark scrim so serif menu text stays crisp on narrow portrait screens
                scrim = pygame.Surface((330, 390), pygame.SRCALPHA)
                for col_x in range(330):
                    a = int(135 * (1.0 - col_x / 330.0) ** 1.3)
                    pygame.draw.line(scrim, (4, 6, 10, a), (col_x, 0), (col_x, 390))
                surface.blit(scrim, (0, 460))
            else:
                # 5. Corner vignette & subtle film grain
                surface.blit(self._vignette, (0, 0))
                gx = self._rng.randint(-40, 0)
                gy = self._rng.randint(-40, 0)
                for x in range(gx, SCREEN_WIDTH, 256):
                    for y in range(gy, SCREEN_HEIGHT, 256):
                        surface.blit(self._grain_tile, (x, y))

            # 6. Steady worn serif title & borderless menu list
            self.title_card.draw(surface)
            self.menu_list.draw(surface)

        if global_alpha < 0.99:
            curtain = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            curtain.fill((0, 0, 0, int(255 * (1.0 - global_alpha))))
            surface.blit(curtain, (0, 0))


MenuScene = MainMenuScreen
