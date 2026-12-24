"""Stage 4 headless integration tests: render, transitions, live AI toggle & visualizer clicks."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.config import ALGO_BFS, ALGO_DFS, SCREEN_HEIGHT, SCREEN_WIDTH
from main import GameApp


class TestScreensHeadless(unittest.TestCase):
    def test_all_screens_render_and_transition_cleanly(self) -> None:
        app = GameApp()
        try:
            self.assertEqual(app.screen.get_size(), (SCREEN_WIDTH, SCREEN_HEIGHT))

            screen_sequence = [
                ("MAIN_MENU", None),
                ("ALGORITHM_LAB", "ALGORITHM_LAB"),
                ("VISUALIZER", "VISUALIZER"),
                ("HOW_TO_PLAY", "HOW_TO_PLAY"),
                ("SETTINGS", "SETTINGS_FROM_MENU"),
                ("GAMEPLAY", "START_NEW_RUN"),
                ("PAUSE", "PAUSE"),
                ("SETTINGS", "SETTINGS_FROM_PAUSE"),
                ("GAME_OVER", "GAME_OVER"),
                ("VICTORY", "VICTORY"),
            ]

            for expected_key, action in screen_sequence:
                if action is not None:
                    app.transition(action)
                self.assertEqual(app.current_key, expected_key)
                if expected_key == "MAIN_MENU":
                    for _ in range(15):
                        app.step_frame(0.1)
                else:
                    app.step_frame(0.016)
                    app.step_frame(0.05)

            # Visualizer step forward, reset & click-to-move target
            app.transition("VISUALIZER")
            vis = app.visualizer_screen
            vis.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT), app.ctx)
            self.assertEqual(vis.step_idx, 1)
            vis.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r), app.ctx)
            self.assertEqual(vis.step_idx, 0)
            self.assertIsNotNone(vis._cell_at_pos((220, 380), allow_wall=True))

            # Gameplay live Tab AI toggle & F Torchlight toggle
            app.transition("START_NEW_RUN")
            gp = app.gameplay_screen
            self.assertEqual(app.ctx.run_state.algorithm, ALGO_BFS)
            gp.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB), app.ctx)
            self.assertEqual(app.ctx.run_state.algorithm, ALGO_DFS)
            self.assertEqual(gp.zombies[0].algorithm, ALGO_DFS)

            self.assertFalse(app.ctx.settings.torchlight_mode)
            gp.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f), app.ctx)
            self.assertTrue(app.ctx.settings.torchlight_mode)
            gp.update(0.05, (200, 200), app.ctx)
            gp.draw(app.screen, app.ctx)

            # Responsive resize & mouse coordinate mapping check
            app.step_frame(0.016)
            pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, w=1920, h=1200))
            app.step_frame(0.016)
            self.assertEqual(app.screen.get_size(), (1920, 1200))
            self.assertEqual(app.to_virtual_pos((960, 600)), (720, 450))
        finally:
            pygame.quit()

    def test_mobile_portrait_mode_renders_and_handles_touch_dpad(self) -> None:
        app = GameApp()
        try:
            pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, w=420, h=840))
            app.step_frame(0.016)
            self.assertEqual(app.screen.get_size(), (420, 840))
            self.assertTrue(app.ctx.is_mobile)
            self.assertEqual(app.ctx.canvas_size, (540, 960))
            self.assertEqual(app.canvas.get_size(), (540, 960))

            for expected_key, action in (
                ("MAIN_MENU", "MAIN_MENU"),
                ("ALGORITHM_LAB", "ALGORITHM_LAB"),
                ("VISUALIZER", "VISUALIZER"),
                ("HOW_TO_PLAY", "HOW_TO_PLAY"),
                ("SETTINGS", "SETTINGS_FROM_MENU"),
                ("GAMEPLAY", "START_NEW_RUN"),
                ("PAUSE", "PAUSE"),
                ("GAME_OVER", "GAME_OVER"),
                ("VICTORY", "VICTORY"),
            ):
                app.transition(action)
                self.assertEqual(app.current_key, expected_key)
                app.step_frame(0.05)

            # Touch D-Pad interaction inside mobile GameplayScreen
            app.transition("START_NEW_RUN")
            app.step_frame(0.05)
            gp = app.gameplay_screen
            up_center = gp._touch_dpad.rects["UP"].center
            gp.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=up_center), app.ctx)
            self.assertEqual(gp._touch_dpad.active_key, "UP")
            self.assertEqual(gp.player.queued_dir, (0, -1))

            # Switch back to desktop landscape
            pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, w=1440, h=900))
            app.step_frame(0.016)
            self.assertFalse(app.ctx.is_mobile)
            self.assertEqual(app.ctx.canvas_size, (SCREEN_WIDTH, SCREEN_HEIGHT))
        finally:
            pygame.quit()

    def test_responsive_breakpoints_settings_scanlines_and_state_preservation(self) -> None:
        app = GameApp()
        try:
            # 1. Verify mobile, tablet portrait/landscape, laptop, desktop & large monitor breakpoints
            matrix = [
                (390, 844, True, (540, 960)),
                (768, 1024, True, (540, 960)),
                (1024, 768, False, (1440, 900)),
                (1366, 768, False, (1440, 900)),
                (1440, 900, False, (1440, 900)),
                (2560, 1440, False, (1440, 900)),
            ]
            for w, h, expected_mobile, expected_canvas in matrix:
                pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, w=w, h=h))
                app.step_frame(0.016)
                self.assertEqual(app.ctx.is_mobile, expected_mobile, f"Failed for {w}x{h}")
                self.assertEqual(app.ctx.canvas_size, expected_canvas, f"Canvas mismatch for {w}x{h}")

            # 2. Settings keyboard navigation & Retro Scanlines toggle actually renders
            app.transition("SETTINGS_FROM_MENU")
            settings = app.settings_screen
            self.assertFalse(app.ctx.settings.scanlines_enabled)
            for _ in range(4):
                settings.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN), app.ctx)
            self.assertEqual(settings.selected_row, 4)
            settings.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE), app.ctx)
            self.assertTrue(app.ctx.settings.scanlines_enabled)
            app.step_frame(0.05)

            # 3. Gameplay -> Visualizer -> Back preserves mid-run score & progress
            app.transition("START_NEW_RUN")
            app.ctx.run_state.score = 250
            saved_crystals = app.ctx.run_state.crystals_remaining
            app.transition("VISUALIZER")
            self.assertEqual(app.visualizer_screen.return_screen, "GAMEPLAY")
            back = app.visualizer_screen.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE), app.ctx)
            self.assertEqual(back, "GAMEPLAY")
            app.transition("GAMEPLAY")
            self.assertEqual(app.ctx.run_state.score, 250)
            self.assertEqual(app.ctx.run_state.crystals_remaining, saved_crystals)

            # 4. Visualizer handles unreachable target ("No Path") gracefully
            vis = app.visualizer_screen
            sx, sy = vis.start
            for dc, dr in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                nc, nr = sx + dc, sy + dr
                if 0 <= nc < vis.maze.cols and 0 <= nr < vis.maze.rows:
                    vis.maze.grid[nr][nc] = 1
            vis._recompute_paths()
            vis.step_idx = vis._max_steps()
            vis.draw(app.canvas, app.ctx)
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
