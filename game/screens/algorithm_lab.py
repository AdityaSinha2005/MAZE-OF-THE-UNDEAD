"""Screen 2: Dark-Corridor Algorithm & Difficulty Selection (Choose Your Hunt)."""

import math
from typing import Dict, List, Optional, Tuple
import pygame

from game.config import (
    ALGO_BFS,
    ALGO_DFS,
    DIFFICULTIES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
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
    MENU_DIM_TEXT,
    MENU_OFF_WHITE,
    _clamp,
    _ease_out_cubic,
    _load_serif_font,
)

_COOL_BLUE: Tuple[int, int, int] = (108, 178, 236)
_SLATE_MUTED: Tuple[int, int, int] = (192, 198, 208)
_GLASS_BG: Tuple[int, int, int] = (10, 14, 21)
_GLASS_BG_ACTIVE: Tuple[int, int, int] = (16, 21, 30)
_GLASS_BORDER: Tuple[int, int, int] = (48, 60, 78)


def _load_sans(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("segoeui", "arial", "calibri", "georgia"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("arial", size, bold=bold)


def _blit_crisp(
    surface: pygame.Surface,
    surf: pygame.Surface,
    pos: Tuple[int, int],
    fade: float,
) -> None:
    if fade >= 0.99:
        surface.blit(surf, pos)
    elif fade > 0.02:
        copy = surf.copy()
        copy.set_alpha(int(255 * fade))
        surface.blit(copy, pos)


class _BottomActionBar:
    """Borderless serif bottom navigation matching Main Menu, How to Play & Visualizer."""

    def __init__(self, items: List[Tuple[str, str, int]]) -> None:
        self.items = items  # (action_id, label, x)
        self.hovered_id: Optional[str] = None
        self._font = _load_serif_font(24, bold=False)
        self._font_bold = _load_serif_font(25, bold=True)
        self._weights: Dict[str, float] = {aid: 0.0 for aid, _, _ in items}
        self._rects: Dict[str, pygame.Rect] = {}
        y = SCREEN_HEIGHT - 68
        for aid, lbl, x in items:
            w, h = self._font_bold.size(lbl)
            self._rects[aid] = pygame.Rect(x - 10, y - 6, w + 24, h + 16)

    def update(self, dt: float, mouse_pos: Tuple[int, int], ctx: ScreenContext) -> None:
        prev = self.hovered_id
        self.hovered_id = None
        for aid, rect in self._rects.items():
            if rect.collidepoint(mouse_pos):
                self.hovered_id = aid
                break
        if self.hovered_id is not None and self.hovered_id != prev:
            ctx.sound.play("menu_move")

        rate = min(1.0, dt * 11.0)
        for aid in self._weights:
            target = 1.0 if (aid == self.hovered_id or aid == "START") else 0.0
            self._weights[aid] += (target - self._weights[aid]) * rate

    def hit_test(self, event: pygame.event.Event) -> Optional[str]:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for aid, rect in self._rects.items():
                if rect.collidepoint(event.pos):
                    return aid
        return None

    def draw(self, surface: pygame.Surface, fade: float) -> None:
        y = SCREEN_HEIGHT - 68
        for aid, lbl, x in self.items:
            w = self._weights[aid]
            is_hover = aid == self.hovered_id
            is_primary = aid == "START"

            base_col = (172, 180, 192)
            lit_col = MENU_AMBER_WARM if is_primary else MENU_OFF_WHITE
            r = int(base_col[0] + (lit_col[0] - base_col[0]) * w)
            g = int(base_col[1] + (lit_col[1] - base_col[1]) * w)
            b = int(base_col[2] + (lit_col[2] - base_col[2]) * w)

            font = self._font_bold if (is_hover or is_primary) else self._font
            txt = font.render(lbl, True, (r, g, b))
            shift_x = 8 if (is_hover and not is_primary) else 0
            _blit_crisp(surface, txt, (x + shift_x, y), fade)

            if is_hover or is_primary:
                line_col = MENU_BLOOD_RED if is_hover else MENU_AMBER_WARM
                line_w = int(txt.get_width() * (0.72 + 0.28 * w))
                line_surf = pygame.Surface((max(2, line_w + 4), 4), pygame.SRCALPHA)
                pygame.draw.line(
                    line_surf,
                    (*line_col, int((235 if is_hover else 180) * fade)),
                    (0, 2),
                    (line_w, 2),
                    2,
                )
                surface.blit(line_surf, (x + shift_x, y + txt.get_height() + 4))


class AlgorithmLabScreen(BaseScreen):
    """Dark horror Mission Setup: choose BFS vs DFS hunting method and difficulty."""

    MARGIN: int = 52

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.fade_time: float = 0.0
        self.lantern_x: float = 720.0
        self.lantern_y: float = 340.0
        self.hovered_card: Optional[str] = None
        self.hovered_diff: Optional[str] = None

        self.fog = Fog(seed=51)
        self._font_title = _load_serif_font(48, bold=True)
        self._font_sub = _load_sans(17, bold=False)
        self._font_sec = _load_serif_font(22, bold=True)
        self._font_card_title = _load_serif_font(28, bold=True)
        self._font_body = _load_sans(16, bold=False)
        self._font_body_bold = _load_sans(16, bold=True)
        self._font_micro = _load_sans(13, bold=True)

        self._backdrop = self._build_corridor_backdrop()
        self._vignette = self._build_vignette()
        self._lantern_tex = self._build_lantern_glow()

        card_w = (SCREEN_WIDTH - self.MARGIN * 2 - 36) // 2
        self.bfs_rect = pygame.Rect(self.MARGIN, 166, card_w, 308)
        self.dfs_rect = pygame.Rect(self.MARGIN + card_w + 36, 166, card_w, 308)

        diff_w = (SCREEN_WIDTH - self.MARGIN * 2 - 48) // 3
        self.diff_rects: Dict[str, pygame.Rect] = {
            "EASY": pygame.Rect(self.MARGIN, 548, diff_w, 98),
            "MEDIUM": pygame.Rect(self.MARGIN + diff_w + 24, 548, diff_w, 98),
            "HARD": pygame.Rect(self.MARGIN + (diff_w + 24) * 2, 548, diff_w, 98),
        }

        self.action_bar = _BottomActionBar(
            [
                ("START", "Start Mission", self.MARGIN),
                ("VISUALIZER", "Open Pathfinding Lab", 268),
                ("BACK", "Back", 548),
            ]
        )

        # Mobile 540x960 portrait layout state
        self._m_bfs_rect = pygame.Rect(24, 118, 492, 198)
        self._m_dfs_rect = pygame.Rect(24, 328, 492, 198)
        mw = (MOBILE_WIDTH - 48 - 20) // 3
        self._m_diff_rects: Dict[str, pygame.Rect] = {
            "EASY": pygame.Rect(24, 574, mw, 72),
            "MEDIUM": pygame.Rect(24 + mw + 10, 574, mw, 72),
            "HARD": pygame.Rect(24 + (mw + 10) * 2, 574, mw, 72),
        }
        self._m_action_bar = MobileActionBar(
            [("START", "Start Mission"), ("VISUALIZER", "Pathfinding Lab"), ("BACK", "Back")],
            font_size=18,
        )
        self._m_action_bar.rects = [
            pygame.Rect(24, 754, 492, 48),
            pygame.Rect(24, 814, 240, 44),
            pygame.Rect(276, 814, 240, 44),
        ]
        self._m_backdrop: Optional[pygame.Surface] = None
        self._m_vignette: Optional[pygame.Surface] = None
        self._m_font_card_sm = _load_serif_font(22, bold=True)
        self._m_font_body_sm = _load_sans(14, bold=False)

    def _current_rects(self, ctx: ScreenContext) -> Tuple[pygame.Rect, pygame.Rect, Dict[str, pygame.Rect]]:
        if ctx.is_mobile:
            return self._m_bfs_rect, self._m_dfs_rect, self._m_diff_rects
        return self.bfs_rect, self.dfs_rect, self.diff_rects

    def on_enter(self, ctx: ScreenContext) -> None:
        self.fade_time = 0.0

    def _build_corridor_backdrop(self) -> pygame.Surface:
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        surf.fill(MENU_BG_BASE)
        vx, vy = 720, 370

        pygame.draw.polygon(surf, (5, 7, 12), [(0, 0), (SCREEN_WIDTH, 0), (vx + 70, vy - 60), (vx - 70, vy - 60)])
        pygame.draw.polygon(
            surf,
            (9, 13, 20),
            [(0, SCREEN_HEIGHT), (SCREEN_WIDTH, SCREEN_HEIGHT), (vx + 70, vy + 75), (vx - 70, vy + 75)],
        )
        pygame.draw.polygon(surf, (12, 17, 26), [(0, 0), (vx - 70, vy - 60), (vx - 70, vy + 75), (0, SCREEN_HEIGHT)])
        pygame.draw.polygon(
            surf,
            (12, 17, 26),
            [(SCREEN_WIDTH, 0), (vx + 70, vy - 60), (vx + 70, vy + 75), (SCREEN_WIDTH, SCREEN_HEIGHT)],
        )

        for t in (0.18, 0.40, 0.62, 0.82):
            lx = int((vx - 70) * t)
            rx = int(SCREEN_WIDTH + ((vx + 70) - SCREEN_WIDTH) * t)
            ty = int((vy - 60) * t)
            by = int(SCREEN_HEIGHT + ((vy + 75) - SCREEN_HEIGHT) * t)
            pygame.draw.line(surf, (20, 27, 39), (lx, ty), (lx, by), 1)
            pygame.draw.line(surf, (20, 27, 39), (rx, ty), (rx, by), 1)
            pygame.draw.line(surf, (14, 19, 28), (lx, by), (rx, by), 1)

        pygame.draw.rect(surf, (4, 6, 10), pygame.Rect(vx - 70, vy - 60, 140, 135))
        pygame.draw.rect(surf, (62, 54, 42), pygame.Rect(vx + 4, vy - 16, 7, 78))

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

    def _build_lantern_glow(self) -> pygame.Surface:
        sz = 120
        small = pygame.Surface((sz, sz), pygame.SRCALPHA)
        c = sz * 0.5
        for y in range(sz):
            for x in range(sz):
                d = math.hypot(x - c, y - c) / c
                if d < 1.0:
                    falloff = (0.5 + 0.5 * math.cos(math.pi * d)) ** 1.8
                    a = int(30 * falloff)
                    if a > 0:
                        small.set_at((x, y), (*MENU_AMBER_WARM, a))
        return pygame.transform.smoothscale(small, (640, 640))

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        bfs_rect, dfs_rect, diff_rects = self._current_rects(ctx)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if bfs_rect.collidepoint(event.pos):
                ctx.run_state.algorithm = ALGO_BFS
                ctx.sound.play("flashlight_click")
                return None
            if dfs_rect.collidepoint(event.pos):
                ctx.run_state.algorithm = ALGO_DFS
                ctx.sound.play("flashlight_click")
                return None
            for diff_name, rect in diff_rects.items():
                if rect.collidepoint(event.pos):
                    ctx.run_state.difficulty = diff_name
                    ctx.sound.play("menu_move")
                    return None

        clicked = self._m_action_bar.hit_test(event.pos) if (ctx.is_mobile and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1) else self.action_bar.hit_test(event)
        if clicked == "START":
            ctx.sound.play("flashlight_click")
            return "START_NEW_RUN"
        if clicked == "VISUALIZER":
            ctx.sound.play("menu_move")
            return "VISUALIZER"
        if clicked == "BACK":
            ctx.sound.play("menu_move")
            return "MAIN_MENU"

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                ctx.sound.play("menu_move")
                return "MAIN_MENU"
            if event.key in (pygame.K_LEFT, pygame.K_a):
                ctx.run_state.algorithm = ALGO_BFS
                ctx.sound.play("menu_move")
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                ctx.run_state.algorithm = ALGO_DFS
                ctx.sound.play("menu_move")
            elif event.key == pygame.K_1:
                ctx.run_state.difficulty = "EASY"
                ctx.sound.play("menu_move")
            elif event.key == pygame.K_2:
                ctx.run_state.difficulty = "MEDIUM"
                ctx.sound.play("menu_move")
            elif event.key == pygame.K_3:
                ctx.run_state.difficulty = "HARD"
                ctx.sound.play("menu_move")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                ctx.sound.play("flashlight_click")
                return "START_NEW_RUN"
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        self.fade_time += dt
        follow = 1.0 - math.exp(-7.0 * dt)
        self.lantern_x += (mouse_pos[0] - self.lantern_x) * follow
        self.lantern_y += (mouse_pos[1] - self.lantern_y) * follow
        self.fog.update(dt)

        bfs_rect, dfs_rect, diff_rects = self._current_rects(ctx)
        prev_card = self.hovered_card
        if bfs_rect.collidepoint(mouse_pos):
            self.hovered_card = ALGO_BFS
        elif dfs_rect.collidepoint(mouse_pos):
            self.hovered_card = ALGO_DFS
        else:
            self.hovered_card = None
        if self.hovered_card is not None and self.hovered_card != prev_card:
            ctx.sound.play("menu_move")

        prev_diff = self.hovered_diff
        self.hovered_diff = None
        for dname, rect in diff_rects.items():
            if rect.collidepoint(mouse_pos):
                self.hovered_diff = dname
                break
        if self.hovered_diff is not None and self.hovered_diff != prev_diff:
            ctx.sound.play("menu_move")

        if ctx.is_mobile:
            if self._m_action_bar.handle_mouse_motion(mouse_pos):
                ctx.sound.play("menu_move")
        else:
            self.action_bar.update(dt, mouse_pos, ctx)
        return None

    def _draw_bfs_icon(self, surface: pygame.Surface, origin: Tuple[int, int], active: bool, fade: float) -> None:
        ox, oy = origin
        col = MENU_AMBER_WARM if active else (130, 112, 86)
        ic = pygame.Surface((48, 44), pygame.SRCALPHA)
        nodes = [(24, 8), (10, 22), (38, 22), (6, 36), (24, 36), (42, 36)]
        edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 4), (2, 5)]
        for a, b in edges:
            pygame.draw.line(ic, (*col, int(200 * fade)), nodes[a], nodes[b], 2)
        for nx, ny in nodes:
            pygame.draw.circle(ic, (*_GLASS_BG, int(255 * fade)), (nx, ny), 5)
            pygame.draw.circle(ic, (*col, int(240 * fade)), (nx, ny), 5, width=2)
        surface.blit(ic, (ox, oy))

    def _draw_dfs_icon(self, surface: pygame.Surface, origin: Tuple[int, int], active: bool, fade: float) -> None:
        ox, oy = origin
        col = _COOL_BLUE if active else (88, 116, 146)
        ic = pygame.Surface((48, 44), pygame.SRCALPHA)
        pts = [(8, 10), (24, 10), (24, 24), (40, 24), (40, 36)]
        pygame.draw.lines(ic, (*col, int(230 * fade)), False, pts, 3)
        pygame.draw.line(ic, (*_SLATE_MUTED, int(150 * fade)), (24, 24), (10, 36), 2)
        pygame.draw.circle(ic, (*col, int(245 * fade)), pts[0], 4)
        pygame.draw.circle(ic, (*MENU_OFF_WHITE, int(245 * fade)), pts[-1], 4)
        surface.blit(ic, (ox, oy))

    def _draw_algo_card(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        algo_id: str,
        tag: str,
        title: str,
        desc: str,
        traits: List[str],
        accent: Tuple[int, int, int],
        selected: bool,
        hovered: bool,
        fade: float,
    ) -> None:
        card = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        bg = _GLASS_BG_ACTIVE if (selected or hovered) else _GLASS_BG
        border = accent if selected else ((74, 86, 106) if hovered else _GLASS_BORDER)
        pygame.draw.rect(card, (*bg, int((225 if selected else 190) * fade)), card.get_rect(), border_radius=8)
        pygame.draw.rect(
            card,
            (*border, int((240 if selected else 175) * fade)),
            card.get_rect(),
            width=2 if selected else 1,
            border_radius=8,
        )

        # Thin left blood-red / accent strip when selected
        if selected:
            pygame.draw.rect(card, (*MENU_BLOOD_RED, int(220 * fade)), pygame.Rect(0, 20, 4, rect.height - 40), border_radius=2)

        surface.blit(card, rect.topleft)

        # Tag & Icon
        tag_s = self._font_micro.render(tag, True, accent if selected else (142, 148, 158))
        _blit_crisp(surface, tag_s, (rect.x + 28, rect.y + 24), fade)

        if algo_id == ALGO_BFS:
            self._draw_bfs_icon(surface, (rect.right - 76, rect.y + 20), selected or hovered, fade)
        else:
            self._draw_dfs_icon(surface, (rect.right - 76, rect.y + 20), selected or hovered, fade)

        # Title & Description
        t_s = self._font_card_title.render(title, True, MENU_OFF_WHITE if selected else (212, 216, 224))
        _blit_crisp(surface, t_s, (rect.x + 28, rect.y + 56), fade)
        pygame.draw.line(
            surface,
            (*(MENU_BLOOD_RED if selected else _GLASS_BORDER), int(185 * fade)),
            (rect.x + 28, rect.y + 98),
            (rect.x + 210, rect.y + 98),
            1,
        )

        d_s = self._font_body.render(desc, True, _SLATE_MUTED)
        _blit_crisp(surface, d_s, (rect.x + 28, rect.y + 114), fade)

        # Traits
        ty = rect.y + 162
        for line in traits:
            dot = pygame.Surface((10, 10), pygame.SRCALPHA)
            pygame.draw.circle(dot, (*(accent if selected else (110, 118, 130)), int(235 * fade)), (5, 5), 3)
            surface.blit(dot, (rect.x + 28, ty + 6))
            ls = self._font_body.render(line, True, MENU_OFF_WHITE if selected else (188, 194, 206))
            _blit_crisp(surface, ls, (rect.x + 48, ty), fade)
            ty += 32

        # Bottom selection status pill
        status_txt = "ACTIVE HUNTER AI" if selected else "CLICK TO SELECT"
        status_col = accent if selected else (154, 162, 176)
        st_s = self._font_micro.render(status_txt, True, status_col)
        _blit_crisp(surface, st_s, (rect.x + 28, rect.bottom - 34), fade)

    def _draw_difficulty_strip(self, surface: pygame.Surface, ctx: ScreenContext, fade: float) -> None:
        sec = self._font_sec.render("Maze Difficulty", True, MENU_OFF_WHITE)
        _blit_crisp(surface, sec, (self.MARGIN, 502), fade)
        pygame.draw.line(surface, (*MENU_BLOOD_RED, int(180 * fade)), (self.MARGIN, 532), (self.MARGIN + 158, 532), 1)

        descriptions = {
            "EASY": ("Easy", "19×15 Maze  ·  10 Crystals  ·  Slower Hunters"),
            "MEDIUM": ("Medium", "23×17 Maze  ·  14 Crystals  ·  Balanced Chase"),
            "HARD": ("Hard", "27×19 Maze  ·  18 Crystals  ·  Relentless Pace"),
        }
        for key, rect in self.diff_rects.items():
            selected = ctx.run_state.difficulty == key
            hovered = self.hovered_diff == key

            box = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            bg = _GLASS_BG_ACTIVE if (selected or hovered) else _GLASS_BG
            bd = MENU_BLOOD_RED if (key == "HARD" and selected) else (MENU_AMBER_WARM if selected else ((74, 86, 106) if hovered else _GLASS_BORDER))
            pygame.draw.rect(box, (*bg, int((220 if selected else 185) * fade)), box.get_rect(), border_radius=7)
            pygame.draw.rect(
                box,
                (*bd, int((235 if selected else 165) * fade)),
                box.get_rect(),
                width=2 if selected else 1,
                border_radius=7,
            )
            if selected:
                pygame.draw.line(
                    box,
                    (*MENU_BLOOD_RED, int(230 * fade)),
                    (18, rect.height - 4),
                    (rect.width - 18, rect.height - 4),
                    2,
                )
            surface.blit(box, rect.topleft)

            title, sub = descriptions[key]
            t_col = MENU_OFF_WHITE if selected else (178, 184, 194)
            t_s = self._font_sec.render(title, True, t_col)
            s_s = self._font_micro.render(sub, True, MENU_AMBER_WARM if selected else (136, 142, 152))
            _blit_crisp(surface, t_s, (rect.x + 22, rect.y + 18), fade)
            _blit_crisp(surface, s_s, (rect.x + 22, rect.y + 56), fade)

    def _draw_mobile(self, surface: pygame.Surface, ctx: ScreenContext, fade: float) -> None:
        if self._m_backdrop is None:
            self._m_backdrop = build_portrait_corridor()
            veil = pygame.Surface(self._m_backdrop.get_size(), pygame.SRCALPHA)
            veil.fill((4, 6, 10, 148))
            self._m_backdrop.blit(veil, (0, 0))
            self._m_vignette = build_portrait_vignette()

        surface.blit(self._m_backdrop, (0, 0))
        if self._m_vignette is not None:
            surface.blit(self._m_vignette, (0, 0))

        draw_mobile_header(
            surface,
            "Choose Your Hunt",
            "Select how the undead track you and maze size.",
            title_size=32,
            y_top=22,
        )

        is_bfs = ctx.run_state.algorithm == ALGO_BFS
        cards = [
            (
                self._m_bfs_rect,
                ALGO_BFS,
                "01  ·  FIFO QUEUE",
                "Breadth-First Search (BFS)",
                "Spreads level by level · Guarantees shortest path",
                ["Steady, predictable pursuit pressure", "Expands uniformly across intersections"],
                MENU_AMBER_WARM,
                is_bfs,
            ),
            (
                self._m_dfs_rect,
                ALGO_DFS,
                "02  ·  LIFO STACK",
                "Depth-First Search (DFS)",
                "Dives down one branch · Backtracks at dead ends",
                ["Commits 5 steps per turn (zero jitter)", "Unpredictable non-shortest flanking routes"],
                _COOL_BLUE,
                not is_bfs,
            ),
        ]
        for rect, aid, tag, title, desc, bullets, accent, selected in cards:
            hovered = self.hovered_card == aid
            border = accent if selected else ((74, 86, 106) if hovered else _GLASS_BORDER)
            draw_smoked_panel(surface, rect, border_color=border, fill_alpha=224 if selected else 192, radius=9, glow_color=accent if selected else None)
            if selected:
                pygame.draw.rect(surface, MENU_BLOOD_RED, pygame.Rect(rect.x, rect.y + 16, 4, rect.height - 32), border_radius=2)
            tag_s = self._font_micro.render(tag, True, accent if selected else (142, 148, 158))
            surface.blit(tag_s, (rect.x + 18, rect.y + 14))
            if aid == ALGO_BFS:
                self._draw_bfs_icon(surface, (rect.right - 64, rect.y + 12), selected or hovered, fade)
            else:
                self._draw_dfs_icon(surface, (rect.right - 64, rect.y + 12), selected or hovered, fade)

            t_s = self._m_font_card_sm.render(title, True, MENU_OFF_WHITE if selected else (196, 200, 208))
            surface.blit(t_s, (rect.x + 18, rect.y + 36))
            d_s = self._m_font_body_sm.render(desc, True, _SLATE_MUTED)
            surface.blit(d_s, (rect.x + 18, rect.y + 68))

            by = rect.y + 98
            for line in bullets:
                pygame.draw.circle(surface, accent if selected else (110, 118, 130), (rect.x + 23, by + 9), 3)
                ls = self._m_font_body_sm.render(line, True, MENU_OFF_WHITE if selected else (164, 170, 180))
                surface.blit(ls, (rect.x + 34, by))
                by += 24

            st_txt = "ACTIVE HUNTER AI" if selected else "TAP TO SELECT"
            st_s = self._font_micro.render(st_txt, True, accent if selected else (120, 126, 138))
            surface.blit(st_s, (rect.x + 18, rect.bottom - 26))

        sec = self._font_sec.render("Maze Difficulty", True, MENU_OFF_WHITE)
        surface.blit(sec, (24, 538))
        pygame.draw.line(surface, MENU_BLOOD_RED, (24, 566), (168, 566), 1)

        m_diffs = {
            "EASY": ("Easy", "19×15 · 10c"),
            "MEDIUM": ("Medium", "23×17 · 14c"),
            "HARD": ("Hard", "27×19 · 18c"),
        }
        for key, rect in self._m_diff_rects.items():
            sel = ctx.run_state.difficulty == key
            hov = self.hovered_diff == key
            bd = MENU_BLOOD_RED if (key == "HARD" and sel) else (MENU_AMBER_WARM if sel else ((74, 86, 106) if hov else _GLASS_BORDER))
            draw_smoked_panel(surface, rect, border_color=bd, fill_alpha=220 if sel else 188, radius=8)
            if sel:
                pygame.draw.line(surface, MENU_BLOOD_RED, (rect.x + 12, rect.bottom - 4), (rect.right - 12, rect.bottom - 4), 2)
            t_lbl, s_lbl = m_diffs[key]
            ts = self._m_font_card_sm.render(t_lbl, True, MENU_OFF_WHITE if sel else (178, 184, 194))
            ss = self._font_micro.render(s_lbl, True, MENU_AMBER_WARM if sel else (136, 142, 152))
            surface.blit(ts, (rect.centerx - ts.get_width() // 2, rect.y + 12))
            surface.blit(ss, (rect.centerx - ss.get_width() // 2, rect.y + 42))

        diff_cfg = DIFFICULTIES.get(ctx.run_state.difficulty, DIFFICULTIES["MEDIUM"])
        algo_short = "BFS Shortest" if is_bfs else "DFS Deep"
        sum_rect = pygame.Rect(24, 668, 492, 56)
        draw_smoked_panel(surface, sum_rect, border_color=(42, 50, 66), fill_alpha=205, radius=8)
        sum_s = self._m_font_body_sm.render(
            f"Active: {algo_short}  ·  {diff_cfg.name.title()} ({diff_cfg.cols}×{diff_cfg.rows}, {diff_cfg.crystal_count} Crystals)  ·  3 Sectors",
            True,
            MENU_OFF_WHITE,
        )
        surface.blit(sum_s, (sum_rect.centerx - sum_s.get_width() // 2, sum_rect.centery - sum_s.get_height() // 2))

        self._m_action_bar.draw(surface, primary_id="START", accent=MENU_AMBER_WARM)

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fade = _ease_out_cubic(_clamp(self.fade_time / 0.35))
        if ctx.is_mobile:
            self._draw_mobile(surface, ctx, fade)
            return

        surface.blit(self._backdrop, (0, 0))
        lantern_copy = self._lantern_tex.copy()
        lantern_copy.set_alpha(int(220 * fade))
        surface.blit(lantern_copy, (int(self.lantern_x - 320), int(self.lantern_y - 320)))

        self.fog.draw(surface, visibility=0.70 * fade)
        surface.blit(self._vignette, (0, 0))

        # Title & subtitle
        t_main = self._font_title.render("Choose Your Hunt", True, MENU_OFF_WHITE)
        t_shad = self._font_title.render("Choose Your Hunt", True, (112, 18, 22))
        _blit_crisp(surface, t_shad, (self.MARGIN + 1, 40), fade)
        _blit_crisp(surface, t_main, (self.MARGIN, 38), fade)

        sub = self._font_sub.render(
            "Select how the undead track you and how dangerous the maze will be.",
            True,
            _SLATE_MUTED,
        )
        _blit_crisp(surface, sub, (self.MARGIN, 104), fade)

        # Two algorithm cards
        is_bfs = ctx.run_state.algorithm == ALGO_BFS
        self._draw_algo_card(
            surface,
            self.bfs_rect,
            ALGO_BFS,
            "01  ·  FIFO QUEUE",
            "Breadth-First Search (BFS)",
            "Spreads evenly across every corridor. Always finds the shortest route.",
            [
                "Expands level by level across the maze",
                "Guarantees the shortest path to you",
                "Steady, predictable pursuit pressure",
            ],
            MENU_AMBER_WARM,
            selected=is_bfs,
            hovered=(self.hovered_card == ALGO_BFS),
            fade=fade,
        )
        self._draw_algo_card(
            surface,
            self.dfs_rect,
            ALGO_DFS,
            "02  ·  LIFO STACK",
            "Depth-First Search (DFS)",
            "Dives deep down one corridor before backtracking. Harder to read.",
            [
                "Follows one branch deeply until blocked",
                "Commits 5 steps per turn (zero jitter)",
                "Unpredictable, non-shortest flanking paths",
            ],
            _COOL_BLUE,
            selected=not is_bfs,
            hovered=(self.hovered_card == ALGO_DFS),
            fade=fade,
        )

        # Difficulty selector
        self._draw_difficulty_strip(surface, ctx, fade)

        # One-line active setup summary
        diff_cfg = DIFFICULTIES.get(ctx.run_state.difficulty, DIFFICULTIES["MEDIUM"])
        algo_desc = "BFS (Shortest Path)" if is_bfs else "DFS (Deep Exploration)"
        summary_str = (
            f"Active Setup:  {algo_desc}   ·   "
            f"{diff_cfg.name.title()} ({diff_cfg.cols}×{diff_cfg.rows}, {diff_cfg.crystal_count} Crystals)   ·   3 Escalating Sectors"
        )
        sum_s = self._font_body_bold.render(summary_str, True, MENU_OFF_WHITE)
        _blit_crisp(surface, sum_s, (self.MARGIN, 686), fade)

        # Bottom borderless actions + hint
        self.action_bar.draw(surface, fade)
        hint = self._font_micro.render(
            "Left / Right  Algorithm   ·   1 / 2 / 3  Difficulty   ·   Enter  Start   ·   Esc  Back",
            True,
            (164, 172, 184),
        )
        _blit_crisp(surface, hint, (SCREEN_WIDTH - self.MARGIN - hint.get_width(), SCREEN_HEIGHT - 60), fade)
