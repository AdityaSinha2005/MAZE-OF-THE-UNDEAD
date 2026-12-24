"""Screen 3: Dark-Horror Main Gameplay Screen with live BFS/DFS Pursuit Engine."""

import math
import random
from typing import Dict, List, Optional, Tuple
import pygame

from game.config import (
    ALGO_BFS,
    ALGO_DFS,
    DIFFICULTIES,
    LEVEL_CONFIGS,
    MAX_LEVELS,
    TILE_FLOOR,
    TILE_WALL,
)
from game.entities.crystal import EnergyCrystal, ExitGate, build_crystals
from game.entities.player import Player
from game.entities.zombie import Zombie
from game.graphics.sprites import draw_crystal, draw_exit_door, draw_survivor, draw_zombie
from game.maze.generator import MazeData, generate_maze
from game.maze.pathfinding import find_path
from game.screens.base import BaseScreen, ScreenContext
from game.screens.mobile_ui import (
    MobileActionBar,
    TouchDPad,
    draw_smoked_panel as draw_m_smoked_panel,
)
from game.screens.menu_scene import (
    MENU_AMBER_CORE,
    MENU_AMBER_WARM,
    MENU_BG_BASE,
    MENU_BLOOD_RED,
    MENU_OFF_WHITE,
    _clamp,
    _load_serif_font,
)
from game.state import PathfindingMetrics

_COOL_BLUE: Tuple[int, int, int] = (108, 178, 236)
_SLATE_MUTED: Tuple[int, int, int] = (188, 194, 206)
_GLASS_BG: Tuple[int, int, int] = (10, 14, 21)
_GLASS_INNER: Tuple[int, int, int] = (14, 19, 28)
_GLASS_BORDER: Tuple[int, int, int] = (48, 60, 78)
_WALL_FILL: Tuple[int, int, int] = (11, 15, 22)
_WALL_EDGE: Tuple[int, int, int] = (76, 98, 128)
_FLOOR_DARK: Tuple[int, int, int] = (18, 24, 34)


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


class _GameplayActionBar:
    """Borderless serif controls along the bottom of the gameplay screen."""

    def __init__(self, items: List[Tuple[str, str, int]]) -> None:
        self.items = items
        self.hovered_id: Optional[str] = None
        self._font = _load_serif_font(22, bold=False)
        self._font_bold = _load_serif_font(23, bold=True)
        self._weights: Dict[str, float] = {aid: 0.0 for aid, _, _ in items}
        self._rects: Dict[str, pygame.Rect] = {}
        y = 842
        for aid, lbl, x in items:
            w, h = self._font_bold.size(lbl)
            self._rects[aid] = pygame.Rect(x - 8, y - 6, w + 20, h + 14)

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
            target = 1.0 if aid == self.hovered_id else 0.0
            self._weights[aid] += (target - self._weights[aid]) * rate

    def hit_test(self, event: pygame.event.Event) -> Optional[str]:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for aid, rect in self._rects.items():
                if rect.collidepoint(event.pos):
                    return aid
        return None

    def draw(self, surface: pygame.Surface) -> None:
        y = 842
        for aid, lbl, x in self.items:
            w = self._weights[aid]
            is_hover = aid == self.hovered_id
            base_c = (172, 180, 192)
            r = int(base_c[0] + (MENU_OFF_WHITE[0] - base_c[0]) * w)
            g = int(base_c[1] + (MENU_OFF_WHITE[1] - base_c[1]) * w)
            b = int(base_c[2] + (MENU_OFF_WHITE[2] - base_c[2]) * w)

            font = self._font_bold if is_hover else self._font
            txt = font.render(lbl, True, (r, g, b))
            surface.blit(txt, (x, y - (1 if is_hover else 0)))

            if w > 0.05:
                line_w = int(txt.get_width() * w)
                pygame.draw.line(
                    surface,
                    MENU_BLOOD_RED,
                    (x, y + txt.get_height() + 3),
                    (x + line_w, y + txt.get_height() + 3),
                    2,
                )


class GameplayScreen(BaseScreen):
    """Core Pac-Man-inspired dark survival horror maze gameplay screen."""

    MAZE_VIEW_RECT = pygame.Rect(42, 114, 996, 706)
    SIDE_PANEL_RECT = pygame.Rect(1058, 114, 340, 706)
    MOBILE_MAZE_RECT = pygame.Rect(16, 188, 508, 490)

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.maze: Optional[MazeData] = None
        self.player: Optional[Player] = None
        self.crystals: List[EnergyCrystal] = []
        self.exit_gate: Optional[ExitGate] = None
        self.zombies: List[Zombie] = []
        self.metrics: PathfindingMetrics = PathfindingMetrics()

        self.shake_timer: float = 0.0
        self.banner_text: str = ""
        self.banner_color: Tuple[int, int, int] = MENU_AMBER_WARM
        self.banner_timer: float = 0.0
        self.level_transition_timer: float = 0.0
        self.wall_surface: Optional[pygame.Surface] = None
        self._tile_size: int = 32
        self._maze_origin: Tuple[int, int] = (42, 114)
        self._beam_angle: float = 0.0
        self._sparks: List[dict] = []
        self._compare_len: int = 0
        self._last_recalc_seen: int = -1
        self._danger_level: float = 0.0
        self._heartbeat_timer: float = 0.8

        self._font_title = _load_serif_font(24, bold=True)
        self._font_sec = _load_serif_font(21, bold=True)
        self._font_label = _load_sans(13, bold=True)
        self._font_val = _load_mono(18, bold=True)
        self._font_val_lg = _load_mono(22, bold=True)
        self._font_small = _load_sans(14, bold=False)
        self._font_micro = _load_sans(13, bold=True)

        self._flashlight_tex = self._build_survivor_cone_tex()
        self._torch_mask_tex = self._build_torch_cutout_tex()
        self.action_bar = _GameplayActionBar(
            [
                ("PAUSE", "Pause", 44),
                ("RESTART", "Restart", 148),
                ("VISUALIZER", "Visualize AI", 272),
                ("MAIN_MENU", "Main Menu", 446),
            ]
        )

        # Mobile 540x960 portrait layout state & touch controls
        self._baked_is_mobile: bool = False
        self._m_font_val_sm = _load_mono(15, bold=True)
        self._touch_dpad = TouchDPad(center_x=122, center_y=822, btn_size=50, gap=8)
        self._m_action_bar = MobileActionBar(
            [
                ("SWAP_AI", "AI: BFS"),
                ("TORCH", "Torch: OFF"),
                ("PAUSE", "Pause"),
                ("RESTART", "Restart"),
                ("VISUALIZER", "Visualize"),
                ("MAIN_MENU", "Main Menu"),
            ],
            font_size=15,
        )
        self._m_action_bar.layout_grid(y=740, cols=2, margin_x=236, total_w=540 + 212, btn_h=44, gap_x=10, gap_y=10)
        # Explicitly fit right-half panel (x=236..524, total usable width 288)
        rw = (288 - 10) // 2
        for idx in range(len(self._m_action_bar.items)):
            r_col = idx % 2
            r_row = idx // 2
            self._m_action_bar.rects[idx] = pygame.Rect(236 + r_col * (rw + 10), 742 + r_row * 54, rw, 44)

    def _build_survivor_cone_tex(self) -> pygame.Surface:
        """Pre-bake soft warm-amber flashlight cone projected ahead of the survivor."""
        gw, gh = 160, 110
        ox, oy = 14.0, gh * 0.5
        max_r = gw - ox - 4.0
        half_ang = math.radians(28.0)

        surf = pygame.Surface((gw, gh), pygame.SRCALPHA)
        for y in range(gh):
            dy = y - oy
            for x in range(gw):
                dx = x - ox
                if dx < 0:
                    continue
                dist = math.hypot(dx, dy)
                if dist > max_r:
                    continue
                if dist < 5.0:
                    ang_fall = 1.0
                else:
                    norm_a = abs(math.atan2(dy, dx)) / half_ang
                    if norm_a >= 1.0:
                        continue
                    ang_fall = math.exp(-2.8 * norm_a * norm_a) * (1.0 - norm_a ** 3)
                norm_d = dist / max_r
                dist_fall = (1.0 - norm_d ** 1.35)
                a = int(68 * ang_fall * dist_fall)
                if a > 0:
                    surf.set_at((x, y), (*MENU_AMBER_WARM, a))
        return pygame.transform.smoothscale(surf, (240, 165))

    def _build_torch_cutout_tex(self) -> pygame.Surface:
        """Pre-bake dark shroud cutout (black outside, transparent inside survivor lantern & cone)."""
        gw, gh = 160, 120
        cx, cy = 44.0, gh * 0.5
        surf = pygame.Surface((gw, gh), pygame.SRCALPHA)
        half_ang = math.radians(32.0)

        for y in range(gh):
            dy = y - cy
            for x in range(gw):
                dx = x - cx
                dist = math.hypot(dx, dy)
                # Close personal lantern aura + extended directional cone
                aura = _clamp(1.0 - (dist / 24.0) ** 1.6)
                cone = 0.0
                if dx >= 0 and dist < 110.0:
                    norm_a = abs(math.atan2(dy, dx)) / half_ang
                    if norm_a < 1.0:
                        ang_f = math.exp(-2.4 * norm_a * norm_a) * (1.0 - norm_a ** 3)
                        dist_f = _clamp(1.0 - (dist / 110.0) ** 1.35)
                        cone = ang_f * dist_f
                lit = max(aura, cone)
                alpha = int(232 * (1.0 - lit))
                if alpha > 0:
                    surf.set_at((x, y), (4, 6, 10, alpha))
        return pygame.transform.smoothscale(surf, (560, 420))

    def switch_live_algorithm(self, ctx: ScreenContext) -> str:
        """Toggle BFS <-> DFS live mid-run and notify active zombies."""
        new_algo = ALGO_DFS if ctx.run_state.algorithm == ALGO_BFS else ALGO_BFS
        ctx.run_state.algorithm = new_algo
        for z in self.zombies:
            z.algorithm = new_algo
            z.dfs_commit_remaining = 0
        self._last_recalc_seen = -1
        self.metrics.algorithm = new_algo
        ctx.sound.play("flashlight_click")
        label = "DFS (Deep Branch)" if new_algo == ALGO_DFS else "BFS (Shortest Path)"
        col = _COOL_BLUE if new_algo == ALGO_DFS else MENU_AMBER_WARM
        self._show_banner(f"Live AI Switched -> {label}", col, duration=2.2)
        return new_algo

    def start_new_run(self, ctx: ScreenContext) -> None:
        """Initialize a fresh 3-level arcade run."""
        ctx.run_state.reset_for_new_run()
        self._setup_level(ctx)

    def _setup_level(self, ctx: ScreenContext) -> None:
        """Build maze, crystals, survivor, exit door, and zombies for `ctx.run_state.level`."""
        diff = DIFFICULTIES.get(ctx.run_state.difficulty, DIFFICULTIES["MEDIUM"])
        lvl_cfg = LEVEL_CONFIGS.get(ctx.run_state.level, LEVEL_CONFIGS[1])

        self.maze = generate_maze(
            cols=diff.cols,
            rows=diff.rows,
            crystal_count=diff.crystal_count,
            zombie_count=lvl_cfg.zombie_count,
            braid_factor=diff.braid_factor,
        )
        self.player = Player(self.maze.player_spawn, diff.player_speed)
        self.crystals = build_crystals(self.maze.crystal_spawns)
        self.exit_gate = ExitGate(self.maze.exit_pos, unlocked=False)

        z_speed = diff.zombie_base_speed * lvl_cfg.speed_multiplier
        self.zombies = [
            Zombie(
                zombie_id=idx,
                spawn=spawn,
                speed_tiles_per_sec=z_speed,
                start_delay_sec=lvl_cfg.start_delay_sec + idx * 0.45,
                algorithm=ctx.run_state.algorithm,
            )
            for idx, spawn in enumerate(self.maze.zombie_spawns)
        ]

        ctx.run_state.crystals_total_in_level = len(self.crystals)
        ctx.run_state.crystals_remaining = len(self.crystals)
        ctx.run_state.level_time_sec = 0.0

        self.metrics = PathfindingMetrics(algorithm=ctx.run_state.algorithm)
        self.level_transition_timer = 0.0
        self.shake_timer = 0.0
        self._beam_angle = 0.0
        self._sparks = []
        self._compare_len = 0
        self._last_recalc_seen = -1
        self._danger_level = 0.0
        self._heartbeat_timer = 0.8
        self._show_banner(
            f"Level {ctx.run_state.level} of {MAX_LEVELS}  —  Collect {len(self.crystals)} crystals to unlock the exit",
            MENU_AMBER_WARM,
            duration=2.6,
        )
        self._bake_maze_surface(self.MOBILE_MAZE_RECT if ctx.is_mobile else self.MAZE_VIEW_RECT, ctx.is_mobile)

    def _active_maze_rect(self, ctx: ScreenContext) -> pygame.Rect:
        return self.MOBILE_MAZE_RECT if ctx.is_mobile else self.MAZE_VIEW_RECT

    def _show_banner(self, text: str, color: Tuple[int, int, int], duration: float = 2.0) -> None:
        self.banner_text = text
        self.banner_color = color
        self.banner_timer = duration

    def _bake_maze_surface(
        self,
        view_rect: Optional[pygame.Rect] = None,
        is_mobile: bool = False,
    ) -> None:
        """Pre-render weathered stone dungeon walls and subtle slate floor tiles."""
        assert self.maze is not None
        if view_rect is None:
            view_rect = self.MAZE_VIEW_RECT
        self._baked_is_mobile = is_mobile
        pad = 14 if is_mobile else 24
        tile = min(
            (view_rect.width - pad) // self.maze.cols,
            (view_rect.height - pad) // self.maze.rows,
        )
        self._tile_size = max(14, tile)
        grid_w = self._tile_size * self.maze.cols
        grid_h = self._tile_size * self.maze.rows
        ox = view_rect.x + (view_rect.width - grid_w) // 2
        oy = view_rect.y + (view_rect.height - grid_h) // 2
        self._maze_origin = (ox, oy)

        surf = pygame.Surface((grid_w, grid_h))
        surf.fill(_FLOOR_DARK)

        for r in range(self.maze.rows):
            for c in range(self.maze.cols):
                x = c * self._tile_size
                y = r * self._tile_size
                cell_rect = pygame.Rect(x, y, self._tile_size, self._tile_size)

                if self.maze.grid[r][c] == TILE_WALL:
                    pygame.draw.rect(surf, _WALL_FILL, cell_rect)
                    # Subtle stone bevel inside wall block
                    if self._tile_size >= 20:
                        pygame.draw.rect(surf, (15, 20, 30), cell_rect.inflate(-6, -6), width=1)
                    # Crisp cool-slate edges wherever wall meets walkable corridor
                    if r > 0 and self.maze.grid[r - 1][c] == TILE_FLOOR:
                        pygame.draw.line(surf, _WALL_EDGE, (x, y), (x + self._tile_size - 1, y), 2)
                    if r + 1 < self.maze.rows and self.maze.grid[r + 1][c] == TILE_FLOOR:
                        pygame.draw.line(
                            surf,
                            _WALL_EDGE,
                            (x, y + self._tile_size - 1),
                            (x + self._tile_size - 1, y + self._tile_size - 1),
                            2,
                        )
                    if c > 0 and self.maze.grid[r][c - 1] == TILE_FLOOR:
                        pygame.draw.line(surf, _WALL_EDGE, (x, y), (x, y + self._tile_size - 1), 2)
                    if c + 1 < self.maze.cols and self.maze.grid[r][c + 1] == TILE_FLOOR:
                        pygame.draw.line(
                            surf,
                            _WALL_EDGE,
                            (x + self._tile_size - 1, y),
                            (x + self._tile_size - 1, y + self._tile_size - 1),
                            2,
                        )
                else:
                    pygame.draw.rect(surf, (23, 31, 44), cell_rect, width=1)

        self.wall_surface = surf

    def _held_direction(self, ctx: ScreenContext, mouse_pos: Tuple[int, int]) -> Tuple[int, int]:
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            return (0, -1)
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            return (0, 1)
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            return (-1, 0)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            return (1, 0)
        if ctx.is_mobile:
            held = self._touch_dpad.update_held(mouse_pos, bool(pygame.mouse.get_pressed()[0]))
            if held is not None:
                return held
        return (0, 0)

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if ctx.is_mobile and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            dpad_dir = self._touch_dpad.direction_for_pos(event.pos)
            if dpad_dir is not None and self.player is not None:
                self.player.set_desired_direction(dpad_dir)
                return None

        clicked = (
            self._m_action_bar.hit_test(event.pos)
            if (ctx.is_mobile and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)
            else self.action_bar.hit_test(event)
        )
        if clicked == "SWAP_AI":
            self.switch_live_algorithm(ctx)
            return None
        if clicked == "TORCH":
            ctx.settings.torchlight_mode = not ctx.settings.torchlight_mode
            ctx.sound.play("flashlight_click")
            state_lbl = "ON" if ctx.settings.torchlight_mode else "OFF"
            self._show_banner(f"Torchlight Darkness Mode: {state_lbl}", MENU_AMBER_WARM, duration=1.6)
            return None
        if clicked == "PAUSE":
            ctx.sound.play("menu_move")
            return "PAUSE"
        if clicked == "RESTART":
            ctx.sound.play("flashlight_click")
            self.start_new_run(ctx)
            return None
        if clicked == "VISUALIZER":
            ctx.sound.play("menu_move")
            return "VISUALIZER"
        if clicked == "MAIN_MENU":
            ctx.sound.play("menu_move")
            return "MAIN_MENU"

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                ctx.sound.play("menu_move")
                return "PAUSE"
            if event.key == pygame.K_r:
                ctx.sound.play("flashlight_click")
                self.start_new_run(ctx)
                return None
            if event.key == pygame.K_v:
                ctx.sound.play("menu_move")
                return "VISUALIZER"
            if event.key == pygame.K_TAB:
                self.switch_live_algorithm(ctx)
                return None
            if event.key == pygame.K_f:
                ctx.settings.torchlight_mode = not ctx.settings.torchlight_mode
                ctx.sound.play("flashlight_click")
                state_lbl = "ON" if ctx.settings.torchlight_mode else "OFF"
                self._show_banner(f"Torchlight Darkness Mode: {state_lbl}", MENU_AMBER_WARM, duration=1.6)
                return None
            if self.player is not None:
                dir_map = {
                    pygame.K_UP: (0, -1),
                    pygame.K_w: (0, -1),
                    pygame.K_DOWN: (0, 1),
                    pygame.K_s: (0, 1),
                    pygame.K_LEFT: (-1, 0),
                    pygame.K_a: (-1, 0),
                    pygame.K_RIGHT: (1, 0),
                    pygame.K_d: (1, 0),
                }
                if event.key in dir_map:
                    self.player.set_desired_direction(dir_map[event.key])
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        if self.maze is not None and self._baked_is_mobile != ctx.is_mobile:
            self._bake_maze_surface(self._active_maze_rect(ctx), ctx.is_mobile)
        if ctx.is_mobile:
            self._m_action_bar.handle_mouse_motion(mouse_pos)
            self._m_action_bar.items[0] = ("SWAP_AI", f"AI: {ctx.run_state.algorithm}")
            self._m_action_bar.items[1] = ("TORCH", f"Torch: {'ON' if ctx.settings.torchlight_mode else 'OFF'}")
        else:
            self.action_bar.update(dt, mouse_pos, ctx)

        if self.banner_timer > 0.0:
            self.banner_timer = max(0.0, self.banner_timer - dt)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)

        if self.maze is None or self.player is None or self.exit_gate is None:
            return None

        if self.level_transition_timer > 0.0:
            self.level_transition_timer -= dt
            if self.level_transition_timer <= 0.0:
                ctx.run_state.level += 1
                self._setup_level(ctx)
            return None

        ctx.run_state.elapsed_time_sec += dt
        ctx.run_state.level_time_sec += dt

        # 1. Player movement + smooth flashlight aim easing
        self.player.update(dt, self.maze, self._held_direction(ctx, mouse_pos))
        target_ang = math.atan2(self.player.facing[1], self.player.facing[0])
        diff = (target_ang - self._beam_angle + math.pi) % math.tau - math.pi
        self._beam_angle += diff * min(1.0, dt * 14.0)

        # 2. Collect energy crystals
        p_col, p_row = self.player.grid_pos
        remaining = 0
        for crystal in self.crystals:
            if not crystal.collected:
                if crystal.pos == (p_col, p_row):
                    crystal.collected = True
                    ctx.run_state.score += 100 * ctx.run_state.level
                    ctx.run_state.total_crystals_collected += 1
                    ctx.sound.play("crystal")
                    for sp_i in range(10):
                        ang = (sp_i / 10.0) * math.tau + random.uniform(-0.2, 0.2)
                        spd = random.uniform(35.0, 85.0)
                        self._sparks.append(
                            {
                                "gx": p_col + 0.5,
                                "gy": p_row + 0.5,
                                "vx": math.cos(ang) * spd,
                                "vy": math.sin(ang) * spd,
                                "life": 0.42,
                                "max_life": 0.42,
                            }
                        )
                else:
                    remaining += 1
        ctx.run_state.crystals_remaining = remaining

        # Update crystal pickup spark motes
        if self._sparks:
            kept: List[dict] = []
            for sp in self._sparks:
                sp["life"] -= dt
                if sp["life"] > 0.0:
                    sp["gx"] += (sp["vx"] * dt) / max(16, self._tile_size)
                    sp["gy"] += (sp["vy"] * dt) / max(16, self._tile_size)
                    kept.append(sp)
            self._sparks = kept

        # 3. Exit lock/unlock
        just_unlocked = self.exit_gate.update_lock_state(remaining, dt)
        if just_unlocked:
            ctx.sound.play("unlock")
            self._show_banner("All crystals collected — Exit door unlocked!", MENU_AMBER_WARM, duration=2.6)

        # 4. Exit cleared check
        if self.exit_gate.unlocked and self.player.grid_pos == self.exit_gate.pos:
            ctx.run_state.score += 500 * ctx.run_state.level
            ctx.run_state.zombies_evaded += len(self.zombies)
            if ctx.run_state.level < MAX_LEVELS:
                ctx.sound.play("unlock")
                self.level_transition_timer = 1.6
                self._show_banner(
                    f"Sector 0{ctx.run_state.level} cleared! Entering Sector 0{ctx.run_state.level + 1}...",
                    MENU_AMBER_WARM,
                    duration=1.6,
                )
                return None
            else:
                ctx.sound.play("victory")
                return "VICTORY"

        # 5. Zombie AI update (with soft loop-splitting avoidance across zombies)
        for idx, z in enumerate(self.zombies):
            avoid_cells = set()
            for other_idx, other in enumerate(self.zombies):
                if other_idx == idx or other.delay_timer > 0.0:
                    continue
                if other.grid_pos != self.player.grid_pos:
                    avoid_cells.add(other.grid_pos)
                if other.moving and other.target_pos != self.player.grid_pos:
                    avoid_cells.add(other.target_pos)
                for step_pos in other.remaining_path[1:3]:
                    if step_pos != self.player.grid_pos:
                        avoid_cells.add(step_pos)
            avoid_cells.discard(z.grid_pos)
            z.update(dt, self.maze, self.player.grid_pos, blocked_cells=avoid_cells)

        lead = self.zombies[0] if self.zombies else None
        if lead is not None:
            self.metrics.algorithm = ctx.run_state.algorithm
            self.metrics.zombie_status = lead.status
            if lead.last_result is not None:
                self.metrics.visited_nodes = lead.last_result.visited_count
                self.metrics.path_length = max(0, len(lead.last_result.path) - 1)
                self.metrics.execution_time_ms = lead.last_result.execution_time_ms
                self.metrics.frontier_preview = lead.last_result.frontier_snapshot
                # Compute counterfactual path length once per zombie step recalc
                if lead.recalc_count != self._last_recalc_seen:
                    self._last_recalc_seen = lead.recalc_count
                    other_algo = ALGO_DFS if ctx.run_state.algorithm == ALGO_BFS else ALGO_BFS
                    other_res = find_path(other_algo, self.maze.grid, lead.grid_pos, self.player.grid_pos)
                    self._compare_len = max(0, len(other_res.path) - 1) if other_res.found else 0

        # Compute proximity danger & heartbeat audio when an awake zombie closes in
        min_dist = 99.0
        px_v, py_v = self.player.visual_pos
        for z in self.zombies:
            if z.delay_timer <= 0.0:
                zx_v, zy_v = z.visual_pos
                min_dist = min(min_dist, math.hypot(px_v - zx_v, py_v - zy_v))
        target_danger = _clamp((4.5 - min_dist) / 3.5) if min_dist < 4.5 else 0.0
        self._danger_level += (target_danger - self._danger_level) * min(1.0, dt * 6.0)
        if self._danger_level > 0.15:
            hb_interval = 0.95 - 0.48 * self._danger_level
            self._heartbeat_timer -= dt
            if self._heartbeat_timer <= 0.0:
                self._heartbeat_timer = hb_interval
                ctx.sound.play("heartbeat", volume_scale=0.35 + 0.45 * self._danger_level)

        # 6. Zombie collision with survivor
        if self.player.invuln_timer <= 0.0:
            px, py = self.player.visual_pos
            for z in self.zombies:
                if z.delay_timer > 0.0:
                    continue
                zx, zy = z.visual_pos
                dist_sq = (px - zx) ** 2 + (py - zy) ** 2
                if dist_sq < 0.34:
                    ctx.run_state.lives -= 1
                    ctx.sound.play("hit")
                    if ctx.settings.screen_shake:
                        self.shake_timer = 0.35
                    if ctx.run_state.lives <= 0:
                        ctx.sound.play("game_over")
                        return "GAME_OVER"
                    self.player.reset_to_spawn()
                    for zm in self.zombies:
                        zm.reset_to_spawn(extra_delay=1.4)
                    self._show_banner(
                        f"Caught by the undead! {ctx.run_state.lives} lives remaining",
                        MENU_BLOOD_RED,
                        duration=2.0,
                    )
                    break

        return None

    def _draw_mobile_hud_and_controls(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        # Top compact HUD
        hud = pygame.Rect(16, 12, 508, 66)
        self._draw_smoked_panel(surface, hud, accent=MENU_BLOOD_RED)
        cols = [
            ("SCORE", f"{ctx.run_state.score:05d}", MENU_OFF_WHITE, 18),
            ("CRYSTALS", f"{ctx.run_state.crystals_remaining:02d}/{ctx.run_state.crystals_total_in_level:02d}", MENU_AMBER_CORE if ctx.run_state.crystals_remaining == 0 else MENU_AMBER_WARM, 118),
            ("LEVEL", f"{ctx.run_state.level}/{MAX_LEVELS}", MENU_OFF_WHITE, 232),
            ("LIVES", "", MENU_BLOOD_RED, 314),
            ("TIME", f"{int(ctx.run_state.elapsed_time_sec)//60:02d}:{int(ctx.run_state.elapsed_time_sec)%60:02d}", MENU_AMBER_WARM, 422),
        ]
        for lbl, val, vcol, dx in cols:
            surface.blit(self._font_label.render(lbl, True, _SLATE_MUTED), (hud.x + dx, hud.y + 10))
            if lbl == "LIVES":
                for i in range(3):
                    lx = hud.x + dx + 8 + i * 22
                    ly = hud.y + 42
                    alive = i < ctx.run_state.lives
                    pygame.draw.circle(surface, MENU_BLOOD_RED if alive else (36, 42, 52), (lx, ly), 7)
                    if alive:
                        pygame.draw.circle(surface, MENU_OFF_WHITE, (lx - 2, ly - 2), 2)
            else:
                surface.blit(self._font_val.render(val, True, vcol), (hud.x + dx, hud.y + 30))

        # Slim Pursuit Engine telemetry strip
        algo = ctx.run_state.algorithm
        algo_col = MENU_AMBER_WARM if algo == ALGO_BFS else _COOL_BLUE
        tele = pygame.Rect(16, 86, 508, 92)
        self._draw_smoked_panel(surface, tele, accent=algo_col)

        surface.blit(self._font_small.render(f"Pursuit Engine · {algo}", True, algo_col), (tele.x + 14, tele.y + 8))
        unlocked = self.exit_gate.unlocked if self.exit_gate else False
        obj_txt = "EXIT UNLOCKED!" if unlocked else f"Gather {ctx.run_state.crystals_remaining} crystals"
        obj_s = self._font_micro.render(obj_txt, True, MENU_AMBER_CORE if unlocked else MENU_AMBER_WARM)
        surface.blit(obj_s, (tele.right - obj_s.get_width() - 14, tele.y + 10))

        pygame.draw.line(surface, _GLASS_BORDER, (tele.x + 14, tele.y + 31), (tele.right - 14, tele.y + 31), 1)

        other_lbl = "BFS" if algo == ALGO_DFS else "DFS"
        path_txt = (
            f"{self.metrics.path_length:02d} ({other_lbl}:{self._compare_len:02d})"
            if self._compare_len > 0
            else f"{self.metrics.path_length:02d}t"
        )
        m_items = [
            ("VISITED", f"{self.metrics.visited_nodes:03d}", MENU_OFF_WHITE, 14),
            ("PATH", path_txt, algo_col, 96),
            ("TIME", f"{self.metrics.execution_time_ms:.2f}ms", MENU_OFF_WHITE, 232),
            ("STATE", self.metrics.zombie_status.title(), MENU_BLOOD_RED if ("HUNT" in self.metrics.zombie_status or "STALK" in self.metrics.zombie_status) else MENU_AMBER_WARM, 326),
        ]
        for lbl, val, col, dx in m_items:
            surface.blit(self._font_micro.render(lbl, True, _SLATE_MUTED), (tele.x + dx, tele.y + 40))
            surface.blit(self._m_font_val_sm.render(val, True, col), (tele.x + dx, tele.y + 59))

        # Bottom touch D-pad & action grid
        self._touch_dpad.draw(surface, accent=algo_col)
        self._m_action_bar.items[0] = ("SWAP_AI", f"AI: {ctx.run_state.algorithm}")
        self._m_action_bar.items[1] = ("TORCH", f"Torch: {'ON' if ctx.settings.torchlight_mode else 'OFF'}")
        self._m_action_bar.draw(surface, primary_id="SWAP_AI", accent=algo_col)

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        if self.maze is not None and self._baked_is_mobile != ctx.is_mobile:
            self._bake_maze_surface(self._active_maze_rect(ctx), ctx.is_mobile)
        surface.fill(MENU_BG_BASE)
        if ctx.is_mobile:
            self._draw_maze_area(surface, ctx)
            self._draw_mobile_hud_and_controls(surface, ctx)
            return
        self._draw_top_hud(surface, ctx)
        self._draw_maze_area(surface, ctx)
        self._draw_side_telemetry(surface, ctx)
        self._draw_bottom_controls(surface)

    def _draw_smoked_panel(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        accent: Optional[Tuple[int, int, int]] = None,
    ) -> None:
        panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (*_GLASS_BG, 225), panel.get_rect(), border_radius=8)
        pygame.draw.rect(panel, (*_GLASS_BORDER, 210), panel.get_rect(), width=1, border_radius=8)
        if accent is not None:
            pygame.draw.rect(panel, (*accent, 210), pygame.Rect(0, 14, 3, rect.height - 28), border_radius=2)
        surface.blit(panel, rect.topleft)

    def _draw_top_hud(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        hud_rect = pygame.Rect(42, 24, 1356, 74)
        self._draw_smoked_panel(surface, hud_rect, accent=MENU_BLOOD_RED)

        lvl_cfg = LEVEL_CONFIGS.get(ctx.run_state.level, LEVEL_CONFIGS[1])
        surface.blit(self._font_title.render("Maze of the Undead", True, MENU_OFF_WHITE), (66, 33))
        surface.blit(self._font_micro.render(lvl_cfg.name, True, _SLATE_MUTED), (66, 67))

        # Score
        surface.blit(self._font_label.render("Score", True, _SLATE_MUTED), (404, 35))
        surface.blit(self._font_val_lg.render(f"{ctx.run_state.score:06d}", True, MENU_OFF_WHITE), (404, 54))

        # Crystals remaining
        rem = ctx.run_state.crystals_remaining
        tot = ctx.run_state.crystals_total_in_level
        c_col = MENU_AMBER_CORE if rem == 0 else MENU_AMBER_WARM
        surface.blit(self._font_label.render("Crystals Left", True, _SLATE_MUTED), (584, 35))
        surface.blit(self._font_val_lg.render(f"{rem:02d} / {tot:02d}", True, c_col), (584, 54))

        # Lives remaining
        surface.blit(self._font_label.render("Lives", True, _SLATE_MUTED), (796, 35))
        for i in range(3):
            lx = 805 + i * 26
            ly = 68
            alive = i < ctx.run_state.lives
            pygame.draw.circle(surface, MENU_BLOOD_RED if alive else (36, 42, 52), (lx, ly), 8)
            if alive:
                pygame.draw.circle(surface, MENU_OFF_WHITE, (lx - 2, ly - 2), 2)

        # Level
        surface.blit(self._font_label.render("Level", True, _SLATE_MUTED), (976, 35))
        surface.blit(
            self._font_val_lg.render(f"{ctx.run_state.level} / {MAX_LEVELS}", True, MENU_OFF_WHITE),
            (976, 54),
        )

        # Mission time
        surface.blit(self._font_label.render("Mission Time", True, _SLATE_MUTED), (1166, 35))
        mins = int(ctx.run_state.elapsed_time_sec) // 60
        secs = int(ctx.run_state.elapsed_time_sec) % 60
        surface.blit(self._font_val_lg.render(f"{mins:02d}:{secs:02d}", True, MENU_AMBER_WARM), (1166, 54))

    def _draw_maze_area(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        mv = self._active_maze_rect(ctx)
        self._draw_smoked_panel(surface, mv)
        if self.maze is None or self.wall_surface is None:
            return

        shake_x = 0
        shake_y = 0
        if self.shake_timer > 0.0:
            mag = int(6 * (self.shake_timer / 0.35))
            shake_x = random.randint(-mag, mag)
            shake_y = random.randint(-mag, mag)

        ox, oy = self._maze_origin
        ox += shake_x
        oy += shake_y

        prev_clip = surface.get_clip()
        surface.set_clip(mv.inflate(-6, -6))

        surface.blit(self.wall_surface, (ox, oy))

        # Soft warm flashlight pool projected in front of survivor
        if self.player is not None:
            px, py = self.player.visual_pos
            scx = ox + (px + 0.5) * self._tile_size
            scy = oy + (py + 0.5) * self._tile_size
            ang_deg = -math.degrees(self._beam_angle)
            rot_cone = pygame.transform.rotozoom(self._flashlight_tex, ang_deg, 1.0)
            dx_local = -(self._flashlight_tex.get_width() * (0.5 - 14.0 / 160.0))
            cx = scx - dx_local * math.cos(self._beam_angle)
            cy = scy - dx_local * math.sin(self._beam_angle)
            surface.blit(
                rot_cone,
                (int(cx - rot_cone.get_width() * 0.5), int(cy - rot_cone.get_height() * 0.5)),
            )

        # Optional zombie pathfinding overlay (warm amber for BFS, cool steel-blue for DFS)
        if ctx.settings.show_zombie_paths:
            path_col = MENU_AMBER_WARM if ctx.run_state.algorithm == ALGO_BFS else _COOL_BLUE
            path_surf = pygame.Surface(self.wall_surface.get_size(), pygame.SRCALPHA)
            for idx, z in enumerate(self.zombies):
                if z.last_result and idx == 0:
                    overlay = pygame.Surface((self._tile_size - 4, self._tile_size - 4), pygame.SRCALPHA)
                    overlay.fill((*path_col, 22))
                    for vc, vr in z.last_result.visited_order:
                        path_surf.blit(
                            overlay,
                            (vc * self._tile_size + 2, vr * self._tile_size + 2),
                        )
                rem_path = z.remaining_path
                if len(rem_path) >= 2:
                    pts = [
                        ((c + 0.5) * self._tile_size, (r + 0.5) * self._tile_size)
                        for c, r in rem_path
                    ]
                    pygame.draw.lines(path_surf, (*path_col, 145), False, pts, 2)
            surface.blit(path_surf, (ox, oy))

        # Exit door
        if self.exit_gate is not None:
            ec, er = self.exit_gate.pos
            exit_rect = pygame.Rect(
                ox + ec * self._tile_size,
                oy + er * self._tile_size,
                self._tile_size,
                self._tile_size,
            )
            draw_exit_door(surface, exit_rect, self.exit_gate.unlocked, self.anim_time)

        # Energy crystals + pickup spark burst
        for c in self.crystals:
            if not c.collected:
                cx = ox + (c.pos[0] + 0.5) * self._tile_size
                cy = oy + (c.pos[1] + 0.5) * self._tile_size
                draw_crystal(surface, cx, cy, self._tile_size, self.anim_time, c.phase)

        for sp in self._sparks:
            t = _clamp(sp["life"] / sp["max_life"])
            sx = int(ox + sp["gx"] * self._tile_size)
            sy = int(oy + sp["gy"] * self._tile_size)
            sp_s = pygame.Surface((8, 8), pygame.SRCALPHA)
            pygame.draw.circle(sp_s, (*MENU_AMBER_CORE, int(235 * t)), (4, 4), max(1, int(3 * t)))
            surface.blit(sp_s, (sx - 4, sy - 4))

        # Optional Torchlight Darkness Mode shroud (keeps survivor cone & close aura lit)
        if ctx.settings.torchlight_mode and self.player is not None:
            px, py = self.player.visual_pos
            scx = ox + (px + 0.5) * self._tile_size
            scy = oy + (py + 0.5) * self._tile_size
            ang_deg = -math.degrees(self._beam_angle)
            rot_shroud = pygame.transform.rotozoom(self._torch_mask_tex, ang_deg, 1.0)
            dx_local = -(self._torch_mask_tex.get_width() * (0.5 - 44.0 / 160.0))
            cx = scx - dx_local * math.cos(self._beam_angle)
            cy = scy - dx_local * math.sin(self._beam_angle)

            shroud_rect = pygame.Rect(
                int(cx - rot_shroud.get_width() * 0.5),
                int(cy - rot_shroud.get_height() * 0.5),
                rot_shroud.get_width(),
                rot_shroud.get_height(),
            )
            dark_fill = (4, 6, 10, 224)
            # Fill 4 strips around the rotated cutout so entire maze outside beam is dark
            for strip_r in (
                pygame.Rect(mv.left, mv.top, mv.width, max(0, shroud_rect.top - mv.top)),
                pygame.Rect(mv.left, shroud_rect.bottom, mv.width, max(0, mv.bottom - shroud_rect.bottom)),
                pygame.Rect(mv.left, max(mv.top, shroud_rect.top), max(0, shroud_rect.left - mv.left), max(0, min(mv.bottom, shroud_rect.bottom) - max(mv.top, shroud_rect.top))),
                pygame.Rect(shroud_rect.right, max(mv.top, shroud_rect.top), max(0, mv.right - shroud_rect.right), max(0, min(mv.bottom, shroud_rect.bottom) - max(mv.top, shroud_rect.top))),
            ):
                if strip_r.width > 0 and strip_r.height > 0:
                    st = pygame.Surface(strip_r.size, pygame.SRCALPHA)
                    st.fill(dark_fill)
                    surface.blit(st, strip_r.topleft)
            surface.blit(rot_shroud, shroud_rect.topleft)

            # Faint warm-gold beacon over unlocked exit so player can find escape in darkness
            if self.exit_gate is not None and self.exit_gate.unlocked:
                ec, er = self.exit_gate.pos
                ex = int(ox + (ec + 0.5) * self._tile_size)
                ey = int(oy + (er + 0.5) * self._tile_size)
                beacon = pygame.Surface((84, 84), pygame.SRCALPHA)
                pulse_e = 0.6 + 0.4 * math.sin(self.anim_time * 4.5)
                pygame.draw.circle(beacon, (*MENU_AMBER_WARM, int(38 * pulse_e)), (42, 42), 38)
                pygame.draw.circle(beacon, (*MENU_AMBER_CORE, int(85 * pulse_e)), (42, 42), 18)
                surface.blit(beacon, (ex - 42, ey - 42))
                draw_exit_door(
                    surface,
                    pygame.Rect(
                        ox + ec * self._tile_size,
                        oy + er * self._tile_size,
                        self._tile_size,
                        self._tile_size,
                    ),
                    True,
                    self.anim_time,
                )

        # Human Survivor ("ek banda")
        if self.player is not None:
            px, py = self.player.visual_pos
            draw_survivor(
                surface,
                ox + (px + 0.5) * self._tile_size,
                oy + (py + 0.5) * self._tile_size,
                self._tile_size,
                self.player.facing,
                self.player.anim_timer,
                self.player.invuln_timer,
            )

        # Undead Zombies
        for z in self.zombies:
            zx, zy = z.visual_pos
            draw_zombie(
                surface,
                ox + (zx + 0.5) * self._tile_size,
                oy + (zy + 0.5) * self._tile_size,
                self._tile_size,
                z.facing,
                z.anim_timer,
                algorithm=z.algorithm,
                dormant=z.delay_timer > 0.0,
            )

        # Subtle crimson proximity warning border when a zombie closes within 4.5 tiles
        if self._danger_level > 0.05:
            pulse_d = 0.65 + 0.35 * math.sin(self.anim_time * 9.0)
            da = int(135 * self._danger_level * pulse_d)
            d_surf = pygame.Surface(mv.size, pygame.SRCALPHA)
            pygame.draw.rect(d_surf, (*MENU_BLOOD_RED, da), d_surf.get_rect(), width=5, border_radius=8)
            surface.blit(d_surf, mv.topleft)

        surface.set_clip(prev_clip)

        # Banner toast inside maze top
        if self.banner_timer > 0.0 and self.banner_text:
            txt = self._font_small.render(self.banner_text, True, MENU_OFF_WHITE)
            b_rect = pygame.Rect(0, 0, min(mv.width - 20, txt.get_width() + 36), 34)
            b_rect.centerx = mv.centerx
            b_rect.top = mv.top + 12
            bg = pygame.Surface((b_rect.width, b_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(bg, (8, 11, 16, 232), bg.get_rect(), border_radius=5)
            pygame.draw.rect(bg, (*self.banner_color, 215), bg.get_rect(), width=1, border_radius=5)
            surface.blit(bg, b_rect.topleft)
            surface.blit(txt, txt.get_rect(center=b_rect.center))

    def _draw_side_telemetry(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        panel = self.SIDE_PANEL_RECT
        algo = ctx.run_state.algorithm
        algo_col = MENU_AMBER_WARM if algo == ALGO_BFS else _COOL_BLUE

        self._draw_smoked_panel(surface, panel, accent=algo_col)
        x = panel.x + 22
        y = panel.y + 18

        surface.blit(self._font_sec.render("Pursuit Engine", True, MENU_OFF_WHITE), (x, y))
        sub_algo = f"{algo}  ·  {'Shortest Path' if algo == ALGO_BFS else 'Deep Branch'}"
        surface.blit(self._font_micro.render(sub_algo, True, algo_col), (x, y + 30))
        pygame.draw.line(surface, _GLASS_BORDER, (x, y + 52), (panel.right - 22, y + 52), 1)

        y_stat = y + 66
        other_lbl = "BFS Shortest" if algo == ALGO_DFS else "DFS Route"
        path_val = (
            f"{self.metrics.path_length:02d}  ({other_lbl}: {self._compare_len:02d})"
            if self._compare_len > 0
            else f"{self.metrics.path_length:02d} tiles"
        )
        stats = [
            ("Selected Algorithm  [Tab]", algo, algo_col),
            ("Visited Nodes", f"{self.metrics.visited_nodes:03d}", MENU_OFF_WHITE),
            ("Path Length vs Other", path_val, algo_col),
            ("Execution Time", f"{self.metrics.execution_time_ms:.3f} ms", MENU_OFF_WHITE),
            (
                "Zombie Status",
                self.metrics.zombie_status.title(),
                MENU_BLOOD_RED if ("HUNT" in self.metrics.zombie_status or "STALK" in self.metrics.zombie_status) else MENU_AMBER_WARM,
            ),
        ]
        for label, val, col in stats:
            box = pygame.Rect(x, y_stat, panel.width - 44, 54)
            pygame.draw.rect(surface, _GLASS_INNER, box, border_radius=6)
            pygame.draw.rect(surface, _GLASS_BORDER, box, width=1, border_radius=6)
            surface.blit(self._font_label.render(label, True, _SLATE_MUTED), (box.x + 12, box.y + 8))
            surface.blit(self._font_val.render(val, True, col), (box.x + 12, box.y + 27))
            y_stat += 62

        # Frontier Queue / Stack Snapshot
        y_front = y_stat + 8
        front_lbl = "Frontier Queue (FIFO)" if algo == ALGO_BFS else "Active Stack (LIFO)"
        surface.blit(self._font_label.render(front_lbl, True, _SLATE_MUTED), (x, y_front))
        y_front += 22
        frontier_coords = self.metrics.frontier_preview[:4]
        if frontier_coords:
            for idx, (fc, fr) in enumerate(frontier_coords):
                pill = pygame.Rect(x + idx * 74, y_front, 68, 28)
                pygame.draw.rect(surface, _GLASS_INNER, pill, border_radius=5)
                pygame.draw.rect(surface, algo_col, pill, width=1, border_radius=5)
                pt = self._font_micro.render(f"({fc},{fr})", True, MENU_OFF_WHITE)
                surface.blit(pt, pt.get_rect(center=pill.center))
        else:
            surface.blit(self._font_small.render("Queue settled", True, _SLATE_MUTED), (x, y_front + 3))

        # Active Zombies Roster
        y_z = y_front + 46
        surface.blit(self._font_label.render(f"Active Undead ({len(self.zombies)})", True, _SLATE_MUTED), (x, y_z))
        y_z += 22
        for z in self.zombies:
            z_col = MENU_BLOOD_RED if z.delay_timer <= 0 else MENU_AMBER_WARM
            txt = f"Zombie {z.zombie_id + 1} @ {z.grid_pos} · {z.status.title()}"
            surface.blit(self._font_small.render(txt, True, z_col), (x, y_z))
            y_z += 22

        # Current Objective Footer Box
        obj_box = pygame.Rect(x, panel.bottom - 88, panel.width - 44, 68)
        unlocked = self.exit_gate.unlocked if self.exit_gate else False
        obj_col = MENU_AMBER_CORE if unlocked else MENU_AMBER_WARM
        pygame.draw.rect(surface, (24, 19, 14) if unlocked else _GLASS_INNER, obj_box, border_radius=6)
        pygame.draw.rect(surface, obj_col, obj_box, width=1, border_radius=6)
        surface.blit(self._font_label.render("Current Objective", True, _SLATE_MUTED), (obj_box.x + 12, obj_box.y + 10))
        obj_text = (
            "Reach the unlocked Exit!"
            if unlocked
            else f"Collect {ctx.run_state.crystals_remaining} more crystals"
        )
        surface.blit(self._font_val.render(obj_text, True, obj_col), (obj_box.x + 12, obj_box.y + 33))

    def _draw_bottom_controls(self, surface: pygame.Surface) -> None:
        self.action_bar.draw(surface)
        hint = self._font_micro.render(
            "WASD / Arrows Move  ·  Tab Switch BFS/DFS  ·  F Torchlight  ·  P Pause  ·  V Visualizer",
            True,
            (164, 172, 184),
        )
        surface.blit(hint, (1398 - hint.get_width(), 850))
