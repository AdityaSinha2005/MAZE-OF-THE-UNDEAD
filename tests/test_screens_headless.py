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


if __name__ == "__main__":
    unittest.main()
