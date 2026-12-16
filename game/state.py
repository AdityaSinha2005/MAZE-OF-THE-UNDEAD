"""Shared runtime game state, player settings, and run telemetry."""

from dataclasses import dataclass, field
from typing import List, Tuple
from game.config import ALGO_BFS, STARTING_LIVES


@dataclass
class GameSettings:
    """User-configurable runtime preferences."""

    sound_enabled: bool = True
    sound_volume: float = 0.7
    show_zombie_paths: bool = True
    torchlight_mode: bool = False
    scanlines_enabled: bool = False
    screen_shake: bool = True


@dataclass
class PathfindingMetrics:
    """Live telemetry reported by the active pathfinding engine for the HUD."""

    algorithm: str = ALGO_BFS
    visited_nodes: int = 0
    path_length: int = 0
    execution_time_ms: float = 0.0
    zombie_status: str = "STANDBY"
    frontier_preview: List[Tuple[int, int]] = field(default_factory=list)


@dataclass
class RunState:
    """Persistent state across a 3-level arcade run."""

    algorithm: str = ALGO_BFS
    difficulty: str = "MEDIUM"
    level: int = 1
    score: int = 0
    lives: int = STARTING_LIVES
    total_crystals_collected: int = 0
    crystals_remaining: int = 0
    crystals_total_in_level: int = 0
    elapsed_time_sec: float = 0.0
    level_time_sec: float = 0.0
    zombies_evaded: int = 0

    def reset_for_new_run(self) -> None:
        """Reset run counters when starting a fresh mission from Level 1."""
        self.level = 1
        self.score = 0
        self.lives = STARTING_LIVES
        self.total_crystals_collected = 0
        self.crystals_remaining = 0
        self.crystals_total_in_level = 0
        self.elapsed_time_sec = 0.0
        self.level_time_sec = 0.0
        self.zombies_evaded = 0
