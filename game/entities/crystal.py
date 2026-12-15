"""Energy crystals (sole collectible) and locked/unlocked exit gate logic."""

from dataclasses import dataclass
from typing import List, Tuple

Coord = Tuple[int, int]


@dataclass
class EnergyCrystal:
    """Glowing energy crystal collectible."""

    pos: Coord
    collected: bool = False
    phase: float = 0.0


@dataclass
class ExitGate:
    """Exit door that stays locked until all energy crystals are collected."""

    pos: Coord
    unlocked: bool = False
    pulse_timer: float = 0.0

    def update_lock_state(self, crystals_remaining: int, dt: float = 0.0) -> bool:
        """Unlock gate when 0 crystals remain. Returns True on the frame it unlocks."""
        self.pulse_timer += dt
        was_unlocked = self.unlocked
        self.unlocked = crystals_remaining <= 0
        return (not was_unlocked) and self.unlocked


def build_crystals(positions: List[Coord]) -> List[EnergyCrystal]:
    """Create EnergyCrystal objects with staggered glow animation phases."""
    return [
        EnergyCrystal(pos=pos, collected=False, phase=idx * 0.45)
        for idx, pos in enumerate(positions)
    ]
