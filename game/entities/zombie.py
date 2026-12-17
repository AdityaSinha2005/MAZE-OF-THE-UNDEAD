"""Zombie AI entity driven by BFS or DFS pathfinding.

Implements key stability guarantees:
- Initial wake-up delay before zombies begin pursuing the player.
- Path recalculation occurs ONLY after finishing a full grid step (never mid-tile).
- DFS commitment window (`DFS_COMMIT_STEPS`): a DFS zombie follows its chosen
  branch for several steps before recalculating so it never jitters back and forth.
"""

from typing import List, Optional, Set, Tuple

from game.config import ALGO_BFS, ALGO_DFS, DFS_COMMIT_STEPS
from game.maze.generator import MazeData
from game.maze.pathfinding import PathResult, find_path

Coord = Tuple[int, int]

# Distinct neighbor tie-break orders per zombie so they spread across loops
_ZOMBIE_DIR_ORDERS: Tuple[Tuple[Coord, ...], ...] = (
    ((0, -1), (1, 0), (0, 1), (-1, 0)),   # Zombie 0: Up, Right, Down, Left
    ((0, 1), (-1, 0), (0, -1), (1, 0)),   # Zombie 1: Down, Left, Up, Right
    ((-1, 0), (0, -1), (1, 0), (0, 1)),   # Zombie 2: Left, Up, Right, Down
)


class Zombie:
    """Undead chaser using BFS (shortest path) or DFS (deep branch path)."""

    def __init__(
        self,
        zombie_id: int,
        spawn: Coord,
        speed_tiles_per_sec: float,
        start_delay_sec: float,
        algorithm: str = ALGO_BFS,
    ) -> None:
        self.zombie_id: int = zombie_id
        self.dir_order: Tuple[Coord, ...] = _ZOMBIE_DIR_ORDERS[zombie_id % len(_ZOMBIE_DIR_ORDERS)]
        self.spawn: Coord = spawn
        self.grid_pos: Coord = spawn
        self.target_pos: Coord = spawn
        self.move_progress: float = 0.0
        self.moving: bool = False
        self.speed: float = speed_tiles_per_sec
        self.initial_delay: float = start_delay_sec
        self.delay_timer: float = start_delay_sec
        self.algorithm: str = algorithm

        self.current_path: List[Coord] = []
        self.path_cursor: int = 0
        self.dfs_commit_remaining: int = 0
        self.last_result: Optional[PathResult] = None
        self.recalc_count: int = 0
        self.status: str = "DORMANT"
        self.anim_timer: float = zombie_id * 0.7
        self.facing: Tuple[int, int] = (-1, 0)

    def reset_to_spawn(self, extra_delay: float = 1.2) -> None:
        """Reset zombie position and pause briefly after catching the survivor."""
        self.grid_pos = self.spawn
        self.target_pos = self.spawn
        self.move_progress = 0.0
        self.moving = False
        self.delay_timer = max(extra_delay, 0.8)
        self.current_path = []
        self.path_cursor = 0
        self.dfs_commit_remaining = 0
        self.status = "DORMANT"

    def _recalculate_path(
        self,
        maze: MazeData,
        player_pos: Coord,
        blocked_cells: Optional[Set[Coord]] = None,
    ) -> None:
        """Run BFS or DFS with per-zombie tie-break order and soft avoidance fallback."""
        result = find_path(
            self.algorithm,
            maze.grid,
            self.grid_pos,
            player_pos,
            dirs=self.dir_order,
            blocked=blocked_cells,
        )
        if not result.found and blocked_cells:
            # Bottleneck fallback: never get stuck if all alternate loops are blocked
            result = find_path(
                self.algorithm,
                maze.grid,
                self.grid_pos,
                player_pos,
                dirs=self.dir_order,
                blocked=None,
            )
        self.last_result = result
        self.recalc_count += 1
        self.current_path = result.path
        self.path_cursor = 1 if len(result.path) > 1 else 0
        if self.algorithm == ALGO_DFS:
            self.dfs_commit_remaining = DFS_COMMIT_STEPS
        else:
            self.dfs_commit_remaining = 1

    def _needs_recalculation(self, player_pos: Coord) -> bool:
        """Determine whether to compute a new path at a completed step boundary."""
        if not self.current_path or self.path_cursor >= len(self.current_path):
            return True
        if self.algorithm == ALGO_BFS:
            # BFS updates at every completed grid step to track shortest route
            return True
        # DFS commits to its chosen branch for several steps to prevent jittering
        if self.dfs_commit_remaining <= 0:
            return True
        if self.current_path[-1] == self.grid_pos and self.grid_pos != player_pos:
            return True
        return False

    def update(
        self,
        dt: float,
        maze: MazeData,
        player_pos: Coord,
        blocked_cells: Optional[Set[Coord]] = None,
    ) -> None:
        """Advance zombie wake-up timer, step interpolation, and grid-step pathfinding."""
        self.anim_timer += dt

        if self.delay_timer > 0.0:
            self.delay_timer = max(0.0, self.delay_timer - dt)
            self.status = f"AWAKENING ({self.delay_timer:.1f}s)"
            return

        if not self.moving:
            if self._needs_recalculation(player_pos):
                self._recalculate_path(maze, player_pos, blocked_cells=blocked_cells)

            if self.current_path and self.path_cursor < len(self.current_path):
                nxt = self.current_path[self.path_cursor]
                if nxt != self.grid_pos:
                    self.facing = (nxt[0] - self.grid_pos[0], nxt[1] - self.grid_pos[1])
                    self.target_pos = nxt
                    self.moving = True
                    self.move_progress = 0.0
                    self.status = "HUNTING" if self.algorithm == ALGO_BFS else "STALKING"
                else:
                    self.path_cursor += 1
            else:
                self.status = "SEARCHING"

        if self.moving:
            self.move_progress += self.speed * dt
            if self.move_progress >= 1.0:
                # Completed current step cleanly: update grid coordinates first
                self.grid_pos = self.target_pos
                self.move_progress = 0.0
                self.moving = False
                self.path_cursor += 1
                if self.dfs_commit_remaining > 0:
                    self.dfs_commit_remaining -= 1

    @property
    def visual_pos(self) -> Tuple[float, float]:
        """Interpolated (col, row) coordinates for smooth rendering."""
        if not self.moving:
            return (float(self.grid_pos[0]), float(self.grid_pos[1]))
        cx = self.grid_pos[0] + (self.target_pos[0] - self.grid_pos[0]) * self.move_progress
        cy = self.grid_pos[1] + (self.target_pos[1] - self.grid_pos[1]) * self.move_progress
        return (cx, cy)

    @property
    def remaining_path(self) -> List[Coord]:
        """Slice of current path from zombie's current position onward."""
        if not self.current_path or self.path_cursor >= len(self.current_path):
            return []
        return [self.grid_pos] + self.current_path[self.path_cursor :]
