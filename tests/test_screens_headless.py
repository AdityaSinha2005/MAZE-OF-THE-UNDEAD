"""Stage 4 headless integration tests: render and transition across all 8+1 screens."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH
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
                # Step a couple frames on each screen to exercise update + draw
                app.step_frame(0.016)
                app.step_frame(0.05)

            # Also exercise visualizer step forward & reset actions
            app.transition("VISUALIZER")
            vis = app.visualizer_screen
            vis.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT), app.ctx)
            self.assertEqual(vis.step_idx, 1)
            vis.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r), app.ctx)
            self.assertEqual(vis.step_idx, 0)
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
