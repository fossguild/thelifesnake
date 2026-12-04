Project Architecture
====================

This document describes how the code is organized today and the structure we
plan to move to. The plan was discussed in #33 and is tracked in #37.

Current Structure
-----------------

The whole game lives in a single file, `kobra.py`. It handles Pygame setup,
game settings, the `Snake` and `Apple` classes, and the main game loop.

```text
.
├── assets/
│   └── font/
├── docs/
├── kobra.py
└── README.md
```

Planned Structure
-----------------

> **Status:** planned. None of these files exist yet. Until the migration
> happens, keep working on `kobra.py` as usual.

```text
.
├── src/
│   └── kobra/
│       ├── __init__.py
│       ├── main.py
│       ├── game.py
│       ├── config.py
│       ├── settings.py
│       └── entities/
│           ├── __init__.py
│           ├── snake.py
│           └── apple.py
├── tests/
├── assets/
├── docs/
└── pyproject.toml
```

Each module has a single responsibility:

| Module | Responsibility |
| --- | --- |
| `main.py` | Entry point; starts the game. |
| `game.py` | Main loop, keyboard events, game states (pause, restart), score. |
| `config.py` | Game constants: grid and window size, colors, title, speed. |
| `settings.py` | Pygame initialization, window, fonts, and clock. |
| `entities/snake.py` | `Snake` class: movement, tail, growth, collisions. |
| `entities/apple.py` | `Apple` class: position generation and drawing. |

Keeping the `Snake` and `Apple` logic separate from drawing also makes it
possible to test them with `pytest`, without opening a game window.

Migration Plan
--------------

Moving everything at once would conflict with most open pull requests, since
almost all of them edit `kobra.py`. The migration will instead be split into
small issues, done one at a time:

1. Add the package skeleton, `pyproject.toml`, and `pytest` setup.
2. Move the constants to `config.py`.
3. Move Pygame setup to `settings.py`.
4. Extract `Snake` and `Apple` into `entities/`.
5. Move the main loop to `game.py` and the entry point to `main.py`.
6. Add unit tests for movement, collisions, and apple placement.

Each step should keep the game working exactly as before. If you are about to
open a pull request that touches `kobra.py`, check whether a migration step is
in progress, and comment on #37 if your change may conflict with it.
