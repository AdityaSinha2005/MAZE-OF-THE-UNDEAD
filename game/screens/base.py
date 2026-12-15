"""Base screen interface and shared navigation actions."""

from dataclasses import dataclass
from typing import Optional
import pygame

from game.audio.synth import SoundEngine
from game.graphics.theme import FontBook
from game.state import GameSettings, RunState


@dataclass
class ScreenContext:
    """Shared dependencies passed into every screen."""

    fonts: FontBook
    sound: SoundEngine
    settings: GameSettings
    run_state: RunState


class BaseScreen:
    """Abstract interface implemented by every game screen."""

    def on_enter(self, ctx: ScreenContext) -> None:
        """Called when transitioning to this screen."""

    def handle_event(self, event: pygame.event.Event, ctx: ScreenContext) -> Optional[str]:
        """Process input event; optionally return next screen key."""
        return None

    def update(self, dt: float, mouse_pos: tuple[int, int], ctx: ScreenContext) -> Optional[str]:
        """Advance animations and logic; optionally return next screen key."""
        return None

    def draw(self, surface: pygame.Surface, ctx: ScreenContext) -> None:
        """Render the screen onto the 1440x900 target surface."""
