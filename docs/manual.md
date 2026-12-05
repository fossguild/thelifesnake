KobraPy Manual
==============

KobraPy is a simple Python implementation of the classic snake game.

Requirements
------------

- Python 3
- pygame-ce, the Pygame Community Edition (https://pyga.me)

The Python packages the game depends on are recorded in
[`requirements.txt`](../requirements.txt).

pygame-ce replaces the original `pygame` package and cannot be installed
alongside it. If `pygame` is already installed in your environment, run
`python -m pip uninstall pygame` before installing the requirements.

Setup and Running
-----------------

Run the following commands from the KobraPy project directory. A virtual
environment keeps Pygame separate from other Python projects and from your
system Python installation.

On Linux/macOS:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python kobra.py
```

On Windows (PowerShell):

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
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

Controls
--------

- **Arrow keys, WASD, or the numeric keypad:** Steer the snake. On the
  keypad, use 8 (up), 4 (left), 6 (right), and 2 or 5 (down).
- **P:** Pause or resume the game. A `Paused` label appears over the arena
  until play resumes.
- **F12:** Save a screenshot of the game as a PNG file in the current
  directory.
- **Q or Escape:** Quit the game.

F12 also works at the start and Game Over screens, where it keeps the
prompt open. Press any other key except Q or Escape to start a new game.

Programming Exercise
--------------------

For instructions on using KobraPy as a programming exercise, see
[`docs/exercise.md`](exercise.md).
