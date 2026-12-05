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

WINDOW_TITLE = "KobraPy"
GAME_SPEED = 7  # Game-loop iterations per second.
MIN_GAME_SPEED = 1
MAX_GAME_SPEED = 30
MAX_APPLE_COUNT = WIDTH // GRID_SIZE * (HEIGHT // GRID_SIZE)


# Set up Pygame.
# The window and fonts are used later to draw the game and its messages.

pygame.init()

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
game_speed = GAME_SPEED
apple_count = 1


# Helper functions.
# These functions draw reusable parts of the screen.
def center_prompt(title, subtitle, show_options=False):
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
            if show_options and event.key == pygame.K_o:
                configuration_panel()
                return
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


def configuration_panel():
    """Let the player configure the game before starting a new game."""
    global apple_count, game_speed

    selected_option = 0
    while True:
        arena.fill(ARENA_COLOR)
        draw_grid()

        title = BIG_FONT.render("Options", True, SCORE_COLOR)
        arena.blit(title, title.get_rect(center=(WIDTH / 2, HEIGHT / 4)))

        options = (
            f"Snake speed: {game_speed}",
            f"Apples at once: {apple_count}",
        )
        for index, option in enumerate(options):
            prefix = "> " if index == selected_option else "  "
            color = SCORE_COLOR if index == selected_option else MESSAGE_COLOR
            text = SMALL_FONT.render(prefix + option, True, color)
            arena.blit(
                text,
                text.get_rect(center=(WIDTH / 2, HEIGHT / 2 + index * 70)),
            )

        instructions = (
            "Up/Down: select option",
            "Left/Right: change value",
            "Enter: start game",
            "Q or Escape: quit",
        )
        for index, instruction in enumerate(instructions):
            text = SMALL_FONT.render(instruction, True, MESSAGE_COLOR)
            arena.blit(
                text,
                text.get_rect(center=(WIDTH / 2, HEIGHT * 3 / 4 + index * 45)),
            )

        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type != pygame.KEYDOWN:
                continue

            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return
            if event.key == pygame.K_UP:
                selected_option = (selected_option - 1) % 2
            elif event.key == pygame.K_DOWN:
                selected_option = (selected_option + 1) % 2
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                change = -1 if event.key == pygame.K_LEFT else 1
                if selected_option == 0:
                    game_speed = min(
                        MAX_GAME_SPEED,
                        max(MIN_GAME_SPEED, game_speed + change),
                    )
                else:
                    apple_count = min(
                        MAX_APPLE_COUNT,
                        max(1, apple_count + change),
                    )

        clock.tick(30)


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
        global apples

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

        # Starting over here keeps the same Snake object in use. Fresh
        # apples are created for the restarted game.
        if not self.alive:
            pygame.draw.rect(arena, DEAD_HEAD_COLOR, snake.head)
            center_prompt("Game Over", "Press to restart")

            # Choose a new random position and direction.
            self.x = random.randrange(2 * GRID_SIZE, WIDTH - 2 * GRID_SIZE, GRID_SIZE)
            self.y = random.randrange(2 * GRID_SIZE, HEIGHT - 2 * GRID_SIZE, GRID_SIZE)
            self.head = pygame.Rect(self.x, self.y, GRID_SIZE, GRID_SIZE)
            self.tail = []
            self._set_random_direction()
            self.alive = True
            self.got_apple = False

            apples = create_apples(self, apple_count)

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

    def __init__(self, snake, other_apples=()):
        # Choose from valid grid cells not occupied by the snake or apples.
        occupied_cells = {(snake.head.x, snake.head.y)}
        occupied_cells.update(
            (segment.x, segment.y) for segment in snake.tail
        )
        occupied_cells.update(
            (apple.rect.x, apple.rect.y)
            for apple in other_apples
            if apple.rect is not None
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


def create_apples(snake, count):
    """Create up to count apples on distinct, unoccupied arena cells."""
    apples = []
    while len(apples) < count:
        apple = Apple(snake, apples)
        if apple.rect is None:
            break
        apples.append(apple)
    return apples


# Start a game.
# Set up the score's screen position, create the objects, and wait for
# the player to start. The main loop below will reuse these objects.
score_rect = BIG_FONT.render("1", True, MESSAGE_COLOR).get_rect(
    center=(WIDTH / 2, HEIGHT / 20 + HEIGHT / 30)
)

draw_grid()

snake = Snake()

center_prompt(WINDOW_TITLE, "Press to start | O: options", show_options=True)
apples = create_apples(snake, apple_count)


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
        for apple in apples:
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
    for apple in tuple(apples):
        if apple.rect is not None and snake.head.colliderect(apple.rect):
            snake.got_apple = True
            apples.remove(apple)
            if len(apples) < apple_count:
                replacement = Apple(snake, apples)
                if replacement.rect is not None:
                    apples.append(replacement)
            break

    # Show this frame and limit how often the loop runs. The selected
    # game_speed controls both drawing and movement.
    pygame.display.update()
    clock.tick(game_speed)
