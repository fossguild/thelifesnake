
#!/usr/bin/env python3
#
#   Copyright (c) 2023, Monaco F. J. <monaco@usp.br>
#
#   This file is part of KobraPy.
#
#   KobraPy is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program.  If not, see <http://www.gnu.org/licenses/>.

import argparse
import random
import sys
from pathlib import Path

import pygame

# Game settings.
# Change these values to customize the game without changing its rules.

CELLS = 16  # Number of grid cells per side of the arena.
MAX_GRID_SIZE = 50  # Largest side length of each grid cell.
SCREEN_FRACTION = 0.8  # Fraction of the screen the window may occupy.

HEAD_COLOR = "#00aa00"
DEAD_HEAD_COLOR = "#4b0082"
TAIL_COLOR = "#00ff00"
APPLE_COLOR = "#aa0000"
ARENA_COLOR = "#202020"
GRID_COLOR = "#3c3c3b"
SCORE_COLOR = "#ffffff"
MESSAGE_COLOR = "#808080"

WINDOW_TITLE = "KobraPy"

# Game speed settings.
MINIMAL_GAME_SPEED = 6
STEP_GAME_SPEED = 0.1
MAXIMAL_GAME_SPEED = 15

# Set up Pygame.

# Command-line arguments.
parser = argparse.ArgumentParser()

# Set the initial speed of the snake.
parser.add_argument(
    "--speed",
    type=float,
    default=MINIMAL_GAME_SPEED,
)

args = parser.parse_args()

initial_game_speed = min(
    max(args.speed, MINIMAL_GAME_SPEED),
    MAXIMAL_GAME_SPEED
)

current_game_speed = initial_game_speed

# The window and fonts are used later to draw the game and its messages.

pygame.init()

# Fit the arena on the screen. The number of cells stays fixed, so the
# grid density is the same on every display; only the cell size changes.
# The window is never larger than CELLS * MAX_GRID_SIZE (800x800 by
# default). SCREEN_FRACTION leaves room for the title bar and taskbar.
screen_info = pygame.display.Info()
max_side = int(min(screen_info.current_w, screen_info.current_h) * SCREEN_FRACTION)

GRID_SIZE = max(1, min(MAX_GRID_SIZE, max_side // CELLS))
WIDTH = HEIGHT = CELLS * GRID_SIZE  # Game screen dimensions.

clock = pygame.time.Clock()
arena = pygame.display.set_mode((WIDTH, HEIGHT))

# Resolve assets relative to this file, so the game can be started from
# any working directory.
ASSETS_DIR = Path(__file__).resolve().parent / "assets"
FONT_PATH = ASSETS_DIR / "font" / "GetVoIP-Grotesque.ttf"

BIG_FONT = pygame.font.Font(FONT_PATH, int(WIDTH / 8))
SMALL_FONT = pygame.font.Font(FONT_PATH, int(WIDTH / 20))

pygame.display.set_caption(WINDOW_TITLE)

game_on = True


# Helper functions.
# These functions draw reusable parts of the screen.
def center_prompt(title, subtitle):
    """Display a prompt and wait for a key or quit event."""
    center_title = BIG_FONT.render(title, True, MESSAGE_COLOR)
    center_title_rect = center_title.get_rect(
        center=(WIDTH / 2, HEIGHT / 2)
    )
    arena.blit(center_title, center_title_rect)

    center_subtitle = SMALL_FONT.render(subtitle, True, MESSAGE_COLOR)
    center_subtitle_rect = center_subtitle.get_rect(
        center=(WIDTH / 2, HEIGHT * 2 / 3)
    )
    arena.blit(center_subtitle, center_subtitle_rect)

    pygame.display.update()

    # Pause here until the player presses a key. The same prompt is used
    # when a new game starts and when a game ends.
    # The window-close event must also work while we are waiting.
    while (event := pygame.event.wait()):
        if event.type == pygame.KEYDOWN:
            break
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    if event.key in (pygame.K_q, pygame.K_ESCAPE):
        pygame.quit()
        sys.exit()


def draw_grid():
    """Draw the arena grid."""
    for x in range(0, WIDTH, GRID_SIZE):
        for y in range(0, HEIGHT, GRID_SIZE):
            rect = pygame.Rect(x, y, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(arena, GRID_COLOR, rect, 1)


# Game objects.
# A snake is made of a head and a list of tail segments.
class Snake:
    """Track the snake's segments, movement, and collisions."""

    def __init__(self):
        self.x = random.randrange(
            2 * GRID_SIZE, WIDTH - 2 * GRID_SIZE, GRID_SIZE
        )
        self.y = random.randrange(
            2 * GRID_SIZE, HEIGHT - 2 * GRID_SIZE, GRID_SIZE
        )

        self._set_random_direction()

        # Rect stores a segment's position and size. The tail is a list
        # of earlier head positions, with the newest segment first.
        self.head = pygame.Rect(self.x, self.y, GRID_SIZE, GRID_SIZE)
        self.tail = []
        self.alive = True
        self.got_apple = False

    def _set_random_direction(self):
        """Choose a direction with at least half the grid as clearance."""
        directions = ((0, -1), (0, 1), (-1, 0), (1, 0))
        clearance = min(WIDTH, HEIGHT) // GRID_SIZE // 2 * GRID_SIZE
        safe_directions = [
            (xmov, ymov)
            for xmov, ymov in directions
            if 0 <= self.x + xmov * clearance < WIDTH
            and 0 <= self.y + ymov * clearance < HEIGHT
        ]
        self.xmov, self.ymov = random.choice(safe_directions)

    def update(self):
        """Check collisions, restart if needed, and move the snake."""
        global apple, current_game_speed

        # The head must not leave the arena. Check where the next move
        # would take it, so the snake dies at the wall, still visible.
        next_x = self.head.x + self.xmov * GRID_SIZE
        next_y = self.head.y + self.ymov * GRID_SIZE
        if next_x not in range(0, WIDTH) or next_y not in range(0, HEIGHT):
            self.alive = False

        # Every tail segment occupies one cell. If the head shares that
        # cell, the snake has bitten itself.
        for square in self.tail:
            if self.head.x == square.x and self.head.y == square.y:
                self.alive = False

        # Moving back onto the first tail segment is also a self-collision.
        # Otherwise, a one-segment tail would just swap places with the head.
        next_head = self.head.move(
            self.xmov * GRID_SIZE, self.ymov * GRID_SIZE
        )
        if self.tail and next_head == self.tail[0]:
            self.alive = False

        # Starting over here keeps the same Snake object in use. A new
        # apple is also created so that a restarted game has fresh food.
        if not self.alive:
            pygame.draw.rect(arena, DEAD_HEAD_COLOR, snake.head)
            current_game_speed = initial_game_speed
            center_prompt("Game Over", "Press to restart")

            # Choose a new random position and direction.
            self.x = random.randrange(
                2 * GRID_SIZE, WIDTH - 2 * GRID_SIZE, GRID_SIZE
            )
            self.y = random.randrange(
                2 * GRID_SIZE, HEIGHT - 2 * GRID_SIZE, GRID_SIZE
            )
            self.head = pygame.Rect(self.x, self.y, GRID_SIZE, GRID_SIZE)
            self.tail = []
            self._set_random_direction()
            self.alive = True
            self.got_apple = False

            apple = Apple(self)

        # To make the tail follow, remember where the head was before
        # moving it. Normally the last tail segment is then removed, so
        # the snake's length stays the same. After eating an apple, keep
        # that segment for one turn instead: this makes the snake grow.
        if self.xmov or self.ymov:
            self.tail.insert(
                0, pygame.Rect(self.head.x, self.head.y, GRID_SIZE, GRID_SIZE)
            )

            if self.got_apple:
                current_game_speed = min(
                    current_game_speed + STEP_GAME_SPEED,
                    MAXIMAL_GAME_SPEED
                )
                self.got_apple = False
            else:
                self.tail.pop()

            # Multiplying by GRID_SIZE moves exactly one whole grid cell.
            self.head.x += self.xmov * GRID_SIZE
            self.head.y += self.ymov * GRID_SIZE


class Apple:
    """Represent an apple in the arena."""

    def __init__(self, snake):
        # Choose from valid grid cells not occupied by the snake.
        occupied_cells = {(snake.head.x, snake.head.y)}
        occupied_cells.update(
            (segment.x, segment.y) for segment in snake.tail
        )
        available_cells = [
            (x, y)
            for x in range(0, WIDTH, GRID_SIZE)
            for y in range(0, HEIGHT, GRID_SIZE)
            if (x, y) not in occupied_cells
        ]

        self.rect = None
        if available_cells:
            x, y = random.choice(available_cells)
            self.rect = pygame.Rect(x, y, GRID_SIZE, GRID_SIZE)

    def draw(self):
        """Draw the apple."""
        if self.rect is not None:
            pygame.draw.rect(arena, APPLE_COLOR, self.rect)


# Start a game.
# Set up the score's screen position, create the objects, and wait for
# the player to start. The main loop below will reuse these objects.
score_rect = BIG_FONT.render("1", True, MESSAGE_COLOR).get_rect(
    center=(WIDTH / 2, HEIGHT / 20 + HEIGHT / 30)
)


def start_game():
    global game_on, current_game_speed

    # Necessary for the game restart during a pause.
    game_on = True
    current_game_speed = initial_game_speed
    arena.fill(ARENA_COLOR)
    draw_grid()

    snake = Snake()
    apple = Apple(snake)

    center_prompt(WINDOW_TITLE, "Press to start")

    return snake, apple


snake, apple = start_game()


# Main game loop.
# Each iteration reads input, advances the game (unless paused), draws
# the screen, and limits the pace. Keeping these steps visible makes it
# easier to understand how keyboard actions affect what appears on screen.

while True:
    # Handle input and window events first, so keys can affect this turn.
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            elif event.key == pygame.K_p:
                game_on = not game_on
            elif event.key == pygame.K_r:
                snake, apple = start_game()
            # Ignore movement keys while paused.
            elif not game_on:
                continue
            elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                snake.ymov = 1
                snake.xmov = 0
            elif event.key == pygame.K_UP or event.key == pygame.K_w:
                snake.ymov = -1
                snake.xmov = 0
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                snake.ymov = 0
                snake.xmov = 1
            elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                snake.ymov = 0
                snake.xmov = -1

    # While paused, do not advance the snake or redraw the arena.
    # The existing objects are still displayed below.
    if game_on:
        snake.update()
        arena.fill(ARENA_COLOR)
        draw_grid()
        apple.draw()

    # Draw tail segments first and the head last, so the head is visible.
    for square in snake.tail:
        pygame.draw.rect(arena, TAIL_COLOR, square)

    pygame.draw.rect(arena, HEAD_COLOR, snake.head)

    # The tail length represents the number of apples collected.
    score = BIG_FONT.render(f"{len(snake.tail)}", True, SCORE_COLOR)
    arena.blit(score, score_rect)

    # Collecting an apple schedules growth on the next snake update.
    # A new apple then appears for the player to collect.
    if apple.rect is not None and snake.head.colliderect(apple.rect):
        snake.got_apple = True
        apple = Apple(snake)

    # Show this frame and limit how often the game loop runs.
    # The current game speed controls the update frequency.
    pygame.display.update()
    clock.tick(current_game_speed)
