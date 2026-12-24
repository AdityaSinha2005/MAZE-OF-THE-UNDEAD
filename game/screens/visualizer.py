"""Screen 4: Dark-Corridor Side-by-Side BFS & DFS Algorithm Visualizer."""

import math
import random
from typing import List, Optional, Tuple
import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH, TILE_FLOOR, TILE_WALL
from game.maze.generator import MazeData, generate_maze
from game.maze.pathfinding import (
    SearchStep,
    iter_bfs_steps,
    iter_dfs_steps,
    run_bfs,
    run_dfs,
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
    MENU_AMBER_CORE,
    MENU_AMBER_WARM,
    MENU_BG_BASE,
    MENU_BLOOD_RED,
    MENU_OFF_WHITE,
    _clamp,
    _ease_out_cubic,
    _load_serif_font,
)

# Dark horror lab palette (cohesive with Main Menu & How to Play)
_COOL_BLUE: Tuple[int, int, int] = (108, 178, 236)
_SLATE_MUTED: Tuple[int, int, int] = (194, 200, 210)
_GLASS_BG: Tuple[int, int, int] = (10, 14, 21)
_GLASS_BORDER: Tuple[int, int, int] = (48, 60, 78)

# Tasteful horror-tuned semantic cell colors for the 6-state legend
_CELL_START_BLUE: Tuple[int, int, int] = (64, 132, 208)      # Blue: Zombie Start
_CELL_TARGET_YELLOW: Tuple[int, int, int] = (232, 194, 78)   # Yellow: Player Target
_CELL_VISITED_RED: Tuple[int, int, int] = (132, 34, 42)      # Red: Visited Nodes
_CELL_EXPLORING_ORANGE: Tuple[int, int, int] = (236, 148, 48)# Orange: Currently Exploring
_CELL_PATH_GREEN: Tuple[int, int, int] = (72, 196, 118)      # Green: Final Path
_CELL_WALL_BLACK: Tuple[int, int, int] = (5, 7, 11)          # Black: Walls
_CELL_FLOOR_DARK: Tuple[int, int, int] = (24, 32, 44)        # Unvisited corridor


def _load_sans(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("segoeui", "arial", "calibri", "georgia"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("arial", size, bold=bold)


def _load_mono(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("consolas", "lucidaconsole", "couriernew"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("consolas", size, bold=bold)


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


class _TextActionBar:
    """Clean borderless horror-style action controls along the bottom of the screen."""

    def __init__(self, actions: List[Tuple[str, str, int]]) -> None:
        # (action_id, label, x)
        self.actions = actions
        self.labels = {aid: lbl for aid, lbl, _ in actions}
        self.hovered_id: Optional[str] = None
        self.primary_id: str = "START"
        self._font = _load_serif_font(22, bold=False)
        self._font_bold = _load_serif_font(23, bold=True)
        self._weights = {aid: 0.0 for aid, _, _ in actions}
        self._rects: dict[str, pygame.Rect] = {}
        self._rebuild_rects()

    def _rebuild_rects(self) -> None:
        y = SCREEN_HEIGHT - 64
        for aid, _, x in self.actions:
            lbl = self.labels[aid]
            w, h = self._font_bold.size(lbl)
            self._rects[aid] = pygame.Rect(x - 8, y - 6, max(78, w + 24), h + 16)

    def set_label(self, aid: str, label: str) -> None:
        self.labels[aid] = label
        self._rebuild_rects()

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
            target = 1.0 if (aid == self.hovered_id or aid == self.primary_id) else 0.0
            self._weights[aid] += (target - self._weights[aid]) * rate

    def hit_test(self, event: pygame.event.Event) -> Optional[str]:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for aid, rect in self._rects.items():
                if rect.collidepoint(event.pos):
                    return aid
        return None

    def draw(self, surface: pygame.Surface, fade: float, playing: bool) -> None:
        y = SCREEN_HEIGHT - 64
        for aid, _, x in self.actions:
            lbl = self.labels[aid]
            w = self._weights[aid]
            is_hover = aid == self.hovered_id
            is_primary = aid == "START"

            base_col = (174, 182, 194)
            lit_col = MENU_AMBER_WARM if (is_primary and playing) else MENU_OFF_WHITE
            r = int(base_col[0] + (lit_col[0] - base_col[0]) * w)
            g = int(base_col[1] + (lit_col[1] - base_col[1]) * w)
            b = int(base_col[2] + (lit_col[2] - base_col[2]) * w)

            font = self._font_bold if (is_hover or is_primary) else self._font
            txt = font.render(lbl, True, (r, g, b))
            shift_y = -2 if is_hover else 0
            _blit_crisp(surface, txt, (x, y + shift_y), fade)

            if is_hover or is_primary:
                line_col = MENU_AMBER_WARM if is_primary else MENU_BLOOD_RED
                line_w = int(txt.get_width() * (0.65 + 0.35 * w))
                line_surf = pygame.Surface((max(2, line_w + 4), 4), pygame.SRCALPHA)
                pygame.draw.line(
                    line_surf,
                    (*line_col, int((230 if is_hover else 170) * fade)),
                    (0, 2),
                    (line_w, 2),
                    2,
                )
                surface.blit(line_surf, (x, y + txt.get_height() + 4 + shift_y))


class AlgorithmVisualizerScreen(BaseScreen):
    """Dark-corridor side-by-side BFS vs DFS pathfinding visualizer."""

    MARGIN: int = 48
    SPEED_LEVELS: List[Tuple[str, float]] = [
        ("Speed: Slow", 0.14),
        ("Speed: Normal", 0.06),
        ("Speed: Fast", 0.022),
    ]

    def __init__(self) -> None:
        self.maze: Optional[MazeData] = None
        self.start: Tuple[int, int] = (1, 1)
        self.goal: Tuple[int, int] = (1, 1)
        self.bfs_steps: List[SearchStep] = []
        self.dfs_steps: List[SearchStep] = []
        self.bfs_time_ms: float = 0.0
        self.dfs_time_ms: float = 0.0

        self.step_idx: int = 0
        self.playing: bool = False
        self.step_timer: float = 0.0
        self.speed_idx: int = 1
        self.step_interval: float = self.SPEED_LEVELS[1][1]
        self.return_screen: str = "ALGORITHM_LAB"
        self.fade_time: float = 0.0
        self.anim_time: float = 0.0

        self.fog = Fog(seed=61)
        self._font_title = _load_serif_font(42, bold=True)
        self._font_title_shadow = _load_serif_font(42, bold=True)
        self._font_sub = _load_sans(16, bold=False)
        self._font_sec = _load_serif_font(23, bold=True)
        self._font_label = _load_sans(13, bold=True)
        self._font_val = _load_mono(17, bold=True)
        self._font_micro = _load_sans(13, bold=True)

        self._backdrop = self._build_corridor_backdrop()
        self._vignette = self._build_vignette()

        self.action_bar = _TextActionBar(
            [
                ("START", "Start Visualization", self.MARGIN),
                ("STEP", "Step Forward", 292),
                ("RESET", "Reset", 450),
                ("NEW_MAZE", "New Maze", 538),
                ("SPEED", "Speed: Normal", 672),
                ("BACK", "Back", SCREEN_WIDTH - self.MARGIN - 58),
            ]
        )

        # Mobile 540x960 portrait layout state
        self._m_chambers: Tuple[pygame.Rect, pygame.Rect] = (
            pygame.Rect(24, 134, 492, 344),
            pygame.Rect(24, 488, 492, 344),
        )
        self._m_action_bar = MobileActionBar(
            [
                ("START", "Start"),
                ("STEP", "Step +1"),
                ("RESET", "Reset"),
                ("NEW_MAZE", "New Maze"),
                ("SPEED", "Normal"),
                ("BACK", "Back"),
            ],
            font_size=16,
        )
        self._m_action_bar.layout_grid(y=844, cols=3, margin_x=24, total_w=MOBILE_WIDTH, btn_h=38, gap_x=8, gap_y=8)
        self._m_backdrop: Optional[pygame.Surface] = None
        self._m_vignette: Optional[pygame.Surface] = None
        self._m_font_sec = _load_serif_font(18, bold=True)
        self._m_font_val = _load_mono(14, bold=True)

        self._generate_new_case()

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

        for t in (0.18, 0.40, 0.62, 0.82):
            lx = int((vx - 70) * t)
            rx = int(SCREEN_WIDTH + ((vx + 70) - SCREEN_WIDTH) * t)
            ty = int((vy - 60) * t)
            by = int(SCREEN_HEIGHT + ((vy + 75) - SCREEN_HEIGHT) * t)
            pygame.draw.line(surf, (18, 24, 35), (lx, ty), (lx, by), 1)
            pygame.draw.line(surf, (18, 24, 35), (rx, ty), (rx, by), 1)

        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((4, 6, 10, 165))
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

    def on_enter(self, ctx: ScreenContext) -> None:
        self.playing = False
        self.step_idx = 0
        self.fade_time = 0.0
        self.action_bar.set_label("START", "Start Visualization")
        self._sync_mobile_labels()

    def _sync_mobile_labels(self) -> None:
        self._m_action_bar.items[0] = ("START", "Pause" if self.playing else ("Replay" if self.step_idx >= self._max_steps() else "Start"))
        spd = self.SPEED_LEVELS[self.speed_idx][0].replace("Speed: ", "")
        self._m_action_bar.items[4] = ("SPEED", f"Spd: {spd}")

    def _recompute_paths(self) -> None:
        """Recompute BFS and DFS steps for current `self.start` and `self.goal`."""
        assert self.maze is not None
        self.bfs_steps = list(iter_bfs_steps(self.maze.grid, self.start, self.goal))
        self.bfs_time_ms = run_bfs(self.maze.grid, self.start, self.goal).execution_time_ms
        self.dfs_steps = list(iter_dfs_steps(self.maze.grid, self.start, self.goal))
        self.dfs_time_ms = run_dfs(self.maze.grid, self.start, self.goal).execution_time_ms
        self.step_idx = 0
        self.playing = False
        self.action_bar.set_label("START", "Start Visualization")

    def _cell_at_pos(self, pos: Tuple[int, int], allow_wall: bool = False, is_mobile: bool = False) -> Optional[Tuple[int, int]]:
        """Map screen (x, y) to a maze (col, row) inside either chamber."""
        if self.maze is None:
            return None
        if is_mobile:
            rects = self._m_chambers
            for rect in rects:
                grid_box = pygame.Rect(rect.x + 14, rect.y + 62, rect.width - 28, rect.height - 92)
                tile = min(grid_box.width // self.maze.cols, grid_box.height // self.maze.rows)
                ox = grid_box.x + (grid_box.width - tile * self.maze.cols) // 2
                oy = grid_box.y + (grid_box.height - tile * self.maze.rows) // 2
                grid_rect = pygame.Rect(ox, oy, tile * self.maze.cols, tile * self.maze.rows)
                if grid_rect.collidepoint(pos):
                    c = (pos[0] - ox) // tile
                    r = (pos[1] - oy) // tile
                    if 0 <= c < self.maze.cols and 0 <= r < self.maze.rows:
                        if allow_wall or self.maze.is_walkable(c, r):
                            return (c, r)
            return None

        chamber_y = 122
        chamber_h = 680
        chamber_w = (SCREEN_WIDTH - self.MARGIN * 2 - 28) // 2
        rects = (
            pygame.Rect(self.MARGIN, chamber_y, chamber_w, chamber_h),
            pygame.Rect(self.MARGIN + chamber_w + 28, chamber_y, chamber_w, chamber_h),
        )
        for rect in rects:
            grid_box = pygame.Rect(rect.x + 22, rect.y + 148, rect.width - 44, rect.height - 198)
            tile = min(grid_box.width // self.maze.cols, grid_box.height // self.maze.rows)
            ox = grid_box.x + (grid_box.width - tile * self.maze.cols) // 2
            oy = grid_box.y + (grid_box.height - tile * self.maze.rows) // 2
            grid_rect = pygame.Rect(ox, oy, tile * self.maze.cols, tile * self.maze.rows)
            if grid_rect.collidepoint(pos):
                c = (pos[0] - ox) // tile
                r = (pos[1] - oy) // tile
                if 0 <= c < self.maze.cols and 0 <= r < self.maze.rows:
                    if allow_wall or self.maze.is_walkable(c, r):
                        return (c, r)
        return None

    def _generate_new_case(self) -> None:
        """Generate a braided maze where BFS and DFS visibly diverge."""
        best_maze = None
        for _ in range(8):
            candidate = generate_maze(cols=19, rows=15, crystal_count=8, zombie_count=1, braid_factor=0.42)
            b_res = run_bfs(candidate.grid, candidate.zombie_spawns[0], candidate.player_spawn)
            d_res = run_dfs(candidate.grid, candidate.zombie_spawns[0], candidate.player_spawn)
            best_maze = candidate
            if len(d_res.path) > len(b_res.path):
                break

        assert best_maze is not None
        self.maze = best_maze
        self.start = best_maze.zombie_spawns[0]
        self.goal = best_maze.player_spawn
        self._recompute_paths()

    def _max_steps(self) -> int:
        return max(len(self.bfs_steps), len(self.dfs_steps)) - 1

    def _toggle_play(self) -> None:
        if self.step_idx >= self._max_steps():
            self.step_idx = 0
        self.playing = not self.playing
        self.action_bar.set_label("START", "Pause Visualization" if self.playing else "Start Visualization")

    def _cycle_speed(self) -> None:
        self.speed_idx = (self.speed_idx + 1) % len(self.SPEED_LEVELS)
        label, interval = self.SPEED_LEVELS[self.speed_idx]
        self.step_interval = interval
        self.action_bar.set_label("SPEED", label)

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        clicked = (
            self._m_action_bar.hit_test(event.pos)
            if (ctx.is_mobile and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)
            else self.action_bar.hit_test(event)
        )
        if clicked == "START":
            ctx.sound.play("flashlight_click")
            self._toggle_play()
            self._sync_mobile_labels()
            return None
        if clicked == "STEP":
            ctx.sound.play("step")
            self.playing = False
            self.action_bar.set_label("START", "Start Visualization")
            if self.step_idx < self._max_steps():
                self.step_idx += 1
            self._sync_mobile_labels()
            return None
        if clicked == "RESET":
            ctx.sound.play("menu_move")
            self.playing = False
            self.step_idx = 0
            self.action_bar.set_label("START", "Start Visualization")
            self._sync_mobile_labels()
            return None
        if clicked == "NEW_MAZE":
            ctx.sound.play("flashlight_click")
            self._generate_new_case()
            self._sync_mobile_labels()
            return None
        if clicked == "SPEED":
            ctx.sound.play("menu_move")
            self._cycle_speed()
            self._sync_mobile_labels()
            return None
        if clicked == "BACK":
            ctx.sound.play("menu_move")
            return self.return_screen

        if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            shift_held = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
            if shift_held and event.button == 1 and self.maze is not None:
                cell = self._cell_at_pos(event.pos, allow_wall=True, is_mobile=ctx.is_mobile)
                if cell is not None and cell != self.start and cell != self.goal:
                    c, r = cell
                    if 1 <= c < self.maze.cols - 1 and 1 <= r < self.maze.rows - 1:
                        cur = self.maze.grid[r][c]
                        self.maze.grid[r][c] = TILE_FLOOR if cur == TILE_WALL else TILE_WALL
                        self._recompute_paths()
                        self._sync_mobile_labels()
                        ctx.sound.play("flashlight_click")
                        return None
            cell = self._cell_at_pos(event.pos, is_mobile=ctx.is_mobile)
            if cell is not None:
                if event.button == 1 and cell != self.start:
                    self.goal = cell
                    self._recompute_paths()
                    self._sync_mobile_labels()
                    ctx.sound.play("step")
                    return None
                if event.button == 3 and cell != self.goal:
                    self.start = cell
                    self._recompute_paths()
                    self._sync_mobile_labels()
                    ctx.sound.play("step")
                    return None

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                ctx.sound.play("menu_move")
                return self.return_screen
            if event.key == pygame.K_SPACE:
                ctx.sound.play("flashlight_click")
                self._toggle_play()
            elif event.key == pygame.K_RIGHT:
                self.playing = False
                self.action_bar.set_label("START", "Start Visualization")
                if self.step_idx < self._max_steps():
                    self.step_idx += 1
                    ctx.sound.play("step")
            elif event.key == pygame.K_r:
                ctx.sound.play("menu_move")
                self.playing = False
                self.step_idx = 0
                self.action_bar.set_label("START", "Start Visualization")
            elif event.key == pygame.K_n:
                ctx.sound.play("flashlight_click")
                self._generate_new_case()
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        self.fade_time += dt
        self.fog.update(dt)
        if ctx.is_mobile:
            if self._m_action_bar.handle_mouse_motion(mouse_pos):
                ctx.sound.play("menu_move")
        else:
            self.action_bar.update(dt, mouse_pos, ctx)

        if self.playing:
            self.step_timer += dt
            if self.step_timer >= self.step_interval:
                self.step_timer = 0.0
                if self.step_idx < self._max_steps():
                    self.step_idx += 1
                else:
                    self.playing = False
                    self.action_bar.set_label("START", "Replay Visualization")
        self._sync_mobile_labels()
        return None

    def _draw_algo_chamber(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        title: str,
        subtitle: str,
        accent: Tuple[int, int, int],
        steps: List[SearchStep],
        exec_ms: float,
        fade: float,
    ) -> None:
        assert self.maze is not None
        step = steps[min(self.step_idx, len(steps) - 1)]

        # Smoked-glass chamber (no bright neon border)
        plate = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(plate, (*_GLASS_BG, int(195 * fade)), plate.get_rect(), border_radius=8)
        pygame.draw.rect(plate, (*_GLASS_BORDER, int(185 * fade)), plate.get_rect(), width=1, border_radius=8)
        pygame.draw.rect(plate, (*accent, int(195 * fade)), pygame.Rect(0, 18, 3, 52), border_radius=2)
        surface.blit(plate, rect.topleft)

        # Header
        t_surf = self._font_sec.render(title, True, MENU_OFF_WHITE)
        s_surf = self._font_sub.render(subtitle, True, accent)
        _blit_crisp(surface, t_surf, (rect.x + 22, rect.y + 16), fade)
        _blit_crisp(surface, s_surf, (rect.x + 22, rect.y + 46), fade)

        # Telemetry metrics row
        path_len = max(0, len(step.path) - 1) if step.path else 0
        m_rect = pygame.Rect(rect.x + 22, rect.y + 82, rect.width - 44, 54)
        m_bg = pygame.Surface((m_rect.width, m_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(m_bg, (14, 19, 28, int(210 * fade)), m_bg.get_rect(), border_radius=6)
        pygame.draw.rect(m_bg, (*_GLASS_BORDER, int(160 * fade)), m_bg.get_rect(), width=1, border_radius=6)
        surface.blit(m_bg, m_rect.topleft)

        status_str = "Path Found" if step.found else ("No Path" if step.done else "Searching")
        status_col = _CELL_PATH_GREEN if step.found else (MENU_BLOOD_RED if step.done else MENU_AMBER_WARM)
        cols_info = [
            ("Nodes Explored", f"{len(step.visited):03d}", MENU_OFF_WHITE),
            ("Path Length", f"{path_len:02d} tiles" if step.done else "...", accent),
            ("Time", f"{exec_ms:.3f} ms", MENU_OFF_WHITE),
            ("Status", status_str, status_col),
        ]
        col_w = m_rect.width // 4
        for idx, (lbl, val, col) in enumerate(cols_info):
            cx = m_rect.x + idx * col_w + 14
            ls = self._font_label.render(lbl, True, (142, 148, 160))
            vs = self._font_val.render(val, True, col)
            _blit_crisp(surface, ls, (cx, m_rect.y + 7), fade)
            _blit_crisp(surface, vs, (cx, m_rect.y + 26), fade)

        # Maze grid
        grid_box = pygame.Rect(rect.x + 22, rect.y + 148, rect.width - 44, rect.height - 198)
        tile = min(grid_box.width // self.maze.cols, grid_box.height // self.maze.rows)
        ox = grid_box.x + (grid_box.width - tile * self.maze.cols) // 2
        oy = grid_box.y + (grid_box.height - tile * self.maze.rows) // 2

        path_set = set(step.path)
        for r in range(self.maze.rows):
            for c in range(self.maze.cols):
                cell = (c, r)
                cr = pygame.Rect(ox + c * tile + 1, oy + r * tile + 1, tile - 2, tile - 2)
                is_wall = self.maze.grid[r][c] == TILE_WALL
                if is_wall:
                    col = _CELL_WALL_BLACK
                elif cell == self.start:
                    col = _CELL_START_BLUE
                elif cell == self.goal:
                    col = _CELL_TARGET_YELLOW
                elif cell in path_set:
                    col = _CELL_PATH_GREEN
                elif cell in step.exploring:
                    col = _CELL_EXPLORING_ORANGE
                elif cell in step.visited:
                    col = _CELL_VISITED_RED
                else:
                    col = _CELL_FLOOR_DARK

                pygame.draw.rect(surface, col, cr, border_radius=3)

        # Draw connecting line along final path BEFORE Z/P labels so letters stay crisp
        if len(step.path) >= 2:
            pts = [(ox + c * tile + tile // 2, oy + r * tile + tile // 2) for c, r in step.path]
            pygame.draw.lines(surface, (235, 245, 235), False, pts, 2)

        for pos, tag, tcol in ((self.start, "Z", MENU_OFF_WHITE), (self.goal, "P", MENU_BG_BASE)):
            c, r = pos
            cr = pygame.Rect(ox + c * tile + 1, oy + r * tile + 1, tile - 2, tile - 2)
            bg_m = _CELL_START_BLUE if pos == self.start else _CELL_TARGET_YELLOW
            pygame.draw.rect(surface, bg_m, cr, border_radius=3)
            lbl = self._font_micro.render(tag, True, tcol)
            _blit_crisp(surface, lbl, lbl.get_rect(center=cr.center).topleft, fade)

        # Live Data Structure strip (FIFO Queue vs LIFO Stack) beneath the maze
        ds_y = rect.bottom - 36
        if step.algorithm == "BFS":
            items = ", ".join(f"({c},{r})" for c, r in step.frontier[:5])
            suffix = " ..." if len(step.frontier) > 5 else ""
            ds_text = f"FIFO Queue ({len(step.frontier)}): [{items}{suffix}]" if step.frontier else "FIFO Queue (0): []"
        else:
            top_items = list(reversed(step.frontier[-5:]))
            items = ", ".join(f"({c},{r})" for c, r in top_items)
            suffix = " ..." if len(step.frontier) > 5 else ""
            ds_text = f"LIFO Stack ({len(step.frontier)}): [{items}{suffix}]" if step.frontier else "LIFO Stack (0): []"
        ds_surf = self._font_micro.render(ds_text, True, accent)
        _blit_crisp(surface, ds_surf, (rect.x + 24, ds_y), fade)

    def _draw_mobile_chamber(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        title: str,
        accent: Tuple[int, int, int],
        steps: List[SearchStep],
        exec_ms: float,
    ) -> None:
        assert self.maze is not None
        step = steps[min(self.step_idx, len(steps) - 1)]
        draw_smoked_panel(surface, rect, border_color=_GLASS_BORDER, fill_alpha=208, radius=9)
        pygame.draw.rect(surface, accent, pygame.Rect(rect.x, rect.y + 12, 3, 38), border_radius=2)

        t_surf = self._m_font_sec.render(title, True, MENU_OFF_WHITE)
        surface.blit(t_surf, (rect.x + 14, rect.y + 8))

        path_len = max(0, len(step.path) - 1) if step.path else 0
        m_txt = f"Nodes:{len(step.visited):03d}  ·  Path:{path_len:02d}  ·  {exec_ms:.2f}ms"
        m_col = _CELL_PATH_GREEN if step.found else accent
        ms = self._m_font_val.render(m_txt, True, m_col)
        surface.blit(ms, (rect.x + 14, rect.y + 34))

        # Status badge top-right
        st_lbl = "FOUND" if step.found else ("NO PATH" if step.done else "SEARCHING")
        st_col = _CELL_PATH_GREEN if step.found else (MENU_BLOOD_RED if step.done else MENU_AMBER_WARM)
        st_s = self._font_micro.render(st_lbl, True, st_col)
        surface.blit(st_s, (rect.right - st_s.get_width() - 14, rect.y + 12))

        grid_box = pygame.Rect(rect.x + 14, rect.y + 62, rect.width - 28, rect.height - 92)
        tile = min(grid_box.width // self.maze.cols, grid_box.height // self.maze.rows)
        ox = grid_box.x + (grid_box.width - tile * self.maze.cols) // 2
        oy = grid_box.y + (grid_box.height - tile * self.maze.rows) // 2

        path_set = set(step.path)
        for r in range(self.maze.rows):
            for c in range(self.maze.cols):
                cell = (c, r)
                cr = pygame.Rect(ox + c * tile + 1, oy + r * tile + 1, tile - 2, tile - 2)
                if self.maze.grid[r][c] == TILE_WALL:
                    col = _CELL_WALL_BLACK
                elif cell == self.start:
                    col = _CELL_START_BLUE
                elif cell == self.goal:
                    col = _CELL_TARGET_YELLOW
                elif cell in path_set:
                    col = _CELL_PATH_GREEN
                elif cell in step.exploring:
                    col = _CELL_EXPLORING_ORANGE
                elif cell in step.visited:
                    col = _CELL_VISITED_RED
                else:
                    col = _CELL_FLOOR_DARK
                pygame.draw.rect(surface, col, cr, border_radius=2)

        if len(step.path) >= 2:
            pts = [(ox + c * tile + tile // 2, oy + r * tile + tile // 2) for c, r in step.path]
            pygame.draw.lines(surface, (235, 245, 235), False, pts, 2)

        for pos, tag, tcol in ((self.start, "Z", MENU_OFF_WHITE), (self.goal, "P", MENU_BG_BASE)):
            c, r = pos
            cr = pygame.Rect(ox + c * tile + 1, oy + r * tile + 1, tile - 2, tile - 2)
            pygame.draw.rect(surface, _CELL_START_BLUE if pos == self.start else _CELL_TARGET_YELLOW, cr, border_radius=2)
            lbl = self._font_micro.render(tag, True, tcol)
            surface.blit(lbl, lbl.get_rect(center=cr.center))

        ds_y = rect.bottom - 24
        if step.algorithm == "BFS":
            items = ", ".join(f"({c},{r})" for c, r in step.frontier[:4])
            ds_text = f"Queue ({len(step.frontier)}): [{items}{'...' if len(step.frontier) > 4 else ''}]"
        else:
            items = ", ".join(f"({c},{r})" for c, r in list(reversed(step.frontier[-4:])))
            ds_text = f"Stack ({len(step.frontier)}): [{items}{'...' if len(step.frontier) > 4 else ''}]"
        ds_surf = self._font_micro.render(ds_text, True, accent)
        surface.blit(ds_surf, (rect.x + 14, ds_y))

    def _draw_mobile(self, surface: pygame.Surface) -> None:
        if self._m_backdrop is None:
            self._m_backdrop = build_portrait_corridor()
            veil = pygame.Surface(self._m_backdrop.get_size(), pygame.SRCALPHA)
            veil.fill((4, 6, 10, 152))
            self._m_backdrop.blit(veil, (0, 0))
            self._m_vignette = build_portrait_vignette()

        surface.blit(self._m_backdrop, (0, 0))
        if self._m_vignette is not None:
            surface.blit(self._m_vignette, (0, 0))

        draw_mobile_header(
            surface,
            "Pathfinding Lab",
            f"Z{self.start} -> P{self.goal}  ·  Step {self.step_idx}/{self._max_steps()}  ·  Tap grid moves P",
            title_size=30,
            y_top=16,
        )

        # Compact 6-color legend row
        lx = 24
        ly = 104
        for col, name in (
            (_CELL_START_BLUE, "Z"),
            (_CELL_TARGET_YELLOW, "P"),
            (_CELL_VISITED_RED, "Visited"),
            (_CELL_EXPLORING_ORANGE, "Explore"),
            (_CELL_PATH_GREEN, "Path"),
            (_CELL_WALL_BLACK, "Wall"),
        ):
            pygame.draw.rect(surface, col, pygame.Rect(lx, ly + 2, 11, 11), border_radius=2)
            pygame.draw.rect(surface, (62, 74, 92), pygame.Rect(lx, ly + 2, 11, 11), width=1, border_radius=2)
            t = self._font_micro.render(name, True, _SLATE_MUTED)
            surface.blit(t, (lx + 15, ly))
            lx += t.get_width() + 26

        self._draw_mobile_chamber(surface, self._m_chambers[0], "Breadth-First Search (BFS)", MENU_AMBER_WARM, self.bfs_steps, self.bfs_time_ms)
        self._draw_mobile_chamber(surface, self._m_chambers[1], "Depth-First Search (DFS)", _COOL_BLUE, self.dfs_steps, self.dfs_time_ms)
        self._m_action_bar.draw(surface, primary_id="START", accent=MENU_AMBER_WARM)

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        if ctx.is_mobile:
            self._draw_mobile(surface)
            return
        fade = _ease_out_cubic(_clamp(self.fade_time / 0.35))

        surface.blit(self._backdrop, (0, 0))
        self.fog.draw(surface, visibility=0.65 * fade)
        surface.blit(self._vignette, (0, 0))

        # Top title + subtitle
        t_main = self._font_title.render("Pathfinding Lab", True, MENU_OFF_WHITE)
        t_shad = self._font_title_shadow.render("Pathfinding Lab", True, (112, 18, 22))
        _blit_crisp(surface, t_shad, (self.MARGIN + 1, 30), fade)
        _blit_crisp(surface, t_main, (self.MARGIN, 28), fade)

        sub_txt = (
            f"Zombie {self.start} -> Player {self.goal}  ·  Step {self.step_idx}/{self._max_steps()}"
            f"   (Click: Move P  ·  Right-click: Move Z  ·  Shift+Click: Wall)"
        )
        sub_surf = self._font_sub.render(sub_txt, True, _SLATE_MUTED)
        _blit_crisp(surface, sub_surf, (self.MARGIN, 84), fade)

        # Clean 6-color legend along top-right
        legend_items = [
            (_CELL_START_BLUE, "Start (Z)"),
            (_CELL_TARGET_YELLOW, "Target (P)"),
            (_CELL_VISITED_RED, "Visited"),
            (_CELL_EXPLORING_ORANGE, "Exploring"),
            (_CELL_PATH_GREEN, "Final Path"),
            (_CELL_WALL_BLACK, "Wall"),
        ]
        lx = 684
        for col, name in legend_items:
            swatch = pygame.Rect(lx, 56, 14, 14)
            pygame.draw.rect(surface, col, swatch, border_radius=3)
            pygame.draw.rect(surface, (62, 74, 92), swatch, width=1, border_radius=3)
            t = self._font_micro.render(name, True, _SLATE_MUTED)
            _blit_crisp(surface, t, (lx + 20, 54), fade)
            lx += t.get_width() + 36

        # Side-by-side BFS & DFS chambers
        chamber_y = 122
        chamber_h = 680
        chamber_w = (SCREEN_WIDTH - self.MARGIN * 2 - 28) // 2
        left_rect = pygame.Rect(self.MARGIN, chamber_y, chamber_w, chamber_h)
        right_rect = pygame.Rect(self.MARGIN + chamber_w + 28, chamber_y, chamber_w, chamber_h)

        self._draw_algo_chamber(
            surface,
            left_rect,
            "Breadth-First Search (BFS)",
            "FIFO Queue  ·  Wavefront Shortest Path",
            MENU_AMBER_WARM,
            self.bfs_steps,
            self.bfs_time_ms,
            fade,
        )
        self._draw_algo_chamber(
            surface,
            right_rect,
            "Depth-First Search (DFS)",
            "LIFO Stack  ·  Deep Branch Exploration",
            _COOL_BLUE,
            self.dfs_steps,
            self.dfs_time_ms,
            fade,
        )

        # Bottom borderless horror controls + clean non-overlapping shortcut hint
        self.action_bar.draw(surface, fade, self.playing)
        hint = self._font_micro.render(
            "Space Play  ·  Right Step  ·  R Reset  ·  N Maze",
            True,
            (164, 172, 184),
        )
        _blit_crisp(surface, hint, (SCREEN_WIDTH - self.MARGIN - hint.get_width() - 108, SCREEN_HEIGHT - 60), fade)
