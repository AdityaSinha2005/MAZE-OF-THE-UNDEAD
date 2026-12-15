"""Screen 3: Main Gameplay Screen with central braided maze, HUD, and live AI telemetry."""

import math
import random
from typing import List, Optional, Tuple
import pygame

from game.config import (
    ALGO_BFS,
    BG_PANEL,
    BG_PRIMARY,
    BG_SECONDARY,
    BLOOD_RED,
    BORDER_DARK,
    CRYSTAL_CYAN,
    DIFFICULTIES,
    EXIT_LOCKED,
    LEVEL_CONFIGS,
    MAX_LEVELS,
    MUTED_GREY,
    NEON_GREEN,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SURVIVOR_YELLOW,
    TILE_FLOOR,
    TILE_WALL,
    TOXIC_PURPLE,
    WHITE,
)
from game.entities.crystal import EnergyCrystal, ExitGate, build_crystals
from game.entities.player import Player
from game.entities.zombie import Zombie
from game.graphics.sprites import draw_crystal, draw_exit_door, draw_survivor, draw_zombie
from game.graphics.theme import NeonButton, draw_badge, draw_panel, draw_top_chrome
from game.maze.generator import MazeData, generate_maze
from game.screens.base import BaseScreen, ScreenContext
from game.state import PathfindingMetrics


class GameplayScreen(BaseScreen):
    """Core Pac-Man-inspired survival horror maze gameplay screen."""

    MAZE_VIEW_RECT = pygame.Rect(36, 128, 1002, 692)
    SIDE_PANEL_RECT = pygame.Rect(1056, 128, 348, 692)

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
        self.banner_color: Tuple[int, int, int] = NEON_GREEN
        self.banner_timer: float = 0.0
        self.level_transition_timer: float = 0.0
        self.wall_surface: Optional[pygame.Surface] = None
        self._tile_size: int = 32
        self._maze_origin: Tuple[int, int] = (36, 128)

        # Bottom control buttons
        self.btn_pause = NeonButton(pygame.Rect(36, 836, 140, 44), "PAUSE", accent=NEON_GREEN)
        self.btn_restart = NeonButton(pygame.Rect(190, 836, 145, 44), "RESTART", accent=TOXIC_PURPLE)
        self.btn_menu = NeonButton(pygame.Rect(349, 836, 160, 44), "MAIN MENU", accent=BLOOD_RED)
        self.btn_visualize = NeonButton(pygame.Rect(523, 836, 185, 44), "VISUALIZE AI", accent=CRYSTAL_CYAN)
        self.buttons = [self.btn_pause, self.btn_restart, self.btn_menu, self.btn_visualize]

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
        self._show_banner(
            f"LEVEL {ctx.run_state.level}/{MAX_LEVELS}: COLLECT {len(self.crystals)} CRYSTALS",
            NEON_GREEN,
            duration=2.4,
        )
        self._bake_maze_surface()

    def _show_banner(self, text: str, color: Tuple[int, int, int], duration: float = 2.0) -> None:
        self.banner_text = text
        self.banner_color = color
        self.banner_timer = duration

    def _bake_maze_surface(self) -> None:
        """Pre-render static dark walls with neon green outlines for crisp 60 FPS gameplay."""
        assert self.maze is not None
        tile = min(
            (self.MAZE_VIEW_RECT.width - 24) // self.maze.cols,
            (self.MAZE_VIEW_RECT.height - 24) // self.maze.rows,
        )
        self._tile_size = max(16, tile)
        grid_w = self._tile_size * self.maze.cols
        grid_h = self._tile_size * self.maze.rows
        ox = self.MAZE_VIEW_RECT.x + (self.MAZE_VIEW_RECT.width - grid_w) // 2
        oy = self.MAZE_VIEW_RECT.y + (self.MAZE_VIEW_RECT.height - grid_h) // 2
        self._maze_origin = (ox, oy)

        surf = pygame.Surface((grid_w, grid_h))
        surf.fill((9, 13, 17))

        for r in range(self.maze.rows):
            for c in range(self.maze.cols):
                x = c * self._tile_size
                y = r * self._tile_size
                cell_rect = pygame.Rect(x, y, self._tile_size, self._tile_size)

                if self.maze.grid[r][c] == TILE_WALL:
                    pygame.draw.rect(surf, (13, 19, 25), cell_rect)
                    # Draw neon green borders ONLY on edges adjacent to walkable floor
                    if r > 0 and self.maze.grid[r - 1][c] == TILE_FLOOR:
                        pygame.draw.line(surf, NEON_GREEN, (x, y), (x + self._tile_size - 1, y), 2)
                    if r + 1 < self.maze.rows and self.maze.grid[r + 1][c] == TILE_FLOOR:
                        pygame.draw.line(
                            surf,
                            NEON_GREEN,
                            (x, y + self._tile_size - 1),
                            (x + self._tile_size - 1, y + self._tile_size - 1),
                            2,
                        )
                    if c > 0 and self.maze.grid[r][c - 1] == TILE_FLOOR:
                        pygame.draw.line(surf, NEON_GREEN, (x, y), (x, y + self._tile_size - 1), 2)
                    if c + 1 < self.maze.cols and self.maze.grid[r][c + 1] == TILE_FLOOR:
                        pygame.draw.line(
                            surf,
                            NEON_GREEN,
                            (x + self._tile_size - 1, y),
                            (x + self._tile_size - 1, y + self._tile_size - 1),
                            2,
                        )
                else:
                    # Subtle corridor grid marker
                    pygame.draw.rect(surf, (15, 22, 29), cell_rect, width=1)

        self.wall_surface = surf

    def _tile_center(self, gx: float, gy: float) -> Tuple[float, float]:
        ox, oy = self._maze_origin
        return (
            ox + (gx + 0.5) * self._tile_size,
            oy + (gy + 0.5) * self._tile_size,
        )

    def _held_direction(self) -> Tuple[int, int]:
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            return (0, -1)
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            return (0, 1)
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            return (-1, 0)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            return (1, 0)
        return (0, 0)

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if self.btn_pause.is_clicked(event):
            ctx.sound.play("ui_click")
            return "PAUSE"
        if self.btn_restart.is_clicked(event):
            ctx.sound.play("ui_click")
            self.start_new_run(ctx)
            return None
        if self.btn_menu.is_clicked(event):
            ctx.sound.play("ui_click")
            return "MAIN_MENU"
        if self.btn_visualize.is_clicked(event):
            ctx.sound.play("ui_click")
            return "VISUALIZER"

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                ctx.sound.play("ui_click")
                return "PAUSE"
            if event.key == pygame.K_r:
                ctx.sound.play("ui_click")
                self.start_new_run(ctx)
                return None
            if event.key == pygame.K_v:
                ctx.sound.play("ui_click")
                return "VISUALIZER"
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
        for btn in self.buttons:
            if btn.update(mouse_pos):
                ctx.sound.play("ui_hover")

        if self.banner_timer > 0.0:
            self.banner_timer = max(0.0, self.banner_timer - dt)
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)

        if self.maze is None or self.player is None or self.exit_gate is None:
            return None

        # Handle brief level-cleared pause before entering next sector
        if self.level_transition_timer > 0.0:
            self.level_transition_timer -= dt
            if self.level_transition_timer <= 0.0:
                ctx.run_state.level += 1
                self._setup_level(ctx)
            return None

        ctx.run_state.elapsed_time_sec += dt
        ctx.run_state.level_time_sec += dt

        # 1. Update player movement
        self.player.update(dt, self.maze, self._held_direction())

        # 2. Collect crystals
        p_col, p_row = self.player.grid_pos
        remaining = 0
        for crystal in self.crystals:
            if not crystal.collected:
                if crystal.pos == (p_col, p_row):
                    crystal.collected = True
                    ctx.run_state.score += 100 * ctx.run_state.level
                    ctx.run_state.total_crystals_collected += 1
                    ctx.sound.play("crystal")
                else:
                    remaining += 1
        ctx.run_state.crystals_remaining = remaining

        # 3. Update exit gate lock state
        just_unlocked = self.exit_gate.update_lock_state(remaining, dt)
        if just_unlocked:
            ctx.sound.play("unlock")
            self._show_banner("ALL CRYSTALS COLLECTED — EXIT DOOR UNLOCKED!", NEON_GREEN, duration=2.5)

        # 4. Check exit victory / level clear
        if self.exit_gate.unlocked and self.player.grid_pos == self.exit_gate.pos:
            ctx.run_state.score += 500 * ctx.run_state.level
            ctx.run_state.zombies_evaded += len(self.zombies)
            if ctx.run_state.level < MAX_LEVELS:
                ctx.sound.play("unlock")
                self.level_transition_timer = 1.6
                self._show_banner(
                    f"SECTOR 0{ctx.run_state.level} CLEARED! ENTERING SECTOR 0{ctx.run_state.level + 1}...",
                    NEON_GREEN,
                    duration=1.6,
                )
                return None
            else:
                ctx.sound.play("victory")
                return "VICTORY"

        # 5. Update zombies (start delay + step-boundary BFS/DFS)
        for z in self.zombies:
            z.update(dt, self.maze, self.player.grid_pos)

        # Update HUD telemetry from primary pursuing zombie
        lead = self.zombies[0] if self.zombies else None
        if lead is not None:
            self.metrics.algorithm = ctx.run_state.algorithm
            self.metrics.zombie_status = lead.status
            if lead.last_result is not None:
                self.metrics.visited_nodes = lead.last_result.visited_count
                self.metrics.path_length = max(0, len(lead.last_result.path) - 1)
                self.metrics.execution_time_ms = lead.last_result.execution_time_ms
                self.metrics.frontier_preview = lead.last_result.frontier_snapshot

        # 6. Check zombie collision with survivor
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
                        f"CAUGHT BY UNDEAD! {ctx.run_state.lives} LIVES REMAINING",
                        BLOOD_RED,
                        duration=2.0,
                    )
                    break

        return None

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        surface.fill(BG_PRIMARY)
        draw_top_chrome(
            surface,
            fonts,
            f"LIVE RUN // LEVEL 0{ctx.run_state.level} OF 0{MAX_LEVELS}",
            ctx.settings.sound_enabled,
        )

        self._draw_top_hud(surface, ctx)
        self._draw_maze_area(surface, ctx)
        self._draw_side_telemetry(surface, ctx)
        self._draw_bottom_controls(surface, ctx)

    def _draw_top_hud(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        hud_rect = pygame.Rect(36, 52, SCREEN_WIDTH - 72, 66)
        draw_panel(surface, hud_rect, border_color=BORDER_DARK, bg_color=BG_SECONDARY, corner_cut=8)

        # Title
        surface.blit(fonts.h3.render("MAZE OF THE UNDEAD", True, NEON_GREEN), (56, 62))
        lvl_cfg = LEVEL_CONFIGS.get(ctx.run_state.level, LEVEL_CONFIGS[1])
        surface.blit(fonts.micro.render(lvl_cfg.name, True, MUTED_GREY), (56, 88))

        # Score
        surface.blit(fonts.micro.render("SCORE", True, MUTED_GREY), (380, 62))
        surface.blit(fonts.mono_lg.render(f"{ctx.run_state.score:06d}", True, WHITE), (380, 80))

        # Remaining Crystals
        rem = ctx.run_state.crystals_remaining
        tot = ctx.run_state.crystals_total_in_level
        c_col = NEON_GREEN if rem == 0 else CRYSTAL_CYAN
        surface.blit(fonts.micro.render("REMAINING CRYSTALS", True, MUTED_GREY), (560, 62))
        surface.blit(fonts.mono_lg.render(f"{rem:02d} / {tot:02d}", True, c_col), (560, 80))

        # Lives Remaining
        surface.blit(fonts.micro.render("LIVES REMAINING", True, MUTED_GREY), (800, 62))
        for i in range(3):
            lx = 810 + i * 28
            ly = 93
            alive = i < ctx.run_state.lives
            pygame.draw.circle(surface, BLOOD_RED if alive else (38, 46, 56), (lx, ly), 9)
            if alive:
                pygame.draw.circle(surface, WHITE, (lx - 3, ly - 3), 2)

        # Current Level & Timer
        surface.blit(fonts.micro.render("CURRENT LEVEL", True, MUTED_GREY), (990, 62))
        surface.blit(
            fonts.mono_lg.render(f"LVL {ctx.run_state.level}/{MAX_LEVELS}", True, WHITE),
            (990, 80),
        )

        surface.blit(fonts.micro.render("MISSION TIME", True, MUTED_GREY), (1200, 62))
        mins = int(ctx.run_state.elapsed_time_sec) // 60
        secs = int(ctx.run_state.elapsed_time_sec) % 60
        surface.blit(fonts.mono_lg.render(f"{mins:02d}:{secs:02d}", True, NEON_GREEN), (1200, 80))

    def _draw_maze_area(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        draw_panel(surface, self.MAZE_VIEW_RECT, border_color=BORDER_DARK, bg_color=(9, 13, 17), corner_cut=10)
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
        surface.blit(self.wall_surface, (ox, oy))

        # Optional zombie pathfinding overlay
        if ctx.settings.show_zombie_paths:
            path_col = NEON_GREEN if ctx.run_state.algorithm == ALGO_BFS else TOXIC_PURPLE
            for idx, z in enumerate(self.zombies):
                if z.last_result and idx == 0:
                    # Faint visited cells for primary hunter
                    overlay = pygame.Surface((self._tile_size - 4, self._tile_size - 4), pygame.SRCALPHA)
                    overlay.fill((*path_col, 24))
                    for vc, vr in z.last_result.visited_order:
                        surface.blit(
                            overlay,
                            (ox + vc * self._tile_size + 2, oy + vr * self._tile_size + 2),
                        )
                rem_path = z.remaining_path
                if len(rem_path) >= 2:
                    pts = [
                        (
                            ox + (c + 0.5) * self._tile_size,
                            oy + (r + 0.5) * self._tile_size,
                        )
                        for c, r in rem_path
                    ]
                    pygame.draw.lines(surface, path_col, False, pts, 2)

        # Exit Door
        if self.exit_gate is not None:
            ec, er = self.exit_gate.pos
            exit_rect = pygame.Rect(
                ox + ec * self._tile_size,
                oy + er * self._tile_size,
                self._tile_size,
                self._tile_size,
            )
            draw_exit_door(surface, exit_rect, self.exit_gate.unlocked, self.anim_time)

        # Energy Crystals
        for c in self.crystals:
            if not c.collected:
                cx = ox + (c.pos[0] + 0.5) * self._tile_size
                cy = oy + (c.pos[1] + 0.5) * self._tile_size
                draw_crystal(surface, cx, cy, self._tile_size, self.anim_time, c.phase)

        # Survivor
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

        # Zombies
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

        # Banner overlay inside maze top
        if self.banner_timer > 0.0 and self.banner_text:
            fonts = ctx.fonts
            txt = fonts.mono_bold.render(self.banner_text, True, self.banner_color)
            b_rect = pygame.Rect(0, 0, txt.get_width() + 40, 38)
            b_rect.centerx = self.MAZE_VIEW_RECT.centerx
            b_rect.top = self.MAZE_VIEW_RECT.top + 14
            pygame.draw.rect(surface, (10, 14, 18), b_rect, border_radius=4)
            pygame.draw.rect(surface, self.banner_color, b_rect, width=1, border_radius=4)
            surface.blit(txt, txt.get_rect(center=b_rect.center))

    def _draw_side_telemetry(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        panel = self.SIDE_PANEL_RECT
        algo = ctx.run_state.algorithm
        algo_col = NEON_GREEN if algo == ALGO_BFS else TOXIC_PURPLE

        draw_panel(surface, panel, border_color=BORDER_DARK, bg_color=BG_SECONDARY, corner_cut=10)
        x = panel.x + 22
        y = panel.y + 20

        surface.blit(fonts.h3.render("PURSUIT ENGINE", True, WHITE), (x, y))
        draw_badge(
            surface,
            (x, y + 32),
            f"{algo} // {'SHORTEST PATH' if algo == ALGO_BFS else 'DEEP BRANCH'}",
            fonts.micro,
            algo_col,
        )

        # Core academic telemetry rows
        y_stat = y + 84
        stats = [
            ("SELECTED ALGORITHM", algo, algo_col),
            ("VISITED NODES", f"{self.metrics.visited_nodes:03d}", WHITE),
            ("PATH LENGTH", f"{self.metrics.path_length:02d} TILES", algo_col),
            ("EXECUTION TIME", f"{self.metrics.execution_time_ms:.3f} ms", WHITE),
            ("ZOMBIE STATUS", self.metrics.zombie_status, BLOOD_RED if "HUNT" in self.metrics.zombie_status or "STALK" in self.metrics.zombie_status else EXIT_LOCKED),
        ]
        for label, val, col in stats:
            box = pygame.Rect(x, y_stat, panel.width - 44, 52)
            pygame.draw.rect(surface, BG_PANEL, box, border_radius=4)
            pygame.draw.rect(surface, BORDER_DARK, box, width=1, border_radius=4)
            surface.blit(fonts.micro.render(label, True, MUTED_GREY), (box.x + 12, box.y + 8))
            surface.blit(fonts.mono_bold.render(val, True, col), (box.x + 12, box.y + 26))
            y_stat += 60

        # Frontier Queue/Stack Snapshot
        y_front = y_stat + 6
        front_lbl = "FRONTIER QUEUE (FIFO)" if algo == ALGO_BFS else "ACTIVE STACK (LIFO)"
        surface.blit(fonts.micro.render(front_lbl, True, MUTED_GREY), (x, y_front))
        y_front += 20
        frontier_coords = self.metrics.frontier_preview[:4]
        if frontier_coords:
            for idx, (fc, fr) in enumerate(frontier_coords):
                pill = pygame.Rect(x + idx * 74, y_front, 68, 28)
                pygame.draw.rect(surface, (16, 24, 30), pill, border_radius=4)
                pygame.draw.rect(surface, algo_col, pill, width=1, border_radius=4)
                pt = fonts.micro.render(f"({fc},{fr})", True, WHITE)
                surface.blit(pt, pt.get_rect(center=pill.center))
        else:
            surface.blit(fonts.small.render("Queue / stack settled", True, MUTED_GREY), (x, y_front + 4))

        # Active Zombies Roster
        y_z = y_front + 44
        surface.blit(fonts.micro.render(f"ACTIVE THREATS ({len(self.zombies)})", True, MUTED_GREY), (x, y_z))
        y_z += 20
        for z in self.zombies:
            z_col = BLOOD_RED if z.delay_timer <= 0 else EXIT_LOCKED
            txt = f"Z{z.zombie_id + 1} @ {z.grid_pos} · {z.status}"
            surface.blit(fonts.small.render(txt, True, z_col), (x, y_z))
            y_z += 22

        # Next Objective Footer Box
        obj_box = pygame.Rect(x, panel.bottom - 88, panel.width - 44, 68)
        unlocked = self.exit_gate.unlocked if self.exit_gate else False
        obj_col = NEON_GREEN if unlocked else CRYSTAL_CYAN
        pygame.draw.rect(surface, (14, 24, 22) if unlocked else (14, 20, 28), obj_box, border_radius=4)
        pygame.draw.rect(surface, obj_col, obj_box, width=1, border_radius=4)
        surface.blit(fonts.micro.render("CURRENT OBJECTIVE", True, MUTED_GREY), (obj_box.x + 12, obj_box.y + 10))
        obj_text = (
            "REACH UNLOCKED EXIT DOOR!"
            if unlocked
            else f"COLLECT {ctx.run_state.crystals_remaining} MORE CRYSTALS"
        )
        surface.blit(fonts.mono_bold.render(obj_text, True, obj_col), (obj_box.x + 12, obj_box.y + 34))

    def _draw_bottom_controls(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        for btn in self.buttons:
            btn.draw(surface, fonts)
        hint = fonts.micro.render(
            "CONTROLS: [WASD / ARROWS] MOVE   [P / ESC] PAUSE   [R] RESTART   [V] VISUALIZE BFS vs DFS",
            True,
            MUTED_GREY,
        )
        surface.blit(hint, (740, 851))
