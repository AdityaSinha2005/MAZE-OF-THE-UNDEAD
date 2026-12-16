"""MAZE OF THE UNDEAD - Main Application Entry Point and Screen State Machine."""

import ctypes
import sys
from typing import Dict
import pygame

from game.audio.synth import SoundEngine
from game.config import FPS, GAME_TITLE, SCREEN_HEIGHT, SCREEN_WIDTH
from game.graphics.theme import FontBook, ScanlineOverlay
from game.screens.algorithm_lab import AlgorithmLabScreen
from game.screens.base import BaseScreen, ScreenContext
from game.screens.game_over import GameOverScreen
from game.screens.gameplay import GameplayScreen
from game.screens.how_to_play import HowToPlayScreen
from game.screens.menu_scene import MainMenuScreen
from game.screens.pause_overlay import PauseOverlayScreen
from game.screens.settings import SettingsScreen
from game.screens.victory import VictoryScreen
from game.screens.visualizer import AlgorithmVisualizerScreen
from game.state import GameSettings, RunState


class GameApp:
    """Top-level Pygame loop and screen router for MAZE OF THE UNDEAD."""

    def __init__(self) -> None:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
        pygame.init()
        self.screen = pygame.display.set_mode(
            (SCREEN_WIDTH, SCREEN_HEIGHT),
            pygame.SCALED | pygame.RESIZABLE,
        )
        pygame.display.set_caption(GAME_TITLE)
        self.clock = pygame.time.Clock()

        self.settings = GameSettings()
        self.run_state = RunState()
        self.ctx = ScreenContext(
            fonts=FontBook(),
            sound=SoundEngine(enabled=self.settings.sound_enabled, volume=self.settings.sound_volume),
            settings=self.settings,
            run_state=self.run_state,
        )
        self.scanlines = ScanlineOverlay(SCREEN_WIDTH, SCREEN_HEIGHT)

        # Instantiate all screens
        self.gameplay_screen = GameplayScreen()
        self.visualizer_screen = AlgorithmVisualizerScreen()
        self.settings_screen = SettingsScreen()

        self.screens: Dict[str, BaseScreen] = {
            "MAIN_MENU": MainMenuScreen(),
            "ALGORITHM_LAB": AlgorithmLabScreen(),
            "GAMEPLAY": self.gameplay_screen,
            "VISUALIZER": self.visualizer_screen,
            "PAUSE": PauseOverlayScreen(self.gameplay_screen),
            "GAME_OVER": GameOverScreen(),
            "VICTORY": VictoryScreen(),
            "HOW_TO_PLAY": HowToPlayScreen(),
            "SETTINGS": self.settings_screen,
        }
        self.current_key: str = "MAIN_MENU"
        self.screens[self.current_key].on_enter(self.ctx)
        self.running: bool = True

    def transition(self, action: str) -> None:
        """Handle navigation tokens returned by screens."""
        if action == "QUIT":
            self.running = False
            return
        if action == "START_NEW_RUN":
            self.gameplay_screen.start_new_run(self.ctx)
            self.current_key = "GAMEPLAY"
            self.screens[self.current_key].on_enter(self.ctx)
            return
        if action == "SETTINGS_FROM_MENU":
            self.settings_screen.return_screen = "MAIN_MENU"
            self.current_key = "SETTINGS"
            self.screens[self.current_key].on_enter(self.ctx)
            return
        if action == "SETTINGS_FROM_PAUSE":
            self.settings_screen.return_screen = "PAUSE"
            self.current_key = "SETTINGS"
            self.screens[self.current_key].on_enter(self.ctx)
            return
        if action == "VISUALIZER":
            # Remember where visualizer was opened from
            if self.current_key in ("MAIN_MENU", "ALGORITHM_LAB", "GAMEPLAY", "HOW_TO_PLAY"):
                self.visualizer_screen.return_screen = self.current_key
            self.current_key = "VISUALIZER"
            self.screens[self.current_key].on_enter(self.ctx)
            return

        if action in self.screens:
            self.current_key = action
            self.screens[self.current_key].on_enter(self.ctx)

    def step_frame(self, dt: float) -> None:
        """Process events, update current screen, and draw one frame."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.current_key == "MAIN_MENU":
                self.running = False
                return
            nav = self.screens[self.current_key].handle_event(event, self.ctx)
            if nav:
                self.transition(nav)

        mouse_pos = pygame.mouse.get_pos()
        nav_u = self.screens[self.current_key].update(dt, mouse_pos, self.ctx)
        if nav_u:
            self.transition(nav_u)

        self.screens[self.current_key].draw(self.screen, self.ctx)
        if self.settings.scanlines_enabled and self.current_key not in (
            "MAIN_MENU",
            "HOW_TO_PLAY",
            "VISUALIZER",
            "ALGORITHM_LAB",
            "GAMEPLAY",
        ):
            self.scanlines.draw(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        """Run the main 60 FPS game loop."""
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.step_frame(dt)
        pygame.quit()


def main() -> None:
    app = GameApp()
    app.run()


if __name__ == "__main__":
    main()
    sys.exit(0)
