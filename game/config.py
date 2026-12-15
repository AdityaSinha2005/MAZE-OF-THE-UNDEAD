"""Central design tokens, resolution constants, difficulty settings, and level configs."""

from dataclasses import dataclass
from typing import Dict, Tuple

# Display & Timing
SCREEN_WIDTH: int = 1440
SCREEN_HEIGHT: int = 900
FPS: int = 60
GAME_TITLE: str = "MAZE OF THE UNDEAD"
GAME_SUBTITLE: str = "ESCAPE THE DARKNESS. SURVIVE THE MAZE."
BUILD_TAG: str = "NIGHTSHIFT GAMES // SURVIVAL PROTOCOL v1.0"

# Core Palette Tokens (from specification)
BG_PRIMARY: Tuple[int, int, int] = (8, 11, 13)        # #080B0D Almost black
BG_SECONDARY: Tuple[int, int, int] = (17, 24, 32)     # #111820 Dark charcoal
BG_PANEL: Tuple[int, int, int] = (12, 17, 23)         # Slightly darker panel surface
BG_CARD_HOVER: Tuple[int, int, int] = (23, 33, 44)    # Hover surface
NEON_GREEN: Tuple[int, int, int] = (57, 255, 20)      # #39FF14
NEON_GREEN_DIM: Tuple[int, int, int] = (24, 98, 14)
TOXIC_PURPLE: Tuple[int, int, int] = (155, 93, 229)   # #9B5DE5
TOXIC_PURPLE_DIM: Tuple[int, int, int] = (68, 38, 108)
BLOOD_RED: Tuple[int, int, int] = (255, 49, 49)       # #FF3131
BLOOD_RED_DIM: Tuple[int, int, int] = (108, 22, 26)
MUTED_GREY: Tuple[int, int, int] = (100, 116, 139)    # #64748B
BORDER_DARK: Tuple[int, int, int] = (34, 48, 63)
WHITE: Tuple[int, int, int] = (245, 245, 245)         # #F5F5F5

# Gameplay & Visualization Semantic Colors
SURVIVOR_YELLOW: Tuple[int, int, int] = (250, 204, 21)
SURVIVOR_GLOW: Tuple[int, int, int] = (254, 240, 138)
CRYSTAL_CYAN: Tuple[int, int, int] = (45, 255, 196)
EXIT_LOCKED: Tuple[int, int, int] = (255, 140, 40)
EXIT_UNLOCKED: Tuple[int, int, int] = (57, 255, 20)

# Algorithm Visualization Colors (exact Screen 4 spec)
VIS_START_BLUE: Tuple[int, int, int] = (56, 139, 253)     # Blue: Starting position (Zombie)
VIS_TARGET_YELLOW: Tuple[int, int, int] = (250, 204, 21)  # Yellow: Target position (Player)
VIS_VISITED_RED: Tuple[int, int, int] = (220, 53, 69)     # Red: Visited nodes
VIS_EXPLORING_ORANGE: Tuple[int, int, int] = (255, 145, 0) # Orange: Currently exploring
VIS_PATH_GREEN: Tuple[int, int, int] = (57, 255, 20)      # Green: Final calculated path
VIS_WALL_BLACK: Tuple[int, int, int] = (5, 7, 9)         # Black: Walls
VIS_FLOOR_DARK: Tuple[int, int, int] = (26, 36, 48)

# Algorithms
ALGO_BFS: str = "BFS"
ALGO_DFS: str = "DFS"

# Maze Tile Codes
TILE_FLOOR: int = 0
TILE_WALL: int = 1


@dataclass(frozen=True)
class DifficultyConfig:
    """Parameters controlling maze dimensions, crystal count, and base speeds."""

    name: str
    cols: int
    rows: int
    crystal_count: int
    braid_factor: float
    player_speed: float      # tiles per second
    zombie_base_speed: float # tiles per second
    label: str


DIFFICULTIES: Dict[str, DifficultyConfig] = {
    "EASY": DifficultyConfig(
        name="EASY",
        cols=19,
        rows=15,
        crystal_count=10,
        braid_factor=0.40,
        player_speed=5.4,
        zombie_base_speed=2.4,
        label="19x15 · 10 Crystals",
    ),
    "MEDIUM": DifficultyConfig(
        name="MEDIUM",
        cols=23,
        rows=17,
        crystal_count=14,
        braid_factor=0.35,
        player_speed=5.6,
        zombie_base_speed=2.9,
        label="23x17 · 14 Crystals",
    ),
    "HARD": DifficultyConfig(
        name="HARD",
        cols=27,
        rows=19,
        crystal_count=18,
        braid_factor=0.30,
        player_speed=5.8,
        zombie_base_speed=3.35,
        label="27x19 · 18 Crystals",
    ),
}


@dataclass(frozen=True)
class LevelConfig:
    """Per-level progression parameters (3 levels total)."""

    level: int
    name: str
    zombie_count: int
    speed_multiplier: float
    start_delay_sec: float


LEVEL_CONFIGS: Dict[int, LevelConfig] = {
    1: LevelConfig(
        level=1,
        name="SECTOR 01 // QUARANTINE",
        zombie_count=1,
        speed_multiplier=1.00,
        start_delay_sec=2.4,
    ),
    2: LevelConfig(
        level=2,
        name="SECTOR 02 // BIO-LAB",
        zombie_count=2,
        speed_multiplier=1.12,
        start_delay_sec=2.0,
    ),
    3: LevelConfig(
        level=3,
        name="SECTOR 03 // CONTAINMENT CORE",
        zombie_count=3,
        speed_multiplier=1.24,
        start_delay_sec=1.6,
    ),
}

MAX_LEVELS: int = 3
STARTING_LIVES: int = 3
DFS_COMMIT_STEPS: int = 5  # Steps a DFS zombie commits before recalculating (prevents jitter)
