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

import random
import sys
from datetime import datetime
from pathlib import Path

import pygame


# Game settings.
# Change these values to customize the game without changing its rules.

WIDTH, HEIGHT = 800, 800  # Game screen dimensions.
GRID_SIZE = 50  # Side length of each grid cell.

HEAD_COLOR = "#00aa00"
DEAD_HEAD_COLOR = "#4b0082"
TAIL_COLOR = "#00ff00"
APPLE_COLOR = "#aa0000"
ARENA_COLOR = "#202020"
GRID_COLOR = "#3c3c3b"
SCORE_COLOR = "#ffffff"
MESSAGE_COLOR = "#808080"
SELECTED_COLOR = "#00ff00"  # Marks the chosen difficulty in the menus.

WINDOW_TITLE = "KobraPy"

# Difficulty options: (label, game-loop iterations per second).
DIFFICULTIES = (("Easy", 5), ("Medium", 7), ("Hard", 9))
DEFAULT_DIFFICULTY = 1  # Index of "Medium".


# Set up Pygame.
# The window and fonts are used later to draw the game and its messages.

pygame.init()

clock = pygame.time.Clock()
arena = pygame.display.set_mode((WIDTH, HEIGHT))

# Resolve assets relative to this file, so the game can be started from
# any working directory.
ASSETS_DIR = Path(__file__).resolve().parent / "assets"
FONT_PATH = ASSETS_DIR / "font" / "GetVoIP-Grotesque.ttf"

# Use Pygame's default font if the bundled font is missing.
try:
    BIG_FONT = pygame.font.Font(FONT_PATH, int(WIDTH / 8))
    SMALL_FONT = pygame.font.Font(FONT_PATH, int(WIDTH / 20))
except FileNotFoundError:
    BIG_FONT = pygame.font.Font(None, int(WIDTH / 8))
    SMALL_FONT = pygame.font.Font(None, int(WIDTH / 20))

pygame.display.set_caption(WINDOW_TITLE)

game_on = 1
show_grid = True

# Index into DIFFICULTIES. It is only changed in the Options screen, so
# it is kept after a Game Over and restart. Closing the game resets it.
difficulty_index = DEFAULT_DIFFICULTY


# Helper functions.
# These functions draw reusable parts of the screen.
def center_prompt(title, subtitle, hint=None):
    """Display a prompt and wait for a key or quit event.

    Return the key that was pressed. The optional `hint` is shown in a
    third line below the subtitle.
    """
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

    if hint:
        center_hint = SMALL_FONT.render(hint, True, MESSAGE_COLOR)
        center_hint_rect = center_hint.get_rect(
            center=(WIDTH / 2, HEIGHT * 3 / 4)
        )
        arena.blit(center_hint, center_hint_rect)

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

    return event.key


def draw_menu(title, options, cursor, chosen=None):
    """Draw a menu screen.

    The option under the cursor is shown between "> <" markers. The
    option whose index is `chosen` is shown in SELECTED_COLOR.
    """
    arena.fill(ARENA_COLOR)

    title_surface = BIG_FONT.render(title, True, MESSAGE_COLOR)
    arena.blit(title_surface, title_surface.get_rect(center=(WIDTH / 2, HEIGHT / 4)))

    for index, label in enumerate(options):
        if index == chosen:
            color = SELECTED_COLOR
        elif index == cursor:
            color = SCORE_COLOR
        else:
            color = MESSAGE_COLOR

        text = f"> {label} <" if index == cursor else label
        surface = SMALL_FONT.render(text, True, color)
        rect = surface.get_rect(center=(WIDTH / 2, HEIGHT / 2 + index * HEIGHT / 10))
        arena.blit(surface, rect)

    pygame.display.update()


def run_menu(title, options, cursor=0, chosen=None):
    """Show a menu and return the index of the option confirmed with Enter.

    Navigate with W/S or the Up/Down arrows. Q (or Esc) quits the game.
    """
    draw_menu(title, options, cursor, chosen)

    while True:
        event = pygame.event.wait()

        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_KP8):
                cursor = (cursor - 1) % len(options)
            elif event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_KP2):
                cursor = (cursor + 1) % len(options)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return cursor

        # Redraw after any event, so the screen also recovers from
        # being covered by another window.
        draw_menu(title, options, cursor, chosen)


def options_screen():
    """Let the player choose the difficulty, or go back."""
    global difficulty_index

    labels = [label for label, _ in DIFFICULTIES] + ["Back"]
    back_index = len(DIFFICULTIES)
    cursor = difficulty_index

    while True:
        choice = run_menu("Options", labels, cursor, difficulty_index)
        if choice == back_index:
            return
        difficulty_index = choice
        cursor = choice


def title_screen():
    """Show the Title Screen. Return when the player selects Start."""
    cursor = 0
    while True:
        choice = run_menu(WINDOW_TITLE, ["Start", "Options"], cursor)
        if choice == 0:
            return
        options_screen()
        cursor = 1

def save_screenshot():
    """Save the current screen as a PNG file in the working directory."""
    # The timestamp gives each screenshot a unique, sortable name.
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    filename = f"screenshot-{timestamp}.png"
    try:
        pygame.image.save(arena, filename)
    except (pygame.error, OSError) as error:
        print(f"Could not save screenshot: {error}", file=sys.stderr)


def draw_grid():
    """Draw the arena grid."""
    for x in range(0, WIDTH, GRID_SIZE):
        for y in range(0, HEIGHT, GRID_SIZE):
            rect = pygame.Rect(x, y, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(arena, GRID_COLOR, rect, 1)


def draw_score(score):
    """Draw the current score at the top of the arena."""
    score_surface = BIG_FONT.render(f"{score}", True, SCORE_COLOR)
    score_rect = score_surface.get_rect(
        center=(WIDTH / 2, HEIGHT / 20 + HEIGHT / 30)
    )
    arena.blit(score_surface, score_rect)


# Game objects.
# A snake is made of a head and a list of tail segments.
class Snake:
    """Track the snake's segments, movement, and collisions."""

    def __init__(self):
        self.x = random.randrange(2 * GRID_SIZE, WIDTH - 2 * GRID_SIZE, GRID_SIZE)
        self.y = random.randrange(2 * GRID_SIZE, HEIGHT - 2 * GRID_SIZE, GRID_SIZE)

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
        global apple, show_grid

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

        # Starting over here keeps the same Snake object in use. A new
        # apple is also created so that a restarted game has fresh food.
        if not self.alive:
            pygame.draw.rect(arena, DEAD_HEAD_COLOR, snake.head)
            key = center_prompt(
                "Game Over", "Press to restart", "Press M for menu"
            )
            show_grid = True

            # Choose a new random position and direction.
            self.x = random.randrange(2 * GRID_SIZE, WIDTH - 2 * GRID_SIZE, GRID_SIZE)
            self.y = random.randrange(2 * GRID_SIZE, HEIGHT - 2 * GRID_SIZE, GRID_SIZE)
            self.head = pygame.Rect(self.x, self.y, GRID_SIZE, GRID_SIZE)
            self.tail = []
            self._set_random_direction()
            self.alive = True
            self.got_apple = False

            apple = Apple(self)

            # M goes back to the Title Screen, where the difficulty can
            # be changed. Any other key restarts right away.
            if key == pygame.K_m:
                title_screen()

        # To make the tail follow, remember where the head was before
        # moving it. Normally the last tail segment is then removed, so
        # the snake's length stays the same. After eating an apple, keep
        # that segment for one turn instead: this makes the snake grow.
        if self.xmov or self.ymov:
            self.tail.insert(
                0, pygame.Rect(self.head.x, self.head.y, GRID_SIZE, GRID_SIZE)
            )

            if self.got_apple:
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

    def update(self):
        """Draw the apple."""
        if self.rect is not None:
            pygame.draw.rect(arena, APPLE_COLOR, self.rect)


# Start a game.
# Set up the pause label, create the objects, and wait for the player
# to start. The main loop below will reuse these objects.
pause_label = SMALL_FONT.render("Paused", True, SCORE_COLOR, ARENA_COLOR)
pause_rect = pause_label.get_rect(center=(WIDTH // 2, HEIGHT // 2))

snake = Snake()
apple = Apple(snake)

title_screen()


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
            elif event.key == pygame.K_F12:
                save_screenshot()
            elif event.key == pygame.K_m:
                # Abandon the current game and go back to the Title
                # Screen (works while paused too). The difficulty chosen
                # in Options is applied to the new game.
                game_on = 1
                snake = Snake()
                apple = Apple(snake)
                title_screen()
                # Drop events queued for the old game.
                break
            # Ignore movement keys while paused.
            elif not game_on:
                continue
            elif event.key == pygame.K_g:
                show_grid = not show_grid
            elif event.key in (
                pygame.K_DOWN, pygame.K_s, pygame.K_KP2, pygame.K_KP5
            ):
                snake.ymov = 1
                snake.xmov = 0
            elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_KP8):
                snake.ymov = -1
                snake.xmov = 0
            elif event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_KP6):
                snake.ymov = 0
                snake.xmov = 1
            elif event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_KP4):
                snake.ymov = 0
                snake.xmov = -1

    # Advance the snake only during active play.
    if game_on:
        snake.update()

    arena.fill(ARENA_COLOR)
    if show_grid:
        draw_grid()
    apple.update()

    # Draw tail segments first and the head last, so the head is visible.
    for square in snake.tail:
        pygame.draw.rect(arena, TAIL_COLOR, square)

    pygame.draw.rect(arena, HEAD_COLOR, snake.head)

    # The tail length represents the number of apples collected.
    draw_score(len(snake.tail))

    # Collecting an apple schedules growth on the next snake update.
    # A new apple then appears for the player to collect.
    if apple.rect is not None and snake.head.colliderect(apple.rect):
        snake.got_apple = True
        apple = Apple(snake)

    if not game_on:
        under_pause_label = arena.subsurface(pause_rect).copy()
        arena.blit(pause_label, pause_rect)

    pygame.display.update()
    if not game_on:
        # The next update may draw Game Over over this frame.
        arena.blit(under_pause_label, pause_rect)

    # The selected difficulty controls both drawing and movement.
    clock.tick(DIFFICULTIES[difficulty_index][1])