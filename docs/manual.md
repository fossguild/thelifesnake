KobraPy Manual
==============

KobraPy is a simple Python implementation of the classic snake game.

Requirements
------------

- Python 3
- Pygame (https://www.pygame.org)

Setup and Running
-----------------

Run the following commands from the KobraPy project directory. A virtual
environment keeps Pygame separate from other Python projects and from your
system Python installation.

On Linux/macOS:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pygame
python kobra.py
```

On Windows (PowerShell):

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install pygame
python kobra.py
```

When returning to the project in a new terminal, activate the existing
environment again; you do not need to reinstall Pygame. The `.venv`
directory is excluded from version control.

The Game
--------

Guide a snake through a rectangular arena, collecting apples that appear at
random unoccupied grid positions within the arena. Each apple increases your
score and makes the snake grow longer.

But beware! The arena borders are electrified, and the snake is poisonous to
itself. Hitting a wall or biting its own tail ends the game.

The goal is simple: eat as many apples as you can.

Before a game starts, press **O** on the start screen to open the options
panel. Use **Up/Down** to select an option and **Left/Right** to change its
value. The panel lets you adjust the snake's speed and the number of apples
present at once. The defaults are a speed of 7 and one apple. Press **Enter**
to start the game.

Controls
--------

- **Arrow keys or WASD:** Steer the snake.
- **O** on the start screen: Open the options panel.
- **P:** Pause or resume the game.
- **Q or Escape:** Quit the game.

At the start and Game Over screens, press any key other than Q or Escape to
begin a new game. On the start screen, press **O** to open the options panel
instead.

Programming Exercise
--------------------

For instructions on using KobraPy as a programming exercise, see
[`docs/exercise.md`](exercise.md).
