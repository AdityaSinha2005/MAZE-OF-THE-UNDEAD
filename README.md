# MAZE OF THE UNDEAD

A dark horror-arcade 2D maze survival game built in **Python + Pygame**, designed around **Breadth-First Search (BFS)** and **Depth-First Search (DFS)** zombie pathfinding and side-by-side algorithm visualization.

## Project Structure

```text
MAZE OF THE UNDEAD/
├── main.py                      # Application entry point & screen router (1440x900 @ 60 FPS)
├── requirements.txt             # Python dependency (pygame-ce)
├── README.md                    # Architecture & academic guide
├── game/
│   ├── config.py                # Palette tokens, resolution, difficulties, 3-level scaling
│   ├── state.py                 # RunState, GameSettings, PathfindingMetrics dataclasses
│   ├── maze/
│   │   ├── generator.py         # Braided maze generator with guaranteed loops & far spawns
│   │   └── pathfinding.py       # BFS (FIFO queue), DFS (LIFO stack), & step-by-step iterators
│   ├── entities/
│   │   ├── player.py            # Grid-aligned smooth survivor movement (WASD / Arrows)
│   │   ├── crystal.py           # Energy crystals & locked/unlocked exit gate logic
│   │   └── zombie.py            # Zombie AI: start delay, step-boundary recalc, DFS anti-jitter
│   ├── audio/
│   │   └── synth.py             # 100% code-synthesized retro horror SFX (no external files)
│   ├── graphics/
│   │   ├── theme.py             # Reusable NeonButton, chamfered panels, FontBook, CRT scanlines
│   │   └── sprites.py           # Procedural pixel-art survivor, zombies, crystals, exit, silhouettes
│   └── screens/
│       ├── base.py              # BaseScreen interface & ScreenContext
│       ├── main_menu.py         # Screen 1: Main Menu
│       ├── algorithm_lab.py     # Screen 2: Algorithm Selection (BFS vs DFS + Difficulty)
│       ├── gameplay.py          # Screen 3: Main Gameplay Screen (Maze, Top HUD, Side Telemetry)
│       ├── visualizer.py        # Screen 4: Side-by-Side BFS vs DFS Visualization Mode
│       ├── pause_overlay.py     # Screen 5: Translucent Pause Menu
│       ├── game_over.py         # Screen 6: Game Over ("YOU HAVE BEEN CAUGHT")
│       ├── victory.py           # Screen 7: Victory ("MAZE ESCAPED!")
│       ├── how_to_play.py       # Screen 8: Controls & Visual BFS/DFS Explainer
│       └── settings.py          # Runtime settings (Audio, AI path overlay, scanlines, shake)
└── tests/
    ├── test_maze.py             # Maze connectivity, loop count, far zombie spawning
    ├── test_pathfinding.py      # BFS shortest-path guarantee, DFS divergence, step iterators
    ├── test_gameplay_logic.py   # Exit lock/unlock, 3-level scaling, DFS anti-jitter AI
    └── test_screens_headless.py # Full 8-screen + Settings headless render & transition test
```

## Key Academic & Gameplay Design Choices

1. **Braided Mazes with Loops (`game/maze/generator.py`)**:
   - Standard spanning-tree mazes have only one simple path between any two cells, making BFS and DFS return identical paths.
   - Our generator carves a connected maze and then braids dead ends into loops so multiple competing routes exist, clearly exposing BFS's shortest-path guarantee vs DFS's deep-branch exploration.
2. **Zombie AI Stability (`game/entities/zombie.py`)**:
   - **Start Delay**: Zombies spawn far from the player and pause briefly at sector start.
   - **Step-Boundary Recalculation**: Zombies only recompute paths after completing a full grid step.
   - **DFS Anti-Jitter Commitment**: DFS zombies commit to following `DFS_COMMIT_STEPS` (5 tiles) down their chosen corridor before recalculating, eliminating back-and-forth oscillation.
3. **Zero External Assets**:
   - All pixel-art sprites, silhouettes, UI cards, and PCM sound waveforms are generated purely in Python code.

## Running the Game

```powershell
.\.venv\Scripts\python.exe main.py
```

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
