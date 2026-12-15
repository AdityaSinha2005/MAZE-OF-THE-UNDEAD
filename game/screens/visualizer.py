"""Screen 4: Side-by-Side BFS & DFS Algorithm Visualization Mode."""

import time
from typing import List, Optional, Tuple
import pygame

from game.config import (
    BG_PANEL,
    BG_PRIMARY,
    BG_SECONDARY,
    BORDER_DARK,
    MUTED_GREY,
    NEON_GREEN,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TILE_WALL,
    TOXIC_PURPLE,
    VIS_EXPLORING_ORANGE,
    VIS_FLOOR_DARK,
    VIS_PATH_GREEN,
    VIS_START_BLUE,
    VIS_TARGET_YELLOW,
    VIS_VISITED_RED,
    VIS_WALL_BLACK,
    WHITE,
)
from game.graphics.theme import NeonButton, draw_badge, draw_panel, draw_top_chrome
from game.maze.generator import MazeData, generate_maze
from game.maze.pathfinding import (
    SearchStep,
    iter_bfs_steps,
    iter_dfs_steps,
    run_bfs,
    run_dfs,
)
from game.screens.base import BaseScreen, ScreenContext


class AlgorithmVisualizerScreen(BaseScreen):
    """Dedicated CS algorithm demonstration comparing BFS and DFS side by side."""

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
        self.step_interval: float = 0.06
        self.return_screen: str = "ALGORITHM_LAB"

        # Bottom interactive controls
        self.btn_start = NeonButton(
            pygame.Rect(42, 828, 240, 48),
            "START VISUALIZATION",
            accent=NEON_GREEN,
            filled=True,
        )
        self.btn_step = NeonButton(
            pygame.Rect(298, 828, 195, 48),
            "STEP FORWARD",
            accent=VIS_EXPLORING_ORANGE,
        )
        self.btn_reset = NeonButton(
            pygame.Rect(509, 828, 145, 48),
            "RESET",
            accent=TOXIC_PURPLE,
        )
        self.btn_new_maze = NeonButton(
            pygame.Rect(670, 828, 175, 48),
            "NEW MAZE",
            accent=VIS_START_BLUE,
        )
        self.btn_back = NeonButton(
            pygame.Rect(1254, 828, 144, 48),
            "BACK",
            accent=MUTED_GREY,
        )
        self.buttons = [self.btn_start, self.btn_step, self.btn_reset, self.btn_new_maze, self.btn_back]

        self._generate_new_case()

    def on_enter(self, ctx: ScreenContext) -> None:
        self.playing = False
        self.step_idx = 0
        self.btn_start.text = "START VISUALIZATION"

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

        t0 = time.perf_counter()
        self.bfs_steps = list(iter_bfs_steps(best_maze.grid, self.start, self.goal))
        self.bfs_time_ms = run_bfs(best_maze.grid, self.start, self.goal).execution_time_ms
        self.dfs_steps = list(iter_dfs_steps(best_maze.grid, self.start, self.goal))
        self.dfs_time_ms = run_dfs(best_maze.grid, self.start, self.goal).execution_time_ms
        _ = t0

        self.step_idx = 0
        self.playing = False
        self.btn_start.text = "START VISUALIZATION"

    def _max_steps(self) -> int:
        return max(len(self.bfs_steps), len(self.dfs_steps)) - 1

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if self.btn_start.is_clicked(event):
            ctx.sound.play("ui_click")
            if self.step_idx >= self._max_steps():
                self.step_idx = 0
            self.playing = not self.playing
            self.btn_start.text = "PAUSE VISUALIZATION" if self.playing else "START VISUALIZATION"
            return None

        if self.btn_step.is_clicked(event):
            ctx.sound.play("step")
            self.playing = False
            self.btn_start.text = "START VISUALIZATION"
            if self.step_idx < self._max_steps():
                self.step_idx += 1
            return None

        if self.btn_reset.is_clicked(event):
            ctx.sound.play("ui_click")
            self.playing = False
            self.step_idx = 0
            self.btn_start.text = "START VISUALIZATION"
            return None

        if self.btn_new_maze.is_clicked(event):
            ctx.sound.play("ui_click")
            self._generate_new_case()
            return None

        if self.btn_back.is_clicked(event):
            ctx.sound.play("ui_click")
            return self.return_screen

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return self.return_screen
            if event.key == pygame.K_SPACE:
                self.playing = not self.playing
                self.btn_start.text = "PAUSE VISUALIZATION" if self.playing else "START VISUALIZATION"
            elif event.key == pygame.K_RIGHT:
                self.playing = False
                self.btn_start.text = "START VISUALIZATION"
                if self.step_idx < self._max_steps():
                    self.step_idx += 1
                    ctx.sound.play("step")
            elif event.key == pygame.K_r:
                self.playing = False
                self.step_idx = 0
                self.btn_start.text = "START VISUALIZATION"
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        for btn in self.buttons:
            if btn.update(mouse_pos):
                ctx.sound.play("ui_hover")

        if self.playing:
            self.step_timer += dt
            if self.step_timer >= self.step_interval:
                self.step_timer = 0.0
                if self.step_idx < self._max_steps():
                    self.step_idx += 1
                else:
                    self.playing = False
                    self.btn_start.text = "RESTART VISUALIZATION"
        return None

    def _draw_algo_pane(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        title: str,
        badge_text: str,
        accent: Tuple[int, int, int],
        steps: List[SearchStep],
        exec_ms: float,
        ctx: ScreenContext,
    ) -> None:
        fonts = ctx.fonts
        assert self.maze is not None
        draw_panel(surface, rect, border_color=accent, bg_color=BG_SECONDARY, corner_cut=10)

        step = steps[min(self.step_idx, len(steps) - 1)]
        draw_badge(surface, (rect.x + 20, rect.y + 16), badge_text, fonts.micro, accent)
        surface.blit(fonts.h2.render(title, True, WHITE), (rect.x + 20, rect.y + 52))

        # Telemetry metrics row inside each pane
        path_len = max(0, len(step.path) - 1) if step.path else 0
        metrics_rect = pygame.Rect(rect.x + 20, rect.y + 92, rect.width - 40, 56)
        pygame.draw.rect(surface, BG_PANEL, metrics_rect, border_radius=4)
        pygame.draw.rect(surface, BORDER_DARK, metrics_rect, width=1, border_radius=4)

        cols_info = [
            ("NODES EXPLORED", f"{len(step.visited):03d}", WHITE),
            ("PATH LENGTH", f"{path_len:02d} TILES" if step.done else "...", accent),
            ("EXECUTION TIME", f"{exec_ms:.3f} ms", WHITE),
            ("STATUS", "PATH FOUND" if step.found else "EXPLORING", NEON_GREEN if step.found else VIS_EXPLORING_ORANGE),
        ]
        col_w = metrics_rect.width // 4
        for idx, (lbl, val, col) in enumerate(cols_info):
            cx = metrics_rect.x + idx * col_w + 14
            surface.blit(fonts.micro.render(lbl, True, MUTED_GREY), (cx, metrics_rect.y + 8))
            surface.blit(fonts.mono_bold.render(val, True, col), (cx, metrics_rect.y + 28))

        # Grid maze rendering
        grid_box = pygame.Rect(rect.x + 20, rect.y + 162, rect.width - 40, rect.height - 182)
        tile = min(grid_box.width // self.maze.cols, grid_box.height // self.maze.rows)
        ox = grid_box.x + (grid_box.width - tile * self.maze.cols) // 2
        oy = grid_box.y + (grid_box.height - tile * self.maze.rows) // 2

        path_set = set(step.path)
        for r in range(self.maze.rows):
            for c in range(self.maze.cols):
                cell = (c, r)
                cr = pygame.Rect(ox + c * tile + 1, oy + r * tile + 1, tile - 2, tile - 2)
                if self.maze.grid[r][c] == TILE_WALL:
                    col = VIS_WALL_BLACK
                elif cell == self.start:
                    col = VIS_START_BLUE
                elif cell == self.goal:
                    col = VIS_TARGET_YELLOW
                elif cell in path_set:
                    col = VIS_PATH_GREEN
                elif cell in step.exploring:
                    col = VIS_EXPLORING_ORANGE
                elif cell in step.visited:
                    col = VIS_VISITED_RED
                else:
                    col = VIS_FLOOR_DARK

                pygame.draw.rect(surface, col, cr, border_radius=3)

                if cell == self.start:
                    lbl = fonts.micro.render("Z", True, WHITE)
                    surface.blit(lbl, lbl.get_rect(center=cr.center))
                elif cell == self.goal:
                    lbl = fonts.micro.render("P", True, BG_PRIMARY)
                    surface.blit(lbl, lbl.get_rect(center=cr.center))

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        surface.fill(BG_PRIMARY)
        draw_top_chrome(
            surface,
            fonts,
            "ALGORITHM VISUALIZATION MODE // SIDE-BY-SIDE BFS vs DFS",
            ctx.settings.sound_enabled,
        )

        # Header + Color Legend Bar
        surface.blit(fonts.h2.render("BFS vs DFS PATHFINDING LAB", True, WHITE), (42, 56))
        surface.blit(
            fonts.small.render(
                f"Identical braided maze · Start (Zombie): {self.start} · Target (Player): {self.goal} · Step {self.step_idx}/{self._max_steps()}",
                True,
                MUTED_GREY,
            ),
            (42, 88),
        )

        # Exact 6-color legend required by Screen 4
        legend_items = [
            (VIS_START_BLUE, "START (ZOMBIE)"),
            (VIS_TARGET_YELLOW, "TARGET (PLAYER)"),
            (VIS_VISITED_RED, "VISITED NODES"),
            (VIS_EXPLORING_ORANGE, "EXPLORING"),
            (VIS_PATH_GREEN, "FINAL PATH"),
            (VIS_WALL_BLACK, "WALLS"),
        ]
        lx = 620
        for col, name in legend_items:
            swatch = pygame.Rect(lx, 68, 16, 16)
            pygame.draw.rect(surface, col, swatch, border_radius=3)
            pygame.draw.rect(surface, BORDER_DARK, swatch, width=1, border_radius=3)
            t = fonts.micro.render(name, True, WHITE)
            surface.blit(t, (lx + 22, 69))
            lx += t.get_width() + 40

        # Side-by-side BFS & DFS grids
        left_pane = pygame.Rect(42, 120, 666, 690)
        right_pane = pygame.Rect(732, 120, 666, 690)
        self._draw_algo_pane(
            surface,
            left_pane,
            "BREADTH-FIRST SEARCH (BFS)",
            "FIFO QUEUE // SHORTEST PATH",
            NEON_GREEN,
            self.bfs_steps,
            self.bfs_time_ms,
            ctx,
        )
        self._draw_algo_pane(
            surface,
            right_pane,
            "DEPTH-FIRST SEARCH (DFS)",
            "LIFO STACK // DEEP EXPLORATION",
            TOXIC_PURPLE,
            self.dfs_steps,
            self.dfs_time_ms,
            ctx,
        )

        for btn in self.buttons:
            btn.draw(surface, fonts)
