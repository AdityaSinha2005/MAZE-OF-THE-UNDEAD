"""Stage 1 tests: braided maze generation, loops, connectivity, and far spawns."""

import unittest

from game.maze.generator import compute_distance_map, count_cycles_estimate, generate_maze


class TestMazeGenerator(unittest.TestCase):
    def test_maze_has_loops_and_full_connectivity(self) -> None:
        maze = generate_maze(cols=23, rows=17, crystal_count=14, zombie_count=3, seed=42)
        dist = compute_distance_map(maze.grid, maze.player_spawn)

        # Exit and all crystals/zombies must be reachable from player spawn
        self.assertIn(maze.exit_pos, dist)
        for c in maze.crystal_spawns:
            self.assertIn(c, dist)
        for z in maze.zombie_spawns:
            self.assertIn(z, dist)

        # Maze must contain loops (cycles > 0) so BFS & DFS can diverge
        cycles = count_cycles_estimate(maze.grid)
        self.assertGreaterEqual(cycles, 6)

    def test_zombies_spawn_far_from_player(self) -> None:
        maze = generate_maze(cols=23, rows=17, crystal_count=14, zombie_count=3, seed=99)
        dist = compute_distance_map(maze.grid, maze.player_spawn)
        for z in maze.zombie_spawns:
            self.assertGreaterEqual(dist[z], 10)
        self.assertEqual(len(maze.crystal_spawns), 14)
        self.assertEqual(len(maze.zombie_spawns), 3)


if __name__ == "__main__":
    unittest.main()
