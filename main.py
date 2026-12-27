"""MAZE OF THE UNDEAD - Main Application Entry Point and Responsive Screen Router."""

import asyncio
import ctypes
import os
import sys
from typing import Dict, Tuple
import pygame

from game.audio.synth import SoundEngine
from game.config import FPS, GAME_TITLE, SCREEN_HEIGHT, SCREEN_WIDTH
from game.graphics.theme import FontBook, ScanlineOverlay
from game.screens.algorithm_lab import AlgorithmLabScreen
from game.screens.base import BaseScreen, ScreenContext
from game.screens.game_over import GameOverScreen
from game.screens.gameplay import GameplayScreen
from game.screens.how_to_play import HowToPlayScreen
from game.screens.menu_scene import MENU_BG_BASE, MainMenuScreen
from game.screens.pause_overlay import PauseOverlayScreen
from game.screens.settings import SettingsScreen
from game.screens.victory import VictoryScreen
from game.screens.visualizer import AlgorithmVisualizerScreen
from game.state import GameSettings, RunState

MOBILE_WIDTH: int = 540
MOBILE_HEIGHT: int = 960


class GameApp:
    """Top-level 60 FPS Pygame loop, desktop+mobile responsive scaler, and screen router."""

    def __init__(self) -> None:
        # Request Per-Monitor v2 DPI awareness on Windows so text & pixels never DWM-blur
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
        pygame.init()

        init_w, init_h = self._compute_initial_window_size()
        self.fullscreen: bool = False
        self._windowed_size: Tuple[int, int] = (init_w, init_h)
        self.screen = pygame.display.set_mode((init_w, init_h), pygame.RESIZABLE)
        pygame.display.set_caption(GAME_TITLE)
        self.clock = pygame.time.Clock()

        # Dual virtual canvases: 1440x900 desktop & 540x960 mobile portrait
        self.desktop_canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.mobile_canvas = pygame.Surface((MOBILE_WIDTH, MOBILE_HEIGHT))
        self.canvas = self.desktop_canvas

        self.settings = GameSettings()
        self.run_state = RunState()
        self.ctx = ScreenContext(
            fonts=FontBook(),
            sound=SoundEngine(enabled=self.settings.sound_enabled, volume=self.settings.sound_volume),
            settings=self.settings,
            run_state=self.run_state,
        )
        self._sync_layout_mode()
        self.scanlines = ScanlineOverlay(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.mobile_scanlines = ScanlineOverlay(MOBILE_WIDTH, MOBILE_HEIGHT)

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

    @staticmethod
    def _compute_initial_window_size() -> Tuple[int, int]:
        """Use crisp 1:1 1440x900 when it fits desktop; shrink proportionally on smaller screens."""
        if os.environ.get("SDL_VIDEODRIVER") == "dummy":
            return (SCREEN_WIDTH, SCREEN_HEIGHT)
        try:
            sizes = pygame.display.get_desktop_sizes()
            if sizes:
                dw, dh = sizes[0]
                if dw >= SCREEN_WIDTH + 40 and dh >= SCREEN_HEIGHT + 80:
                    return (SCREEN_WIDTH, SCREEN_HEIGHT)
                scale = min((dw - 40) / SCREEN_WIDTH, (dh - 90) / SCREEN_HEIGHT)
                w = max(360, int(SCREEN_WIDTH * scale))
                h = max(600, int(SCREEN_HEIGHT * scale))
                return (w, h)
        except Exception:
            pass
        return (SCREEN_WIDTH, SCREEN_HEIGHT)

    def _sync_layout_mode(self) -> None:
        """Select desktop (1440x900) vs mobile portrait (540x960) based on window aspect."""
        win_w, win_h = self.screen.get_size()
        is_mobile = (win_h > win_w) or (win_w < 700)
        self.ctx.is_mobile = is_mobile
        if is_mobile:
            self.ctx.canvas_size = (MOBILE_WIDTH, MOBILE_HEIGHT)
            self.canvas = self.mobile_canvas
        else:
            self.ctx.canvas_size = (SCREEN_WIDTH, SCREEN_HEIGHT)
            self.canvas = self.desktop_canvas

    def _viewport_rect(self) -> pygame.Rect:
        """Compute aspect-preserving destination rectangle inside current window."""
        win_w, win_h = self.screen.get_size()
        cw, ch = self.ctx.canvas_size
        if (win_w, win_h) == (cw, ch):
            return pygame.Rect(0, 0, cw, ch)
        scale = min(win_w / cw, win_h / ch)
        dest_w = max(1, int(round(cw * scale)))
        dest_h = max(1, int(round(ch * scale)))
        off_x = (win_w - dest_w) // 2
        off_y = (win_h - dest_h) // 2
        return pygame.Rect(off_x, off_y, dest_w, dest_h)

    def to_virtual_pos(self, pos: Tuple[int, int]) -> Tuple[int, int]:
        """Map physical window mouse/touch coordinates into active virtual canvas coordinates."""
        cw, ch = self.ctx.canvas_size
        vp = self._viewport_rect()
        vx = int((pos[0] - vp.x) * cw / max(1, vp.width))
        vy = int((pos[1] - vp.y) * ch / max(1, vp.height))
        return (
            max(0, min(cw - 1, vx)),
            max(0, min(ch - 1, vy)),
        )

    def _remap_mouse_event(self, event: pygame.event.Event) -> pygame.event.Event:
        """Return an event with mouse `pos` translated into active virtual space."""
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            data = dict(event.dict)
            if "pos" in data:
                data["pos"] = self.to_virtual_pos(data["pos"])
            return pygame.event.Event(event.type, data)
        return event

    def toggle_fullscreen(self) -> None:
        """Switch cleanly between windowed resizable mode and desktop fullscreen."""
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self._windowed_size = self.screen.get_size()
            sizes = pygame.display.get_desktop_sizes()
            target = sizes[0] if sizes else (SCREEN_WIDTH, SCREEN_HEIGHT)
            self.screen = pygame.display.set_mode(target, pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(self._windowed_size, pygame.RESIZABLE)
        self._sync_layout_mode()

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
            if self.current_key in ("MAIN_MENU", "ALGORITHM_LAB", "GAMEPLAY", "HOW_TO_PLAY"):
                self.visualizer_screen.return_screen = self.current_key
            self.current_key = "VISUALIZER"
            self.screens[self.current_key].on_enter(self.ctx)
            return

        if action in self.screens:
            self.current_key = action
            self.screens[self.current_key].on_enter(self.ctx)

    def step_frame(self, dt: float) -> None:
        """Process events, update current screen, draw onto virtual canvas & present."""
        self._sync_layout_mode()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.VIDEORESIZE and not self.fullscreen:
                new_w = max(360, event.w)
                new_h = max(540, event.h)
                self._windowed_size = (new_w, new_h)
                self.screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)
                self._sync_layout_mode()
                continue
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self.toggle_fullscreen()
                continue
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.current_key == "MAIN_MENU" and sys.platform != "emscripten":
                self.running = False
                return

            mapped_event = self._remap_mouse_event(event)
            nav = self.screens[self.current_key].handle_event(mapped_event, self.ctx)
            if nav:
                self.transition(nav)

        mouse_pos = self.to_virtual_pos(pygame.mouse.get_pos())
        nav_u = self.screens[self.current_key].update(dt, mouse_pos, self.ctx)
        if nav_u:
            self.transition(nav_u)

        self.screens[self.current_key].draw(self.canvas, self.ctx)
        if self.settings.scanlines_enabled:
            overlay = self.mobile_scanlines if self.ctx.is_mobile else self.scanlines
            overlay.draw(self.canvas)

        vp = self._viewport_rect()
        cw, ch = self.ctx.canvas_size
        if vp.size == (cw, ch) and vp.topleft == (0, 0):
            self.screen.blit(self.canvas, (0, 0))
        else:
            self.screen.fill(MENU_BG_BASE)
            scaled = pygame.transform.smoothscale(self.canvas, vp.size)
            self.screen.blit(scaled, vp.topleft)
        pygame.display.flip()

    async def run(self) -> None:
        """Run the main 60 FPS game loop."""
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.step_frame(dt)
            await asyncio.sleep(0)
        pygame.quit()


async def main() -> None:
    app = GameApp()
    await app.run()


if __name__ == "__main__":
    asyncio.run(main())
