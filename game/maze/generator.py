"""Procedural braided maze generator with guaranteed loops and distant spawns.

Why braiding (loops)?
In a pure tree maze (spanning tree), there is exactly one simple path between any
two cells, meaning BFS and DFS always produce the same final route. By braiding dead
ends and opening extra corridor loops, the maze contains multiple competing routes
so BFS (shortest path) and DFS (deep-dive path) demonstrate clear behavioral differences.
"""

from collections import deque
from dataclasses import dataclass
import random
from typing import Dict, List, Optional, Set, Tuple

from game.config import TILE_FLOOR, TILE_WALL

Coord = Tuple[int, int]  # (col, row)


@dataclass
class MazeData:
    """Generated maze layout and initial entity spawn coordinates."""

    cols: int
    rows: int
    grid: List[List[int]]  # grid[row][col] -> TILE_FLOOR (0) or TILE_WALL (1)
    player_spawn: Coord
    exit_pos: Coord
    crystal_spawns: List[Coord]
    zombie_spawns: List[Coord]

    def is_walkable(self, col: int, row: int) -> bool:
        """Return True if (col, row) is inside bounds and is a floor tile."""
        if 0 <= col < self.cols and 0 <= row < self.rows:
            return self.grid[row][col] == TILE_FLOOR
        return False

    def neighbors(self, col: int, row: int) -> List[Coord]:
        """Return 4-directional walkable neighbor coordinates in deterministic order."""
        result: List[Coord] = []
        for dc, dr in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            nc, nr = col + dc, row + dr
            if self.is_walkable(nc, nr):
                result.append((nc, nr))
        return result


def compute_distance_map(grid: List[List[int]], start: Coord) -> Dict[Coord, int]:
    """Compute shortest-step BFS distances from `start` to all reachable floor cells."""
    rows = len(grid)
    cols = len(grid[0])
    dist: Dict[Coord, int] = {start: 0}
    queue: deque[Coord] = deque([start])

    while queue:
        c, r = queue.popleft()
        d = dist[(c, r)]
        for dc, dr in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            nc, nr = c + dc, r + dr
            if 0 <= nc < cols and 0 <= nr < rows and grid[nr][nc] == TILE_FLOOR:
                if (nc, nr) not in dist:
                    dist[(nc, nr)] = d + 1
                    queue.append((nc, nr))
    return dist


def count_cycles_estimate(grid: List[List[int]]) -> int:
    """Count independent cycles in the floor graph (E - V + C)."""
    rows = len(grid)
    cols = len(grid[0])
    vertices = 0
    edges = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == TILE_FLOOR:
                vertices += 1
                if c + 1 < cols and grid[r][c + 1] == TILE_FLOOR:
                    edges += 1
                if r + 1 < rows and grid[r + 1][c] == TILE_FLOOR:
                    edges += 1
    if vertices == 0:
        return 0
    # Connected single component expected, so cycles >= edges - vertices + 1
    return max(0, edges - vertices + 1)


def _carve_spanning_maze(cols: int, rows: int, rng: random.Random) -> List[List[int]]:
    """Carve a connected odd-dimension maze using iterative randomized DFS."""
    grid = [[TILE_WALL for _ in range(cols)] for _ in range(rows)]
    start = (1, 1)
    grid[start[1]][start[0]] = TILE_FLOOR
    stack: List[Coord] = [start]

    while stack:
        c, r = stack[-1]
        candidates: List[Tuple[int, int, int, int]] = []
        for dc, dr in ((0, -2), (2, 0), (0, 2), (-2, 0)):
            nc, nr = c + dc, r + dr
            if 1 <= nc < cols - 1 and 1 <= nr < rows - 1 and grid[nr][nc] == TILE_WALL:
                candidates.append((nc, nr, c + dc // 2, r + dr // 2))

        if candidates:
            nc, nr, wc, wr = rng.choice(candidates)
            grid[wr][wc] = TILE_FLOOR
            grid[nr][nc] = TILE_FLOOR
            stack.append((nc, nr))
        else:
            stack.pop()

    return grid


def _braid_maze(grid: List[List[int]], braid_factor: float, rng: random.Random) -> None:
    """Open loops by removing dead-end separator walls and adding strategic shortcuts."""
    rows = len(grid)
    cols = len(grid[0])

    def floor_degree(c: int, r: int) -> int:
        deg = 0
        for dc, dr in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            if grid[r + dr][c + dc] == TILE_FLOOR:
                deg += 1
        return deg

    # 1. Find dead ends on odd-coordinate cells and connect a fraction of them
    dead_ends: List[Coord] = []
    for r in range(1, rows - 1, 2):
        for c in range(1, cols - 1, 2):
            if grid[r][c] == TILE_FLOOR and floor_degree(c, r) == 1:
                dead_ends.append((c, r))

    rng.shuffle(dead_ends)
    for c, r in dead_ends:
        if floor_degree(c, r) != 1:
            continue
        if rng.random() > braid_factor:
            continue

        # Prefer walls that separate two floor cells without forming open 2x2 rooms
        bridge_walls: List[Coord] = []
        for dc, dr in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            wc, wr = c + dc, r + dr
            nc, nr = c + dc * 2, r + dr * 2
            if 1 <= nc < cols - 1 and 1 <= nr < rows - 1:
                if grid[wr][wc] == TILE_WALL and grid[nr][nc] == TILE_FLOOR:
                    bridge_walls.append((wc, wr))
        if bridge_walls:
            wc, wr = rng.choice(bridge_walls)
            grid[wr][wc] = TILE_FLOOR

    # 2. Guarantee at least several distinct loops even on small grids or low RNG rolls
    attempts = 0
    while count_cycles_estimate(grid) < max(6, (cols * rows) // 35) and attempts < 200:
        attempts += 1
        c = rng.randrange(1, cols - 1)
        r = rng.randrange(1, rows - 1)
        if grid[r][c] != TILE_WALL:
            continue
        # Only knock down walls that bridge horizontally OR vertically (never diagonal 2x2 blobs)
        horiz = (
            1 <= c - 1
            and c + 1 < cols - 1
            and grid[r][c - 1] == TILE_FLOOR
            and grid[r][c + 1] == TILE_FLOOR
            and grid[r - 1][c] == TILE_WALL
            and grid[r + 1][c] == TILE_WALL
        )
        vert = (
            1 <= r - 1
            and r + 1 < rows - 1
            and grid[r - 1][c] == TILE_FLOOR
            and grid[r + 1][c] == TILE_FLOOR
            and grid[r][c - 1] == TILE_WALL
            and grid[r][c + 1] == TILE_WALL
        )
        if horiz or vert:
            grid[r][c] = TILE_FLOOR


def generate_maze(
    cols: int,
    rows: int,
    crystal_count: int,
    zombie_count: int,
    braid_factor: float = 0.35,
    seed: Optional[int] = None,
) -> MazeData:
    """Generate a complete braided maze with player, exit, crystal, and far zombie spawns."""
    # Ensure odd dimensions for crisp 1-tile wall / 1-tile corridor structure
    if cols % 2 == 0:
        cols += 1
    if rows % 2 == 0:
        rows += 1

    rng = random.Random(seed)
    grid = _carve_spanning_maze(cols, rows, rng)
    _braid_maze(grid, braid_factor, rng)

    player_spawn: Coord = (1, 1)
    dist_from_player = compute_distance_map(grid, player_spawn)

    # Exit goes to the farthest floor cell in the bottom-right quadrant (or overall farthest)
    bottom_right_candidates = [
        (c, r)
        for (c, r) in dist_from_player
        if c >= cols // 2 and r >= rows // 2 and (c, r) != player_spawn
    ]
    pool = bottom_right_candidates if bottom_right_candidates else list(dist_from_player.keys())
    exit_pos = max(pool, key=lambda pos: dist_from_player[pos])

    # Zombies spawn far from the player (top distance tier, separated from each other)
    min_zombie_dist = max(8, (cols + rows) // 3)
    far_cells = [
        pos
        for pos, d in dist_from_player.items()
        if d >= min_zombie_dist and pos != player_spawn and pos != exit_pos
    ]
    if len(far_cells) < zombie_count:
        far_cells = sorted(
            [pos for pos in dist_from_player if pos != player_spawn and pos != exit_pos],
            key=lambda p: dist_from_player[p],
            reverse=True,
        )

    zombie_spawns: List[Coord] = []
    # Sort descending by distance and pick spread-out spawns
    far_cells_sorted = sorted(far_cells, key=lambda p: dist_from_player[p], reverse=True)
    # Shuffle within top slice for variety while staying far
    top_slice = far_cells_sorted[: max(zombie_count * 5, 10)]
    rng.shuffle(top_slice)

    for candidate in top_slice:
        if len(zombie_spawns) >= zombie_count:
            break
        if all(
            abs(candidate[0] - z[0]) + abs(candidate[1] - z[1]) >= 4
            for z in zombie_spawns
        ):
            zombie_spawns.append(candidate)

    # Fallback if grid is compact
    for candidate in far_cells_sorted:
        if len(zombie_spawns) >= zombie_count:
            break
        if candidate not in zombie_spawns:
            zombie_spawns.append(candidate)

    # Distribute crystals across floor tiles (avoiding player spawn & exit)
    occupied: Set[Coord] = {player_spawn, exit_pos}
    crystal_candidates = [
        pos
        for pos, d in dist_from_player.items()
        if pos not in occupied and d >= 2
    ]
    rng.shuffle(crystal_candidates)

    # Spread crystals out gently by preferring cells not immediately adjacent to chosen ones
    crystal_spawns: List[Coord] = []
    for pos in crystal_candidates:
        if len(crystal_spawns) >= crystal_count:
            break
        if all(abs(pos[0] - c[0]) + abs(pos[1] - c[1]) >= 2 for c in crystal_spawns):
            crystal_spawns.append(pos)

    for pos in crystal_candidates:
        if len(crystal_spawns) >= crystal_count:
            break
        if pos not in crystal_spawns:
            crystal_spawns.append(pos)

    return MazeData(
        cols=cols,
        rows=rows,
        grid=grid,
        player_spawn=player_spawn,
        exit_pos=exit_pos,
        crystal_spawns=crystal_spawns,
        zombie_spawns=zombie_spawns,
    )
