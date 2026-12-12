# KobraPy Manual

KobraPy is a simple Python implementation of the classic snake game.

## Requirements

- Python 3
- Pygame ([https://www.pygame.org](https://www.pygame.org))

## Setup and Running

Run the following commands from the KobraPy project directory. A virtual environment keeps Pygame separate from other Python projects and from your system Python installation.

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
.venv\Scripts\Activate.ps1
python -m pip install pygame
python kobra.py
```

When returning to the project in a new terminal, activate the existing environment again; you do not need to reinstall Pygame. The `.venv` directory is excluded from version control.

### Initial Game Speed

The initial speed of the snake can be configured using the `--speed` command-line argument.

For example, to start the game with an initial speed of 10:

```sh
python kobra.py --speed 10
```

The default initial speed is 6. Values below 6 are automatically adjusted to the minimum speed, while values above 15 are limited to the maximum speed.

As the game progresses, the snake's speed increases by 0.1 each time an apple is collected, until it reaches the maximum speed of 15.

If the snake dies or the game is restarted, its speed returns to the initial value specified when launching the game.

## The Game

Guide a snake through a rectangular arena, collecting apples that appear at random unoccupied grid positions within the arena. Each apple increases your score and makes the snake grow longer.

But beware! The arena borders are electrified, and the snake is poisonous to itself. Hitting a wall or biting its own tail ends the game.

The goal is simple: eat as many apples as you can.

## Controls

- **Arrow keys or WASD:** Steer the snake.
- **P:** Pause or resume the game.
- **R:** Restart the game.
- **Q or Escape:** Quit the game.

At the start and Game Over screens, press any key other than Q or Escape to begin a new game.

## Programming Exercise

For instructions on using KobraPy as a programming exercise, see [`docs/exercise.md`](exercise.md).