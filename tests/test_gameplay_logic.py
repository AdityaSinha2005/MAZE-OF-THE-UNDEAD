"""Stage 3 tests: crystal lock/unlock exit, zombie start delay, step recalc, and DFS anti-jitter."""

import unittest

from game.config import ALGO_BFS, ALGO_DFS, DFS_COMMIT_STEPS, LEVEL_CONFIGS
from game.entities.crystal import ExitGate, build_crystals
from game.entities.player import Player
from game.entities.zombie import Zombie
from game.maze.generator import generate_maze


class TestGameplayLogic(unittest.TestCase):
    def test_exit_stays_locked_until_all_crystals_collected(self) -> None:
        crystals = build_crystals([(1, 2), (2, 2)])
        gate = ExitGate(pos=(5, 5))

        gate.update_lock_state(crystals_remaining=2, dt=0.016)
        self.assertFalse(gate.unlocked)

        crystals[0].collected = True
        gate.update_lock_state(crystals_remaining=1, dt=0.016)
        self.assertFalse(gate.unlocked)

        crystals[1].collected = True
        just_unlocked = gate.update_lock_state(crystals_remaining=0, dt=0.016)
        self.assertTrue(just_unlocked)
        self.assertTrue(gate.unlocked)

    def test_three_levels_scale_zombies_and_speed(self) -> None:
        self.assertEqual(LEVEL_CONFIGS[1].zombie_count, 1)
        self.assertEqual(LEVEL_CONFIGS[2].zombie_count, 2)
        self.assertEqual(LEVEL_CONFIGS[3].zombie_count, 3)
        self.assertLess(LEVEL_CONFIGS[1].speed_multiplier, LEVEL_CONFIGS[2].speed_multiplier)
        self.assertLess(LEVEL_CONFIGS[2].speed_multiplier, LEVEL_CONFIGS[3].speed_multiplier)

    def test_zombie_waits_during_start_delay_and_recalcs_after_step(self) -> None:
        maze = generate_maze(cols=21, rows=15, crystal_count=10, zombie_count=1, seed=12)
        z = Zombie(
            zombie_id=0,
            spawn=maze.zombie_spawns[0],
            speed_tiles_per_sec=2.0,
            start_delay_sec=1.0,
            algorithm=ALGO_BFS,
        )

        # During start delay, zombie must not move or recalculate
        z.update(0.5, maze, maze.player_spawn)
        self.assertEqual(z.grid_pos, maze.zombie_spawns[0])
        self.assertEqual(z.recalc_count, 0)

        # Expire delay and advance halfway through one tile (speed 2.0 * 0.2s = 0.4 progress)
        z.update(0.6, maze, maze.player_spawn)
        z.update(0.2, maze, maze.player_spawn)
        self.assertTrue(z.moving)
        self.assertEqual(z.recalc_count, 1)

        # Mid-tile update must NOT recalculate
        z.update(0.1, maze, maze.player_spawn)
        self.assertEqual(z.recalc_count, 1)

        # Finish step -> now next update can recalculate
        z.update(0.25, maze, maze.player_spawn)
        self.assertFalse(z.moving)
        z.update(0.01, maze, maze.player_spawn)
        self.assertEqual(z.recalc_count, 2)

    def test_dfs_zombie_commits_for_multiple_steps_to_prevent_jitter(self) -> None:
        maze = generate_maze(cols=23, rows=17, crystal_count=10, zombie_count=1, seed=21)
        z = Zombie(
            zombie_id=0,
            spawn=maze.zombie_spawns[0],
            speed_tiles_per_sec=4.0,
            start_delay_sec=0.0,
            algorithm=ALGO_DFS,
        )
        # First step triggers 1 calculation and sets DFS_COMMIT_STEPS
        z.update(0.01, maze, maze.player_spawn)
        self.assertEqual(z.recalc_count, 1)

        # Move through 3 full tiles (each takes 0.25s at 4.0 tiles/sec) while player shifts
        player = Player(maze.player_spawn, 5.0)
        for step in range(min(3, DFS_COMMIT_STEPS - 1)):
            z.update(0.26, maze, (player.grid_pos[0] + (step % 2), player.grid_pos[1]))
            z.update(0.01, maze, (player.grid_pos[0] + (step % 2), player.grid_pos[1]))

        # DFS zombie should still be following its committed path without recalculating every step
        self.assertEqual(z.recalc_count, 1)

    def test_zombies_split_across_loops_with_avoidance_and_fallback_on_bottleneck(self) -> None:
        from game.maze.generator import MazeData

        # Simple 7x5 maze with two symmetric loops between start (5, 2) and goal (1, 2)
        grid = [
            [1, 1, 1, 1, 1, 1, 1],
            [1, 0, 0, 0, 0, 0, 1],
            [1, 0, 1, 1, 1, 0, 1],
            [1, 0, 0, 0, 0, 0, 1],
            [1, 1, 1, 1, 1, 1, 1],
        ]
        maze = MazeData(
            cols=7,
            rows=5,
            grid=grid,
            player_spawn=(1, 2),
            exit_pos=(5, 2),
            crystal_spawns=[],
            zombie_spawns=[(5, 2)],
        )
        z0 = Zombie(0, (5, 2), 3.0, 0.0, algorithm=ALGO_BFS)
        z1 = Zombie(1, (5, 2), 3.0, 0.0, algorithm=ALGO_BFS)

        z0.update(0.01, maze, (1, 2))
        avoid = set(z0.remaining_path[1:3])
        z1.update(0.01, maze, (1, 2), blocked_cells=avoid)

        # z0 takes top route (y=1) and z1 splits around bottom route (y=3)
        self.assertEqual(z0.current_path[1], (5, 1))
        self.assertEqual(z1.current_path[1], (5, 3))

        # Bottleneck fallback: if all exits from start are blocked, zombie still finds a valid path
        z1.moving = False
        z1._recalculate_path(maze, (1, 2), blocked_cells={(5, 1), (5, 3)})
        self.assertTrue(z1.last_result is not None and z1.last_result.found)


if __name__ == "__main__":
    unittest.main()
