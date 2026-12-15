"""Screen 2: Interactive Algorithm Selection & Difficulty Screen (Algorithm Lab)."""

from typing import Optional
import pygame

from game.config import (
    ALGO_BFS,
    ALGO_DFS,
    BG_PRIMARY,
    BG_SECONDARY,
    BORDER_DARK,
    DIFFICULTIES,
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
from game.maze.generator import generate_maze
from game.maze.pathfinding import iter_bfs_steps, iter_dfs_steps, run_bfs, run_dfs
from game.graphics.theme import NeonButton, draw_badge, draw_panel, draw_top_chrome
from game.screens.base import BaseScreen, ScreenContext


class AlgorithmLabScreen(BaseScreen):
    """Lets the player choose BFS vs DFS, Maze Difficulty, and preview search behavior."""

    def __init__(self) -> None:
        self.anim_time: float = 0.0
        self.preview_tab: str = ALGO_BFS
        self._step_timer: float = 0.0

        # Algorithm selection card buttons
        self.btn_select_bfs = NeonButton(
            pygame.Rect(92, 466, 300, 48),
            "SELECT BFS",
            accent=NEON_GREEN,
            filled=True,
        )
        self.btn_select_dfs = NeonButton(
            pygame.Rect(452, 466, 300, 48),
            "SELECT DFS",
            accent=TOXIC_PURPLE,
            filled=False,
        )

        # Difficulty buttons
        self.diff_buttons = {
            "EASY": NeonButton(pygame.Rect(92, 600, 198, 52), "EASY", accent=NEON_GREEN, subtext=DIFFICULTIES["EASY"].label),
            "MEDIUM": NeonButton(pygame.Rect(306, 600, 198, 52), "MEDIUM", accent=NEON_GREEN, subtext=DIFFICULTIES["MEDIUM"].label),
            "HARD": NeonButton(pygame.Rect(520, 600, 198, 52), "HARD", accent=BLOOD_RED_COLOR(), subtext=DIFFICULTIES["HARD"].label),
        }

        # Action buttons
        self.btn_start_mission = NeonButton(
            pygame.Rect(92, 706, 260, 56),
            "START MISSION",
            accent=NEON_GREEN,
            filled=True,
        )
        self.btn_open_visualizer = NeonButton(
            pygame.Rect(370, 706, 240, 56),
            "OPEN VISUALIZER",
            accent=TOXIC_PURPLE,
        )
        self.btn_back = NeonButton(
            pygame.Rect(628, 706, 124, 56),
            "BACK",
            accent=MUTED_GREY,
        )

        # Live preview tabs
        self.btn_tab_bfs = NeonButton(pygame.Rect(838, 604, 240, 40), "BFS WAVEFRONT", accent=NEON_GREEN, font=None)
        self.btn_tab_dfs = NeonButton(pygame.Rect(1092, 604, 240, 40), "DFS BRANCH", accent=TOXIC_PURPLE, font=None)

        # Sample braided mini-maze for live Algorithm Lab preview
        self._sample_maze = generate_maze(13, 11, crystal_count=6, zombie_count=1, braid_factor=0.45, seed=108)
        self._start = self._sample_maze.zombie_spawns[0]
        self._goal = self._sample_maze.player_spawn
        self._bfs_steps = list(iter_bfs_steps(self._sample_maze.grid, self._start, self._goal))
        self._dfs_steps = list(iter_dfs_steps(self._sample_maze.grid, self._start, self._goal))
        self._bfs_res = run_bfs(self._sample_maze.grid, self._start, self._goal)
        self._dfs_res = run_dfs(self._sample_maze.grid, self._start, self._goal)
        self._preview_idx: int = 0

    def on_enter(self, ctx: ScreenContext) -> None:
        self.preview_tab = ctx.run_state.algorithm
        self._preview_idx = 0
        self._sync_selection_states(ctx)

    def _sync_selection_states(self, ctx: ScreenContext) -> None:
        is_bfs = ctx.run_state.algorithm == ALGO_BFS
        self.btn_select_bfs.filled = is_bfs
        self.btn_select_bfs.selected = is_bfs
        self.btn_select_dfs.filled = not is_bfs
        self.btn_select_dfs.selected = not is_bfs

        for name, btn in self.diff_buttons.items():
            btn.selected = ctx.run_state.difficulty == name

        self.btn_tab_bfs.selected = self.preview_tab == ALGO_BFS
        self.btn_tab_dfs.selected = self.preview_tab == ALGO_DFS

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        if self.btn_select_bfs.is_clicked(event):
            ctx.sound.play("ui_click")
            ctx.run_state.algorithm = ALGO_BFS
            self.preview_tab = ALGO_BFS
            self._preview_idx = 0
            self._sync_selection_states(ctx)
            return None
        if self.btn_select_dfs.is_clicked(event):
            ctx.sound.play("ui_click")
            ctx.run_state.algorithm = ALGO_DFS
            self.preview_tab = ALGO_DFS
            self._preview_idx = 0
            self._sync_selection_states(ctx)
            return None

        for diff_name, btn in self.diff_buttons.items():
            if btn.is_clicked(event):
                ctx.sound.play("ui_click")
                ctx.run_state.difficulty = diff_name
                self._sync_selection_states(ctx)
                return None

        if self.btn_tab_bfs.is_clicked(event):
            ctx.sound.play("ui_click")
            self.preview_tab = ALGO_BFS
            self._preview_idx = 0
            self._sync_selection_states(ctx)
            return None
        if self.btn_tab_dfs.is_clicked(event):
            ctx.sound.play("ui_click")
            self.preview_tab = ALGO_DFS
            self._preview_idx = 0
            self._sync_selection_states(ctx)
            return None

        if self.btn_start_mission.is_clicked(event):
            ctx.sound.play("ui_click")
            return "START_NEW_RUN"
        if self.btn_open_visualizer.is_clicked(event):
            ctx.sound.play("ui_click")
            return "VISUALIZER"
        if self.btn_back.is_clicked(event):
            ctx.sound.play("ui_click")
            return "MAIN_MENU"

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "MAIN_MENU"
            if event.key == pygame.K_LEFT:
                ctx.run_state.algorithm = ALGO_BFS
                self.preview_tab = ALGO_BFS
                self._preview_idx = 0
                self._sync_selection_states(ctx)
            elif event.key == pygame.K_RIGHT:
                ctx.run_state.algorithm = ALGO_DFS
                self.preview_tab = ALGO_DFS
                self._preview_idx = 0
                self._sync_selection_states(ctx)
            elif event.key == pygame.K_RETURN:
                return "START_NEW_RUN"
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        self.anim_time += dt
        self._step_timer += dt
        if self._step_timer >= 0.08:
            self._step_timer = 0.0
            steps = self._bfs_steps if self.preview_tab == ALGO_BFS else self._dfs_steps
            if self._preview_idx < len(steps) - 1:
                self._preview_idx += 1
            else:
                # Hold briefly at end then loop preview
                if int(self.anim_time * 2) % 6 == 0:
                    self._preview_idx = 0

        all_btns = [
            self.btn_select_bfs,
            self.btn_select_dfs,
            self.btn_start_mission,
            self.btn_open_visualizer,
            self.btn_back,
            self.btn_tab_bfs,
            self.btn_tab_dfs,
            *self.diff_buttons.values(),
        ]
        for btn in all_btns:
            if btn.update(mouse_pos):
                ctx.sound.play("ui_hover")
        return None

    def _draw_network_icon(self, surface: pygame.Surface, origin: tuple[int, int]) -> None:
        ox, oy = origin
        nodes = [(ox + 20, oy + 6), (ox + 8, oy + 20), (ox + 32, oy + 20), (ox + 4, oy + 34), (ox + 20, oy + 34), (ox + 36, oy + 34)]
        edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 4), (2, 5)]
        for a, b in edges:
            pygame.draw.line(surface, NEON_GREEN, nodes[a], nodes[b], 2)
        for nx, ny in nodes:
            pygame.draw.circle(surface, BG_PRIMARY, (nx, ny), 5)
            pygame.draw.circle(surface, NEON_GREEN, (nx, ny), 5, width=2)

    def _draw_branch_icon(self, surface: pygame.Surface, origin: tuple[int, int]) -> None:
        ox, oy = origin
        pts = [(ox + 6, oy + 8), (ox + 22, oy + 8), (ox + 22, oy + 22), (ox + 36, oy + 22), (ox + 36, oy + 34)]
        pygame.draw.lines(surface, TOXIC_PURPLE, False, pts, 3)
        pygame.draw.line(surface, MUTED_GREY, (ox + 22, oy + 22), (ox + 10, oy + 34), 2)
        pygame.draw.circle(surface, TOXIC_PURPLE, pts[0], 4)
        pygame.draw.circle(surface, WHITE, pts[-1], 4)

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        fonts = ctx.fonts
        surface.fill(BG_PRIMARY)
        draw_top_chrome(surface, fonts, "ALGORITHM LAB", ctx.settings.sound_enabled)

        # Header
        title = fonts.h1.render("CHOOSE YOUR HUNTING METHOD", True, WHITE)
        sub = fonts.body.render(
            "Configure zombie AI pathfinding strategy and sector difficulty before entering the maze.",
            True,
            MUTED_GREY,
        )
        surface.blit(title, (92, 74))
        surface.blit(sub, (92, 126))

        # Card 1: BFS
        bfs_selected = ctx.run_state.algorithm == ALGO_BFS
        bfs_card = pygame.Rect(72, 178, 340, 354)
        draw_panel(
            surface,
            bfs_card,
            border_color=NEON_GREEN if bfs_selected else BORDER_DARK,
            bg_color=BG_SECONDARY,
            glow=bfs_selected,
            border_width=2 if bfs_selected else 1,
        )
        draw_badge(surface, (92, 198), "01 // FIFO QUEUE", fonts.micro, NEON_GREEN)
        self._draw_network_icon(surface, (345, 196))
        surface.blit(fonts.h2.render("BREADTH-FIRST", True, WHITE), (92, 248))
        surface.blit(fonts.h2.render("SEARCH (BFS)", True, NEON_GREEN), (92, 278))
        surface.blit(fonts.body.render("Explores level by level and", True, WHITE), (92, 328))
        surface.blit(fonts.body.render("finds the shortest path.", True, WHITE), (92, 352))
        surface.blit(fonts.small.render("· Wavefront expansion across grid", True, MUTED_GREY), (92, 392))
        surface.blit(fonts.small.render("· Guaranteed optimal chase route", True, NEON_GREEN), (92, 416))
        self.btn_select_bfs.draw(surface, fonts)

        # Card 2: DFS
        dfs_selected = ctx.run_state.algorithm == ALGO_DFS
        dfs_card = pygame.Rect(432, 178, 340, 354)
        draw_panel(
            surface,
            dfs_card,
            border_color=TOXIC_PURPLE if dfs_selected else BORDER_DARK,
            bg_color=BG_SECONDARY,
            glow=dfs_selected,
            border_width=2 if dfs_selected else 1,
        )
        draw_badge(surface, (452, 198), "02 // LIFO STACK", fonts.micro, TOXIC_PURPLE)
        self._draw_branch_icon(surface, (705, 196))
        surface.blit(fonts.h2.render("DEPTH-FIRST", True, WHITE), (452, 248))
        surface.blit(fonts.h2.render("SEARCH (DFS)", True, TOXIC_PURPLE), (452, 278))
        surface.blit(fonts.body.render("Explores deeply before", True, WHITE), (452, 328))
        surface.blit(fonts.body.render("backtracking.", True, WHITE), (452, 352))
        surface.blit(fonts.small.render("· Commits down one branch first", True, MUTED_GREY), (452, 392))
        surface.blit(fonts.small.render("· Unpredictable & non-shortest path", True, TOXIC_PURPLE), (452, 416))
        self.btn_select_dfs.draw(surface, fonts)

        # Difficulty Selector
        surface.blit(fonts.micro.render("MAZE DIFFICULTY", True, MUTED_GREY), (92, 574))
        for btn in self.diff_buttons.values():
            btn.draw(surface, fonts)

        # Primary CTA Buttons
        self.btn_start_mission.draw(surface, fonts)
        self.btn_open_visualizer.draw(surface, fonts)
        self.btn_back.draw(surface, fonts)

        # Right-hand Live Search Preview Panel
        preview_panel = pygame.Rect(810, 178, 558, 584)
        accent = NEON_GREEN if self.preview_tab == ALGO_BFS else TOXIC_PURPLE
        draw_panel(surface, preview_panel, border_color=BORDER_DARK, bg_color=BG_SECONDARY)

        surface.blit(
            fonts.micro.render("LIVE SEARCH PREVIEW // BRAIDED 13x11 GRID", True, accent),
            (838, 198),
        )
        steps = self._bfs_steps if self.preview_tab == ALGO_BFS else self._dfs_steps
        cur_step = steps[min(self._preview_idx, len(steps) - 1)]

        grid_area = pygame.Rect(838, 228, 494, 356)
        tile = min(grid_area.width // self._sample_maze.cols, grid_area.height // self._sample_maze.rows)
        ox = grid_area.x + (grid_area.width - tile * self._sample_maze.cols) // 2
        oy = grid_area.y + (grid_area.height - tile * self._sample_maze.rows) // 2

        path_set = set(cur_step.path)
        for r in range(self._sample_maze.rows):
            for c in range(self._sample_maze.cols):
                cell = (c, r)
                rect = pygame.Rect(ox + c * tile + 1, oy + r * tile + 1, tile - 2, tile - 2)
                if self._sample_maze.grid[r][c] == TILE_WALL:
                    col = VIS_WALL_BLACK
                elif cell == self._start:
                    col = VIS_START_BLUE
                elif cell == self._goal:
                    col = VIS_TARGET_YELLOW
                elif cell in path_set:
                    col = VIS_PATH_GREEN
                elif cell in cur_step.exploring:
                    col = VIS_EXPLORING_ORANGE
                elif cell in cur_step.visited:
                    col = VIS_VISITED_RED
                else:
                    col = VIS_FLOOR_DARK
                pygame.draw.rect(surface, col, rect, border_radius=3)

        self.btn_tab_bfs.draw(surface, fonts)
        self.btn_tab_dfs.draw(surface, fonts)

        # Side-by-side comparison stats inside preview card
        stats_line = (
            f"BFS: {self._bfs_res.visited_count} visited, len {len(self._bfs_res.path)}   |   "
            f"DFS: {self._dfs_res.visited_count} visited, len {len(self._dfs_res.path)}"
        )
        surface.blit(fonts.mono_bold.render(stats_line, True, WHITE), (838, 666))
        note = (
            "Notice how looped corridors cause BFS & DFS to take different routes!"
            if len(self._bfs_res.path) != len(self._dfs_res.path) or self._bfs_res.path != self._dfs_res.path
            else "BFS explores uniformly by distance; DFS dives deeply down a corridor."
        )
        surface.blit(fonts.small.render(note, True, MUTED_GREY), (838, 702))

        # Bottom hint bar
        pygame.draw.line(surface, (24, 34, 44), (0, SCREEN_HEIGHT - 44), (SCREEN_WIDTH, SCREEN_HEIGHT - 44), 1)
        surface.blit(
            fonts.micro.render("[ LEFT / RIGHT ] SWITCH ALGORITHM   [ ENTER ] START MISSION   [ ESC ] BACK", True, MUTED_GREY),
            (92, SCREEN_HEIGHT - 28),
        )


def BLOOD_RED_COLOR() -> tuple[int, int, int]:
    return (255, 49, 49)
