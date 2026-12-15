"""Grid-aligned Pac-Man-style survivor player with smooth corridor cornering."""

from typing import Tuple

from game.maze.generator import MazeData

Coord = Tuple[int, int]
Dir = Tuple[int, int]


class Player:
    """Yellow survivor entity controlled via WASD / Arrow keys."""

    def __init__(self, spawn: Coord, speed_tiles_per_sec: float) -> None:
        self.spawn: Coord = spawn
        self.grid_pos: Coord = spawn
        self.target_pos: Coord = spawn
        self.move_progress: float = 0.0
        self.moving: bool = False
        self.speed: float = speed_tiles_per_sec
        self.current_dir: Dir = (0, 0)
        self.queued_dir: Dir = (0, 0)
        self.facing: Dir = (1, 0)
        self.invuln_timer: float = 0.0
        self.anim_timer: float = 0.0

    def reset_to_spawn(self) -> None:
        """Return survivor to spawn point after losing a life."""
        self.grid_pos = self.spawn
        self.target_pos = self.spawn
        self.move_progress = 0.0
        self.moving = False
        self.current_dir = (0, 0)
        self.queued_dir = (0, 0)
        self.invuln_timer = 2.0

    def set_desired_direction(self, direction: Dir) -> None:
        """Buffer the player's next desired direction for responsive turning."""
        if direction != (0, 0):
            self.queued_dir = direction

    def _can_move(self, maze: MazeData, pos: Coord, direction: Dir) -> bool:
        if direction == (0, 0):
            return False
        return maze.is_walkable(pos[0] + direction[0], pos[1] + direction[1])

    def update(self, dt: float, maze: MazeData, held_dir: Dir = (0, 0)) -> None:
        """Advance survivor movement smoothly along the maze grid."""
        self.anim_timer += dt
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)

        if held_dir != (0, 0):
            self.queued_dir = held_dir

        if not self.moving:
            chosen = (0, 0)
            if self._can_move(maze, self.grid_pos, self.queued_dir):
                chosen = self.queued_dir
            elif held_dir != (0, 0) and self._can_move(maze, self.grid_pos, held_dir):
                chosen = held_dir
            elif self._can_move(maze, self.grid_pos, self.current_dir):
                chosen = self.current_dir

            if chosen != (0, 0):
                self.current_dir = chosen
                self.facing = chosen
                self.target_pos = (
                    self.grid_pos[0] + chosen[0],
                    self.grid_pos[1] + chosen[1],
                )
                self.moving = True
                self.move_progress = 0.0

        if self.moving:
            # Allow instant 180-degree reversal mid-tile for crisp arcade feel
            reverse_dir = (-self.current_dir[0], -self.current_dir[1])
            if self.queued_dir == reverse_dir and held_dir == reverse_dir:
                old_grid = self.grid_pos
                self.grid_pos = self.target_pos
                self.target_pos = old_grid
                self.move_progress = 1.0 - self.move_progress
                self.current_dir = reverse_dir
                self.facing = reverse_dir

            self.move_progress += self.speed * dt
            if self.move_progress >= 1.0:
                overflow = self.move_progress - 1.0
                self.grid_pos = self.target_pos
                self.move_progress = 0.0
                self.moving = False

                # Immediately chain into next tile if a valid direction is queued/held
                next_dir = (0, 0)
                if self._can_move(maze, self.grid_pos, self.queued_dir):
                    next_dir = self.queued_dir
                elif held_dir != (0, 0) and self._can_move(maze, self.grid_pos, held_dir):
                    next_dir = held_dir
                elif held_dir == self.current_dir and self._can_move(
                    maze, self.grid_pos, self.current_dir
                ):
                    next_dir = self.current_dir

                if next_dir != (0, 0):
                    self.current_dir = next_dir
                    self.facing = next_dir
                    self.target_pos = (
                        self.grid_pos[0] + next_dir[0],
                        self.grid_pos[1] + next_dir[1],
                    )
                    self.moving = True
                    self.move_progress = min(0.95, overflow)

    @property
    def visual_pos(self) -> Tuple[float, float]:
        """Interpolated (col, row) coordinates for smooth rendering."""
        if not self.moving:
            return (float(self.grid_pos[0]), float(self.grid_pos[1]))
        cx = self.grid_pos[0] + (self.target_pos[0] - self.grid_pos[0]) * self.move_progress
        cy = self.grid_pos[1] + (self.target_pos[1] - self.grid_pos[1]) * self.move_progress
        return (cx, cy)
