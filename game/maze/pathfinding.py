"""Breadth-First Search (BFS) and Depth-First Search (DFS) pathfinding engines.

Includes both:
1. Fast single-shot solvers (`run_bfs`, `run_dfs`, `find_path`) for real-time zombie AI.
2. Step-by-step generators (`iter_bfs_steps`, `iter_dfs_steps`) for Screen 4's
   side-by-side Algorithm Visualization Mode and Screen 2's live preview.
"""

from collections import deque
from dataclasses import dataclass, field
import time
from typing import Dict, Generator, List, Optional, Set, Tuple

from game.config import ALGO_BFS, ALGO_DFS, TILE_FLOOR

Coord = Tuple[int, int]  # (col, row)

# Clockwise cardinal directions: Up, Right, Down, Left
CARDINAL_DIRS: Tuple[Coord, ...] = ((0, -1), (1, 0), (0, 1), (-1, 0))


@dataclass
class PathResult:
    """Output of a complete BFS or DFS pathfinding query."""

    algorithm: str
    path: List[Coord]              # Includes start and goal if found; empty if unreachable
    visited_order: List[Coord]     # Order in which nodes were expanded
    visited_count: int
    frontier_snapshot: List[Coord] # Remaining frontier at termination
    execution_time_ms: float
    found: bool


@dataclass
class SearchStep:
    """Snapshot of a single step during animated BFS/DFS visualization."""

    algorithm: str
    step_index: int
    current: Optional[Coord]
    visited: Set[Coord] = field(default_factory=set)
    exploring: Set[Coord] = field(default_factory=set)
    frontier: List[Coord] = field(default_factory=list)
    path: List[Coord] = field(default_factory=list)
    found: bool = False
    done: bool = False


def _get_neighbors(
    grid: List[List[int]],
    node: Coord,
    dirs: Tuple[Coord, ...] = CARDINAL_DIRS,
    blocked: Optional[Set[Coord]] = None,
    goal: Optional[Coord] = None,
) -> List[Coord]:
    """Return walkable 4-connected neighbors for `node` respecting `dirs` and `blocked`."""
    rows = len(grid)
    cols = len(grid[0])
    c, r = node
    neighbors: List[Coord] = []
    for dc, dr in dirs:
        nc, nr = c + dc, r + dr
        if 0 <= nc < cols and 0 <= nr < rows and grid[nr][nc] == TILE_FLOOR:
            nxt = (nc, nr)
            if blocked and nxt in blocked and nxt != goal:
                continue
            neighbors.append(nxt)
    return neighbors


def _reconstruct_path(parent: Dict[Coord, Optional[Coord]], goal: Coord) -> List[Coord]:
    """Reconstruct path from start to goal using parent pointers."""
    path: List[Coord] = []
    cur: Optional[Coord] = goal
    while cur is not None:
        path.append(cur)
        cur = parent.get(cur)
    path.reverse()
    return path


def run_bfs(
    grid: List[List[int]],
    start: Coord,
    goal: Coord,
    dirs: Tuple[Coord, ...] = CARDINAL_DIRS,
    blocked: Optional[Set[Coord]] = None,
) -> PathResult:
    """Run Breadth-First Search (FIFO queue) to find the guaranteed shortest path."""
    t0 = time.perf_counter()
    if start == goal:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return PathResult(
            algorithm=ALGO_BFS,
            path=[start],
            visited_order=[start],
            visited_count=1,
            frontier_snapshot=[],
            execution_time_ms=elapsed,
            found=True,
        )

    queue: deque[Coord] = deque([start])
    parent: Dict[Coord, Optional[Coord]] = {start: None}
    visited_order: List[Coord] = []

    while queue:
        current = queue.popleft()
        visited_order.append(current)

        if current == goal:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return PathResult(
                algorithm=ALGO_BFS,
                path=_reconstruct_path(parent, goal),
                visited_order=visited_order,
                visited_count=len(visited_order),
                frontier_snapshot=list(queue)[:6],
                execution_time_ms=elapsed,
                found=True,
            )

        for nxt in _get_neighbors(grid, current, dirs=dirs, blocked=blocked, goal=goal):
            if nxt not in parent:
                parent[nxt] = current
                queue.append(nxt)

    elapsed = (time.perf_counter() - t0) * 1000.0
    return PathResult(
        algorithm=ALGO_BFS,
        path=[],
        visited_order=visited_order,
        visited_count=len(visited_order),
        frontier_snapshot=[],
        execution_time_ms=elapsed,
        found=False,
    )


def run_dfs(
    grid: List[List[int]],
    start: Coord,
    goal: Coord,
    dirs: Tuple[Coord, ...] = CARDINAL_DIRS,
    blocked: Optional[Set[Coord]] = None,
) -> PathResult:
    """Run iterative Depth-First Search (LIFO stack) from `start` to `goal`."""
    t0 = time.perf_counter()
    if start == goal:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return PathResult(
            algorithm=ALGO_DFS,
            path=[start],
            visited_order=[start],
            visited_count=1,
            frontier_snapshot=[],
            execution_time_ms=elapsed,
            found=True,
        )

    stack: List[Coord] = [start]
    parent: Dict[Coord, Optional[Coord]] = {start: None}
    explored: Set[Coord] = set()
    visited_order: List[Coord] = []

    while stack:
        current = stack.pop()
        if current in explored:
            continue
        explored.add(current)
        visited_order.append(current)

        if current == goal:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return PathResult(
                algorithm=ALGO_DFS,
                path=_reconstruct_path(parent, goal),
                visited_order=visited_order,
                visited_count=len(visited_order),
                frontier_snapshot=stack[-6:],
                execution_time_ms=elapsed,
                found=True,
            )

        # Reverse neighbor push so `dirs` priority is preserved when popping from stack
        for nxt in reversed(_get_neighbors(grid, current, dirs=dirs, blocked=blocked, goal=goal)):
            if nxt not in explored:
                if nxt not in parent:
                    parent[nxt] = current
                else:
                    # Update parent when discovered deeper on an active branch
                    parent[nxt] = current
                stack.append(nxt)

    elapsed = (time.perf_counter() - t0) * 1000.0
    return PathResult(
        algorithm=ALGO_DFS,
        path=[],
        visited_order=visited_order,
        visited_count=len(visited_order),
        frontier_snapshot=[],
        execution_time_ms=elapsed,
        found=False,
    )


def find_path(
    algorithm: str,
    grid: List[List[int]],
    start: Coord,
    goal: Coord,
    dirs: Tuple[Coord, ...] = CARDINAL_DIRS,
    blocked: Optional[Set[Coord]] = None,
) -> PathResult:
    """Dispatch pathfinding request to BFS or DFS."""
    if algorithm == ALGO_DFS:
        return run_dfs(grid, start, goal, dirs=dirs, blocked=blocked)
    return run_bfs(grid, start, goal, dirs=dirs, blocked=blocked)


def iter_bfs_steps(
    grid: List[List[int]], start: Coord, goal: Coord
) -> Generator[SearchStep, None, None]:
    """Yield one `SearchStep` per BFS node expansion for interactive visualization."""
    queue: deque[Coord] = deque([start])
    parent: Dict[Coord, Optional[Coord]] = {start: None}
    visited: Set[Coord] = set()
    step = 0

    yield SearchStep(
        algorithm=ALGO_BFS,
        step_index=step,
        current=start,
        visited=set(),
        exploring={start},
        frontier=list(queue),
    )

    while queue:
        current = queue.popleft()
        visited.add(current)
        step += 1

        if current == goal:
            path = _reconstruct_path(parent, goal)
            yield SearchStep(
                algorithm=ALGO_BFS,
                step_index=step,
                current=current,
                visited=set(visited),
                exploring=set(),
                frontier=list(queue),
                path=path,
                found=True,
                done=True,
            )
            return

        for nxt in _get_neighbors(grid, current):
            if nxt not in parent:
                parent[nxt] = current
                queue.append(nxt)

        yield SearchStep(
            algorithm=ALGO_BFS,
            step_index=step,
            current=current,
            visited=set(visited),
            exploring=set(queue),
            frontier=list(queue),
        )

    yield SearchStep(
        algorithm=ALGO_BFS,
        step_index=step + 1,
        current=None,
        visited=set(visited),
        exploring=set(),
        frontier=[],
        path=[],
        found=False,
        done=True,
    )


def iter_dfs_steps(
    grid: List[List[int]], start: Coord, goal: Coord
) -> Generator[SearchStep, None, None]:
    """Yield one `SearchStep` per DFS node expansion for interactive visualization."""
    stack: List[Coord] = [start]
    parent: Dict[Coord, Optional[Coord]] = {start: None}
    visited: Set[Coord] = set()
    step = 0

    yield SearchStep(
        algorithm=ALGO_DFS,
        step_index=step,
        current=start,
        visited=set(),
        exploring={start},
        frontier=list(stack),
    )

    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        step += 1

        if current == goal:
            path = _reconstruct_path(parent, goal)
            yield SearchStep(
                algorithm=ALGO_DFS,
                step_index=step,
                current=current,
                visited=set(visited),
                exploring=set(),
                frontier=list(stack),
                path=path,
                found=True,
                done=True,
            )
            return

        for nxt in reversed(_get_neighbors(grid, current)):
            if nxt not in visited:
                parent[nxt] = current
                stack.append(nxt)

        exploring_now = {stack[-1]} if stack else set()
        yield SearchStep(
            algorithm=ALGO_DFS,
            step_index=step,
            current=current,
            visited=set(visited),
            exploring=exploring_now,
            frontier=list(stack),
        )

    yield SearchStep(
        algorithm=ALGO_DFS,
        step_index=step + 1,
        current=None,
        visited=set(visited),
        exploring=set(),
        frontier=[],
        path=[],
        found=False,
        done=True,
    )
