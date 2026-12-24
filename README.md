# MAZE OF THE UNDEAD

A dark survival-horror 2D arcade maze game built in **Python + Pygame**, designed around **Breadth-First Search (BFS)** and **Depth-First Search (DFS)** zombie pathfinding, live algorithm comparison, and 100% code-generated graphics and synthesized audio.

## Project Structure

```text
MAZE OF THE UNDEAD/
├── main.py                      # Entry point, DPI/SCALED window setup & screen state machine
├── requirements.txt             # Python dependency (pygame-ce)
├── README.md                    # Project architecture, controls & viva guide
├── game/
│   ├── config.py                # Palette tokens, 1440x900 layout, Easy/Medium/Hard & 3-level configs
│   ├── state.py                 # RunState, GameSettings, and PathfindingMetrics dataclasses
│   ├── maze/
│   │   ├── generator.py         # Procedural braided maze generator with guaranteed loops & far spawns
│   │   └── pathfinding.py       # BFS (FIFO queue), DFS (LIFO stack), & step-by-step iterators
│   ├── entities/
│   │   ├── player.py            # Grid-aligned smooth survivor movement (WASD / Arrows)
│   │   ├── crystal.py           # Energy crystals (sole collectible) & locked/unlocked exit gate
│   │   └── zombie.py            # Zombie AI: start delay, step-boundary recalc, DFS 5-step commit
│   ├── audio/
│   │   └── synth.py             # 100% code-synthesized horror SFX & proximity heartbeat (no external files)
│   ├── graphics/
│   │   ├── theme.py             # Shared typography & helper utilities
│   │   └── sprites.py           # Code-drawn human survivor, zombies, crystals, exit gate & illustrations
│   └── screens/
│       ├── base.py              # BaseScreen interface & ScreenContext
│       ├── mobile_ui.py         # Shared 540x960 portrait corridor, smoked cards & TouchDPad
│       ├── menu_scene.py        # Screen 1: Perspective dark corridor Main Menu with mouse flashlight
│       ├── main_menu.py         # Re-export of MainMenuScreen from menu_scene
│       ├── algorithm_lab.py     # Screen 2: Choose Your Hunt (BFS vs DFS & Easy/Medium/Hard)
│       ├── gameplay.py          # Screen 3: Central maze, Pursuit Engine, live Tab AI switch & Torchlight
│       ├── visualizer.py        # Screen 4: Interactive Pathfinding Lab (side-by-side BFS vs DFS)
│       ├── pause_overlay.py     # Screen 5: Translucent smoked-glass Pause overlay
│       ├── game_over.py         # Screen 6: Game Over ("You Have Been Caught")
│       ├── victory.py           # Screen 7: Victory ("Maze Escaped!")
│       ├── how_to_play.py       # Screen 8: Controls, survival rules & live mini-chase diagram
│       └── settings.py          # Audio, path overlay, Torchlight Darkness Mode, shake & scanlines
└── tests/
    ├── test_maze.py             # Maze connectivity, loop count, far zombie spawning
    ├── test_pathfinding.py      # BFS shortest-path optimality, DFS divergence, step iterators
    ├── test_gameplay_logic.py   # Exit lock/unlock, 3-level scaling, DFS anti-jitter AI
    └── test_screens_headless.py # Full screen transitions, responsive breakpoints, live toggles & Visualizer tests
```

## Key Academic & Gameplay Design Choices

1. **Braided Mazes with Loops (`game/maze/generator.py`)**:
   - Standard spanning-tree mazes have only one simple path between any two cells, making BFS and DFS return identical routes.
   - Our generator carves a connected maze and then braids dead ends into loops so multiple competing routes exist, exposing BFS's shortest-path guarantee vs DFS's deep exploration.
2. **Zombie AI Stability (`game/entities/zombie.py`)**:
   - **Initial Delay**: Zombies spawn far from the survivor and pause briefly at sector start.
   - **Step-Boundary Recalculation**: Paths only recalculate after finishing a full grid step.
   - **DFS Anti-Jitter Commitment**: DFS zombies commit to `DFS_COMMIT_STEPS` (5 tiles) along their chosen corridor before recalculating to eliminate back-and-forth oscillation.
3. **Interactive Algorithm Demonstrations**:
   - **Pathfinding Lab (`visualizer.py`)**: Shows BFS vs DFS side-by-side with live `FIFO Queue` / `LIFO Stack` snapshots, plus **Left-click** (move Target `P`), **Right-click** (move Zombie `Z`), and **Shift+Click** (toggle Wall) for live experiments.
   - **Live Gameplay Switch (`gameplay.py`)**: Press **`Tab`** mid-game to swap active zombies between BFS and DFS, and **`F`** to toggle Torchlight Darkness Mode.
4. **Zero External Assets**:
   - All character art, corridor lighting, UI surfaces, and PCM waveforms are generated purely in Python code.

## Running the Game

```powershell
.\.venv\Scripts\python.exe main.py
```

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
