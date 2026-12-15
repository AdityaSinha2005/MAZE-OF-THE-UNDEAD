"""Stage 2 tests: BFS optimality, DFS path validity, divergence in looped mazes, and step iterators."""

import unittest

from game.maze.generator import generate_maze
from game.maze.pathfinding import iter_bfs_steps, iter_dfs_steps, run_bfs, run_dfs


class TestPathfinding(unittest.TestCase):
    def test_bfs_finds_shortest_path_and_dfs_finds_valid_path(self) -> None:
        maze = generate_maze(cols=23, rows=17, crystal_count=12, zombie_count=2, seed=7)
        start = maze.zombie_spawns[0]
        goal = maze.player_spawn

        bfs_res = run_bfs(maze.grid, start, goal)
        dfs_res = run_dfs(maze.grid, start, goal)

        self.assertTrue(bfs_res.found)
        self.assertTrue(dfs_res.found)
        self.assertEqual(bfs_res.path[0], start)
        self.assertEqual(bfs_res.path[-1], goal)
        self.assertEqual(dfs_res.path[0], start)
        self.assertEqual(dfs_res.path[-1], goal)

        # BFS path must never be longer than DFS path
        self.assertLessEqual(len(bfs_res.path), len(dfs_res.path))

        # Verify step adjacency for both paths
        for res in (bfs_res, dfs_res):
            for a, b in zip(res.path, res.path[1:]):
                manhattan = abs(a[0] - b[0]) + abs(a[1] - b[1])
                self.assertEqual(manhattan, 1)
                self.assertTrue(maze.is_walkable(b[0], b[1]))

    def test_bfs_and_dfs_diverge_across_seeds(self) -> None:
        diverged = False
        for seed in range(1, 15):
            maze = generate_maze(cols=21, rows=15, crystal_count=10, zombie_count=1, seed=seed)
            bfs_res = run_bfs(maze.grid, maze.zombie_spawns[0], maze.player_spawn)
            dfs_res = run_dfs(maze.grid, maze.zombie_spawns[0], maze.player_spawn)
            if len(dfs_res.path) > len(bfs_res.path) or dfs_res.path != bfs_res.path:
                diverged = True
                break
        self.assertTrue(diverged, "Expected braided mazes to produce differing BFS and DFS paths")

    def test_step_iterators_match_final_path(self) -> None:
        maze = generate_maze(cols=19, rows=15, crystal_count=8, zombie_count=1, seed=11)
        start = maze.zombie_spawns[0]
        goal = maze.player_spawn

        bfs_steps = list(iter_bfs_steps(maze.grid, start, goal))
        dfs_steps = list(iter_dfs_steps(maze.grid, start, goal))

        self.assertTrue(bfs_steps[-1].done)
        self.assertTrue(bfs_steps[-1].found)
        self.assertTrue(dfs_steps[-1].done)
        self.assertTrue(dfs_steps[-1].found)
        self.assertEqual(bfs_steps[-1].path, run_bfs(maze.grid, start, goal).path)
        self.assertEqual(dfs_steps[-1].path, run_dfs(maze.grid, start, goal).path)


if __name__ == "__main__":
    unittest.main()
