TheLifeSnake Manual
==============

TheLifeSnake is a simple Python implementation of the classic snake game.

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

Run the following commands from the TheLifeSnake project directory. A virtual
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

Each apple flashes during its last three seconds before it disappears.
The countdown stays visible, and pausing freezes both the timer and the
flashing.

A high score shows up in each session, so you can always try to improve at each play!
The snake's current movement direction (`UP`, `DOWN`, `LEFT`, or `RIGHT`) is
also displayed in the lower right corner and updates as you steer.

But beware! The arena borders are electrified, and the snake is poisonous to
itself. Hitting a wall or biting its own tail ends the game. Edge wrapping can
be enabled in the options panel to make the snake reappear on the opposite
side instead.

The Options panel also lets you toggle **Prevent immediate reversals**. It is off by default. When enabled, opposite-direction input is ignored while the snake has at least one tail segment. A snake with only its head can still reverse direction.

The goal is simple: eat as many apples as you can. When the game ends, the
Game Over screen shows your final score. If it beats the session high score
from an earlier game, a **New record!** notice appears below it.

Before a game starts, press **O** on the start screen to open the options
panel. Use **Up/Down** to select an option and **Left/Right** to change its
value. The defaults are a speed of 7, one regular apple, edge wrapping off,
and poisoned apples off. Press **Enter** to save your choices, then select
**Start** on the title screen.

You can also select **Options** on the title screen, highlight **Poisoned
apples**, and press **Enter** to toggle it. Both menus save the same setting.
Select **Back** to return to the title screen.

When enabled, one extra purple apple displays a white **X** above its
countdown. Eating it ends the game immediately without awarding a point
or a coin. It expires after ten seconds of play, just like a regular apple.
Regular apples take priority when space runs out.

A poisoned apple spawns at least three moves from the head and never
in the next three cells straight ahead. This includes paths across
wrapping edges. If no safe cell is free, the game waits for one.

Leaderboard
-----------

From the title menu, select **Leaderboard** and press **Enter** to view
your ten highest scores, listed from highest to lowest, each with the
gameplay options it was played with. Press **Enter**
again to return to the title menu. If no scores have been saved yet,
the screen shows `No scores yet.`

Only completed games with a positive score count. Losing or winning
records the result once; leaving an unfinished game with **Tab**, **Q**,
or **Esc** does not. Two games with the same score can both appear in
the ranking.

Unlike the session high score, the leaderboard survives closing and
reopening the game. Scores are stored locally in `leaderboard.json`
next to `kobra.py`.

Controls
--------

- **Arrow keys or WASD:** Steer the snake.
- **P:** Pause or resume the game.
- **R:** Restart the game.
- **Enter (paused):** Show the controls list. The list is also available from
  **Controls** in the main menu.
- **Arrow keys, WASD, or the numeric keypad:** Steer the snake. On the
  keypad, use 8 (up), 4 (left), 6 (right), and 2 or 5 (down).
- **P:** Pause or resume the game. A `Paused` label appears over the arena
  until play resumes.
- **G:** Show or hide the background grid. It does nothing while the game is
  paused, and the grid is shown again when a new game starts.
- **V:** Hide or show the HUD during play: score, high score, coins, direction,
  and pause hint. Apple timers and the pause menu stay visible. The HUD is
  visible at the start of every new game.
- **F12:** Save a screenshot of the game as a PNG file in the `screenshots`
  directory next to `kobra.py`, which is created if needed. During gameplay
  or pause, a successful save shows `Screenshot saved` for about two seconds.
  Pressing F12 again restarts the timer after a successful save. The message
  disappears even while paused and is not included in screenshots.
- **C:** Cycle the snake's color during play: green, yellow, blue, purple, then
  back to green. The selected color is kept when you restart a game.
- **Shift (hold):** Make the snake move faster while the key is held. The speed
  is multiplied by 2 (`SPEED_BOOST_FACTOR`), up to the maximum game speed of 30
  (`BOOST_MAX_SPEED`), and it never drops below the normal speed. At the
  maximum speed, Shift has no further effect. It has no effect while the game
  is paused or when the window is not focused.
- **P:** Pause or resume the game.
- **Q or Escape:** Quit the game.

F12 also works at the start and Game Over screens, where it keeps the prompt 
open. On the start screen, press **O** to open the options panel. 
Press any other key except Q, Escape, F12, or O (on the start screen) to start 
a new game.

Programming Exercise
--------------------

For instructions on using TheLifeSnake as a programming exercise, see
[`docs/exercise.md`](exercise.md).
