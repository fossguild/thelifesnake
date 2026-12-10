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

import math
import json
import os
import random
import sys
from datetime import datetime
from pathlib import Path

import pygame


# Game settings.
# Change these values to customize the game without changing its rules.

WIDTH, HEIGHT = 800, 800  # Game screen dimensions.
GRID_SIZE = 50  # Side length of each grid cell.

# Each palette pairs a darker head with a lighter tail.
SNAKE_PALETTES = (
    ("#00aa00", "#00ff00"),  # Green.
    ("#c89b00", "#ffe45c"),  # Yellow.
    ("#2878cc", "#75baff"),  # Blue.
    ("#a75acf", "#e2a2ff"),  # Purple.
)
DEAD_HEAD_COLOR = "#4b0082"
APPLE_COLOR = "#aa0000"
ARENA_COLOR = "#202020"
GRID_COLOR = "#3c3c3b"
SCORE_COLOR = "#ffffff"
HIGH_SCORE_COLOR = "#808080"
COIN_COLOR = "#ffd700"
MESSAGE_COLOR = "#808080"
SELECTED_COLOR = "#00ff00"  # Marks the chosen difficulty in the menus.

WINDOW_TITLE = "KobraPy"
GAME_SPEED = 7  # Game-loop iterations per second.
APPLE_LIFETIME_SECONDS = 10  # Time before an uneaten apple is replaced.
MIN_GAME_SPEED = 1
MAX_GAME_SPEED = 30
MAX_APPLE_COUNT = WIDTH // GRID_SIZE * (HEIGHT // GRID_SIZE)
SKIN_ROLL_COST = 5
ROULETTE_STEPS = 14
RAINBOW_CHANCE = 0.10

# Difficulty options: (label, game-loop iterations per second).
DIFFICULTIES = (("Easy", 5), ("Medium", 7), ("Hard", 9))
DEFAULT_DIFFICULTY = 1  # Index of "Medium".

# Selected options are stored next to the script, wherever it is run from.
CONFIG_PATH = Path(__file__).resolve().parent / "config.json"
LEADERBOARD_PATH = Path(__file__).resolve().parent / "leaderboard.json"
LEADERBOARD_LIMIT = 10
NOTICE_DURATION_MS = 2000  # Screenshot and configuration notices.


# Set up Pygame.
# The window and fonts are used later to draw the game and its messages.

pygame.init()

clock = pygame.time.Clock()
arena = pygame.display.set_mode((WIDTH, HEIGHT))

# Resolve assets relative to this file, so the game can be started from
# any working directory.
ASSETS_DIR = Path(__file__).resolve().parent / "assets"
AUDIO_DIR = ASSETS_DIR / "audio"
FONT_PATH = ASSETS_DIR / "font" / "GetVoIP-Grotesque.ttf"

BIG_FONT = pygame.font.Font(FONT_PATH, int(WIDTH / 8))
SMALL_FONT = pygame.font.Font(FONT_PATH, int(WIDTH / 20))
APPLE_TIMER_FONT = pygame.font.Font(FONT_PATH, GRID_SIZE // 3)
APPLE_SOUND_1_PATH = AUDIO_DIR / "APPLE_SOUND_1.mp3"
APPLE_SOUND_2_PATH = AUDIO_DIR / "APPLE_SOUND_2.mp3"
APPLE_SOUND_3_PATH = AUDIO_DIR / "APPLE_SOUND_3.mp3"
APPLE_SOUND_4_PATH = AUDIO_DIR / "APPLE_SOUND_4.mp3"
GAME_OVER_SOUND_PATH = AUDIO_DIR / "GAME_OVER_SOUND.mp3"
SCREENSHOT_DIR = Path(__file__).resolve().parent / "screenshots"

# Use Pygame's default font if the bundled font is missing.
try:
    BIG_FONT = pygame.font.Font(FONT_PATH, int(WIDTH / 8))
    SMALL_FONT = pygame.font.Font(FONT_PATH, int(WIDTH / 20))
except FileNotFoundError:
    BIG_FONT = pygame.font.Font(None, int(WIDTH / 8))
    SMALL_FONT = pygame.font.Font(None, int(WIDTH / 20))

pygame.display.set_caption(WINDOW_TITLE)

game_on = True
game_speed = GAME_SPEED
apple_count = 1
show_grid = True
games_played = 0  # Number of games finished since the program started.

# Index into DIFFICULTIES. It is changed in the Options screen and saved
# to CONFIG_PATH, so it persists between game launches.
difficulty_index = DEFAULT_DIFFICULTY

# Text of the current configuration warning, and when it expires.
config_warning = ()
config_warning_until = 0


# Helper functions.
# These functions handle reusable game actions and screen drawing.
def quit_game():
    """Save the options, close the game window and exit the program."""
    try:
        save_config()
    except OSError as error:
        print(f"Could not save {CONFIG_PATH}: {error}", file=sys.stderr)
    pygame.quit()
    sys.exit()


def center_prompt(title, subtitle, hint=None, show_options=True):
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
            if event.key == pygame.K_F12:
                save_screenshot()
                continue
            if show_options and event.key == pygame.K_o:
                configuration_panel()
                return
            break
        if event.type == pygame.QUIT:
            quit_game()

    if event.key in (pygame.K_q, pygame.K_ESCAPE):
        quit_game()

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

    # The whole menu is redrawn each time, so nothing needs restoring.
    # Menus use a higher position, so the warning does not hide the title.
    draw_config_warning(HEIGHT // 20)
    pygame.display.update()


def run_menu(title, options, cursor=0, chosen=None):
    """Show a menu and return the index of the option confirmed with Enter.

    Navigate with W/S or the Up/Down arrows. Q (or Esc) quits the game.
    """
    draw_menu(title, options, cursor, chosen)

    while True:
        # Wake up regularly, even without input, so warnings can expire.
        event = pygame.event.wait(100)

        if event.type == pygame.QUIT:
            quit_game()

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                quit_game()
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
        try:
            save_config()
        except OSError as error:
            show_config_warning("Could not update config.json", error.strerror)


def leaderboard_screen(rows):
    """Show the saved scores until the player returns to the title screen."""
    while True:
        arena.fill(ARENA_COLOR)

        title = SMALL_FONT.render("Leaderboard", True, SCORE_COLOR)
        arena.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 10)))

        for index, text in enumerate(rows):
            line = SMALL_FONT.render(text, True, SCORE_COLOR)
            y = HEIGHT // 5 + index * HEIGHT // 16
            arena.blit(line, line.get_rect(center=(WIDTH // 2, y)))

        back = SMALL_FONT.render("> Back <", True, SCORE_COLOR)
        arena.blit(back, back.get_rect(center=(WIDTH // 2, 9 * HEIGHT // 10)))
        pygame.display.update()

        event = pygame.event.wait()
        if event.type == pygame.QUIT:
            quit_game()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                quit_game()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return


def title_screen():
    """Show the Title Screen. Return when the player selects Start."""
    cursor = 0
    while True:
        choice = run_menu(WINDOW_TITLE, ["Start", "Options"], cursor)
        if choice == 0:
            return
        options_screen()
        cursor = 1


def title_screen():
    """Show the title screen. Return when the player selects Start."""
    try:
        scores = load_scores()
        rows = [f"{rank}.  {score}" for rank, score in enumerate(scores, start=1)]
        if not rows:
            rows = ["No scores yet."]
    except (OSError, ValueError, RecursionError) as error:
        print(f"Could not load the leaderboard: {error}", file=sys.stderr)
        rows = ["Could not load scores."]

    options = ["Start", "Options", "Leaderboard"]
    cursor = 0
    while True:
        cursor = run_menu(WINDOW_TITLE, options, cursor)
        if cursor == 0:
            return
        elif cursor == 1:
            options_screen()
        else:
            leaderboard_screen(rows)


def save_screenshot():
    """Save the current screen and return whether it succeeded."""
    # The timestamp gives each screenshot a unique, sortable name.
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    filename = SCREENSHOT_DIR / f"screenshot-{timestamp}.png"
    try:
        SCREENSHOT_DIR.mkdir(exist_ok=True)
        pygame.image.save(arena, filename)
    except (pygame.error, OSError) as error:
        print(f"Could not save screenshot: {error}", file=sys.stderr)
        return False
    return True


def show_config_warning(title, detail):
    """Show a warning box for a few seconds without pausing the game."""
    global config_warning, config_warning_until

    config_warning = (title, detail)
    config_warning_until = pygame.time.get_ticks() + NOTICE_DURATION_MS


def draw_config_warning(top=HEIGHT // 5):
    """Draw the active warning, if any, styled like the screenshot notice.

    Return a list of (area, previous contents) pairs, so the caller can
    restore what the warning covered.
    """
    covered = []
    if pygame.time.get_ticks() >= config_warning_until:
        return covered

    for line in config_warning:
        label = SMALL_FONT.render(line, True, SCORE_COLOR, ARENA_COLOR)
        rect = label.get_rect(midtop=(WIDTH // 2, top)).clip(arena.get_rect())
        covered.append((rect, arena.subsurface(rect).copy()))
        arena.blit(label, label.get_rect(midtop=(WIDTH // 2, top)))
        top += label.get_height()

    return covered


def save_config():
    """Write the current options atomically. Raise OSError on failure."""
    # The temporary file must be in the same directory as the target,
    # so that os.replace() can swap them atomically.
    temp_path = CONFIG_PATH.with_name(f"{CONFIG_PATH.name}.{os.getpid()}.tmp")
    try:
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump({"difficulty": difficulty_index}, file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, CONFIG_PATH)
    finally:
        # After a successful replace there is nothing left to remove.
        try:
            temp_path.unlink()
        except OSError:
            pass


def load_config():
    """Load the stored options, creating the file on a fresh launch."""
    global difficulty_index

    difficulty_index = DEFAULT_DIFFICULTY
    fallback = f"Using {DIFFICULTIES[DEFAULT_DIFFICULTY][0]}"

    try:
        with open(CONFIG_PATH, encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        try:
            save_config()
        except OSError as error:
            show_config_warning(
                "Could not create config.json", error.strerror
            )
        return
    except OSError as error:
        show_config_warning(
            "Could not read config.json", error.strerror
        )
        return
    except (ValueError, RecursionError):
        # Invalid JSON, invalid UTF-8 or absurdly nested data.
        show_config_warning("config.json is corrupted", fallback)
        return

    value = data.get("difficulty") if isinstance(data, dict) else None

    # type() rather than isinstance(), because bool is a subclass of int.
    if type(value) is int and 0 <= value < len(DIFFICULTIES):
        difficulty_index = value
    else:
        show_config_warning("Invalid value in config.json", fallback)


def load_scores():
    """Load the ten best match scores, highest first."""
    try:
        with LEADERBOARD_PATH.open(encoding="utf-8") as file:
            scores = json.load(file)
    except FileNotFoundError:
        return []

    if not isinstance(scores, list) or not all(
        type(score) is int and score >= 0 for score in scores
    ):
        raise ValueError("Invalid scores in leaderboard.json")
    return sorted(scores, reverse=True)[:LEADERBOARD_LIMIT]


def record_score(score):
    """Record one finished match and return the updated top ten."""
    if type(score) is not int or score < 0:
        raise ValueError("Expected a non-negative integer score")

    previous = load_scores()
    if score == 0:
        return previous
    updated = sorted([*previous, score], reverse=True)[:LEADERBOARD_LIMIT]
    if updated == previous:
        return previous

    temp_path = LEADERBOARD_PATH.with_suffix(f".json.{os.getpid()}.tmp")
    try:
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(updated, file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, LEADERBOARD_PATH)
    finally:
        temp_path.unlink(missing_ok=True)
    return updated


def save_match_score(score):
    """Try to save a finished match without interrupting the game."""
    try:
        record_score(score)
    except (OSError, ValueError, RecursionError) as error:
        print(f"Could not save the match score: {error}", file=sys.stderr)


def draw_final_score(final_score):
    """Draw the final score above the Game Over title."""
    final_score_text = SMALL_FONT.render(
        f"Final score: {final_score}", True, SCORE_COLOR, ARENA_COLOR
    )
    final_score_rect = final_score_text.get_rect(
        center=(WIDTH / 2, HEIGHT / 3)
    )
    arena.blit(final_score_text, final_score_rect)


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


def draw_games_played(count):
    """Draw how many games have finished in this session."""
    games_played_text = SMALL_FONT.render(
        f"Games played: {count}", True, SCORE_COLOR
    )
    games_played_rect = games_played_text.get_rect(
        center=(WIDTH / 2, HEIGHT / 5)
    )
    arena.blit(games_played_text, games_played_rect)


# Load all sound effects files as pygame pygame.mixer.Sound objects
# Returns a dictionary of lists of Sound objects
def load_sounds():
    if(pygame.mixer.get_init()):
        apple1 = pygame.mixer.Sound(str(APPLE_SOUND_1_PATH))
        apple2 = pygame.mixer.Sound(str(APPLE_SOUND_2_PATH))
        apple3 = pygame.mixer.Sound(str(APPLE_SOUND_3_PATH))
        apple4 = pygame.mixer.Sound(str(APPLE_SOUND_4_PATH))
        loaded = {"apple": [apple1, apple2, apple3, apple4]}

        # The game works without the game-over sound, so a missing or
        # unreadable file is not fatal: the key is simply left out and
        # play_sound() ignores it.
        try:
            game_over = pygame.mixer.Sound(str(GAME_OVER_SOUND_PATH))
            loaded["game_over"] = [game_over]
        except (FileNotFoundError, pygame.error) as error:
            print(f"Could not load game-over sound: {error}", file=sys.stderr)

        return loaded

    return {}


# Play a sound from the global dictionary of sounds
def play_sound(key, index=-1):
    global sounds

    if key in sounds:
        sound_list = sounds[key]
        n_sounds = len(sound_list)

        # Play a random sound from the list and return its index
        if index < 0:
            i = random.randint(0, n_sounds-1)
            sound_list[i].play()
            return i

        # Play the specified sound, if it exists, and returns list size
        else:
            if n_sounds > index:
                sound_list[index].play()
            return n_sounds
    else:
        return -1


# Stop every sound of a key in the global dictionary of sounds
def stop_sound(key):
    global sounds

    for sound in sounds.get(key, []):
        sound.stop()


def draw_score(score):
    """Draw the current score at the top of the arena."""
    score_surface = BIG_FONT.render(f"{score}", True, SCORE_COLOR)
    score_rect = score_surface.get_rect(
        center=(WIDTH / 2, HEIGHT / 20 + HEIGHT / 30)
    )
    arena.blit(score_surface, score_rect)

def draw_high_score(high_score):
    """Draw the session high score in the lower left corner."""
    high_score_surface = SMALL_FONT.render(f"HIGH SCORE {high_score}", True, HIGH_SCORE_COLOR)
    high_score_rect = high_score_surface.get_rect(
        bottomleft=(WIDTH / 32, HEIGHT * 0.97)
    )
    arena.blit(high_score_surface, high_score_rect)

def draw_coins(coins):
    """Draw the session coin count in the upper right corner."""
    coins_surface = SMALL_FONT.render(f"COINS {coins}", True, COIN_COLOR)
    coins_rect = coins_surface.get_rect(
        topright=(WIDTH - WIDTH / 32, HEIGHT * 0.03)
    )
    arena.blit(coins_surface, coins_rect)


def get_rainbow_colors(offset=0):
    """Return an animated (head, tail) rainbow color pair."""
    hue = (pygame.time.get_ticks() / 8 + offset) % 360
    tail = pygame.Color(0)
    tail.hsva = (hue, 90, 100, 100)
    head = pygame.Color(0)
    head.hsva = (hue, 90, 75, 100)
    return head, tail


def generate_random_skin():
    """Generate a random visible hex color pair or the rare rainbow skin."""
    if random.random() < RAINBOW_CHANCE:
        return "rainbow", "rainbow"

    r = random.randint(60, 255)
    g = random.randint(60, 255)
    b = random.randint(60, 255)
    tail = f"#{r:02x}{g:02x}{b:02x}"
    head = f"#{max(0, r - 45):02x}{max(0, g - 45):02x}{max(0, b - 45):02x}"
    return head, tail


def roll_skin():
    """Start a simple color-cycling roulette to roll a random skin."""
    global coins, pause_message, roulette_skins, roulette_step, roulette_next_ms

    if roulette_skins:
        return

    if coins < SKIN_ROLL_COST:
        pause_message = f"Need {SKIN_ROLL_COST} coins!"
        return

    coins -= SKIN_ROLL_COST
    roulette_skins = [generate_random_skin() for _ in range(ROULETTE_STEPS)]
    roulette_step = 0
    roulette_next_ms = pygame.time.get_ticks()
    pause_message = ""


def finish_roulette_if_spinning():
    """Apply the final rolled skin immediately if the pause menu closes."""
    global head_color, tail_color, roulette_skins

    if roulette_skins:
        head_color, tail_color = roulette_skins[-1]
        roulette_skins = []


def update_roulette():
    """Step through rolled colors with a slowing delay."""
    global head_color, tail_color, pause_message, roulette_skins, roulette_step, roulette_next_ms

    if not roulette_skins:
        return

    now = pygame.time.get_ticks()
    if now < roulette_next_ms:
        return

    head_color, tail_color = roulette_skins[roulette_step]
    roulette_step += 1

    if roulette_step >= len(roulette_skins):
        roulette_skins = []
        skin_name = "RAINBOW" if tail_color == "rainbow" else tail_color.upper()
        pause_message = f"New skin: {skin_name}"
    else:
        roulette_next_ms = now + 40 + roulette_step * 12


def draw_pause_menu():
    """Draw a minimal pause overlay with the skin roulette."""
    update_roulette()

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    arena.blit(overlay, (0, 0))

    title = BIG_FONT.render("PAUSED", True, SCORE_COLOR)
    arena.blit(title, title.get_rect(center=(WIDTH / 2, HEIGHT * 0.22)))

    coin_label = SMALL_FONT.render(f"Coins: {coins}", True, COIN_COLOR)
    arena.blit(coin_label, coin_label.get_rect(center=(WIDTH / 2, HEIGHT * 0.34)))

    preview_rect = pygame.Rect(WIDTH // 2 - 24, int(HEIGHT * 0.41), 48, 48)
    if tail_color == "rainbow":
        pygame.draw.rect(arena, get_rainbow_colors()[1], preview_rect)
    else:
        pygame.draw.rect(arena, tail_color, preview_rect)
    pygame.draw.rect(arena, SCORE_COLOR, preview_rect, 2)

    skin_name = "RAINBOW" if tail_color == "rainbow" else tail_color.upper()
    skin_label = SMALL_FONT.render(skin_name, True, SCORE_COLOR)
    arena.blit(skin_label, skin_label.get_rect(center=(WIDTH / 2, HEIGHT * 0.52)))

    roll_text = "Rolling..." if roulette_skins else f"[SPACE] Roll Skin ({SKIN_ROLL_COST} coins)"
    roll_color = COIN_COLOR if coins >= SKIN_ROLL_COST or roulette_skins else MESSAGE_COLOR
    roll_label = SMALL_FONT.render(roll_text, True, roll_color)
    arena.blit(roll_label, roll_label.get_rect(center=(WIDTH / 2, HEIGHT * 0.61)))

    if pause_message:
        msg_color = COIN_COLOR if pause_message.startswith("New skin") else "#ff6b6b"
        msg = SMALL_FONT.render(pause_message, True, msg_color)
        arena.blit(msg, msg.get_rect(center=(WIDTH / 2, HEIGHT * 0.70)))

    controls = SMALL_FONT.render(
        "P: Resume  |  TAB: Menu  |  Q: Quit", True, MESSAGE_COLOR
    )
    arena.blit(controls, controls.get_rect(center=(WIDTH / 2, HEIGHT * 0.82)))


def draw_direction(snake):
    """Draw the snake's current movement direction in the lower right corner."""
    direction_map = {
        (0, -1): "UP",
        (0, 1): "DOWN",
        (-1, 0): "LEFT",
        (1, 0): "RIGHT",
    }
    direction_text = direction_map.get((snake.xmov, snake.ymov), "")
    direction_surface = SMALL_FONT.render(
        f"{direction_text}", True, HIGH_SCORE_COLOR
    )
    direction_rect = direction_surface.get_rect(
        bottomright=(WIDTH - WIDTH / 32, HEIGHT * 0.97)
    )
    arena.blit(direction_surface, direction_rect)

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
        self.palette_index = 0
        self.curr_apple_sound = -1

    def cycle_color(self):
        """Select the next palette, wrapping back to green."""
        self.palette_index = (self.palette_index + 1) % len(SNAKE_PALETTES)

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

    def get_apple(self):
        """Update snake internal state and play a sound in a rotating manner"""
        self.got_apple = True
        n_apple_sounds = play_sound("apple", self.curr_apple_sound)
        self.curr_apple_sound = (self.curr_apple_sound + 1) % n_apple_sounds


    def update(self):
        """Check collisions, restart if needed, and move the snake."""
        global apple, show_grid, games_played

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
            # Count this finished game and show the total on the Game Over screen.
            games_played += 1
            draw_games_played(games_played)
            # Play the game-over sound once. It keeps playing while the
            # prompt below waits for a key, and is not triggered again.
            play_sound("game_over")
            
            # An apple collected on the previous step may not have grown the tail yet.
            final_score = len(self.tail) + int(self.got_apple)
            save_match_score(final_score)
            draw_final_score(final_score)
            
            key = center_prompt(
                    "Game Over", "Press to restart", "Press TAB for menu"
            )

            # The player left the Game Over screen: cut the sound at once.
            stop_sound("game_over")
            show_grid = True

            # Choose a new random position and direction.
            self.x = random.randrange(2 * GRID_SIZE, WIDTH - 2 * GRID_SIZE, GRID_SIZE)
            self.y = random.randrange(2 * GRID_SIZE, HEIGHT - 2 * GRID_SIZE, GRID_SIZE)
            self.head = pygame.Rect(self.x, self.y, GRID_SIZE, GRID_SIZE)
            self.tail = []
            self._set_random_direction()
            self.alive = True
            self.got_apple = False

            apples = create_apples(self, apple_count)

            # TAB goes back to the Title Screen, where the difficulty can
            # be changed. Any other key restarts right away.
            if key == pygame.K_TAB:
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


def choose_apple_position(snake):
    """Return a random free cell for a new apple, or None if none is left.

    A free cell is a grid cell inside the arena that is not occupied by
    the snake's head or tail. It is returned as the (x, y) coordinates of
    its top-left corner.
    """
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

    if not available_cells:
        return None
    return random.choice(available_cells)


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
        self.remaining_seconds = APPLE_LIFETIME_SECONDS
        if available_cells:
            x, y = random.choice(available_cells)
        position = choose_apple_position(snake)
        if position is not None:
            x, y = position
            self.rect = pygame.Rect(x, y, GRID_SIZE, GRID_SIZE)

    def update(self, elapsed_seconds=10.0):
        """Count down the apple's remaining lifetime."""
        if self.rect is None:
            return False

        self.remaining_seconds = max(
            0, self.remaining_seconds - elapsed_seconds
        )
        return self.remaining_seconds == 0

    def draw(self):
        """Draw the apple and its remaining lifetime."""
        if self.rect is not None:
            pygame.draw.rect(arena, APPLE_COLOR, self.rect)
            timer = APPLE_TIMER_FONT.render(
                f"{math.ceil(self.remaining_seconds)}s", True, SCORE_COLOR
            )
            timer_rect = timer.get_rect(center=self.rect.center)
            arena.blit(timer, timer_rect)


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
# Set up the pause label, create the objects, and wait for the player
# to start. The main loop below will reuse these objects.
pause_label = SMALL_FONT.render("Paused", True, SCORE_COLOR, ARENA_COLOR)
pause_rect = pause_label.get_rect(center=(WIDTH // 2, HEIGHT // 2))
screenshot_label = SMALL_FONT.render(
    "Screenshot saved", True, SCORE_COLOR, ARENA_COLOR
)
screenshot_rect = screenshot_label.get_rect(midtop=(WIDTH // 2, HEIGHT // 5))
screenshot_notice_until = 0


def start_game():
    global game_on

    # Necessary for the game restart during a pause
    game_on = True
    arena.fill(ARENA_COLOR)
    draw_grid()

    snake = Snake()
    apple = Apple(snake)

    center_prompt(WINDOW_TITLE, "Press to start")

    return snake, apple

snake, apple = start_game()
previous_frame_time = pygame.time.get_ticks()
draw_grid()
sounds = load_sounds()
snake = Snake()

center_prompt(WINDOW_TITLE, "Press to start | O: options", show_options=True)
apples = create_apples(snake, apple_count)
apple = Apple(snake)
high_score = 0
coins = 0
pause_message = ""
roulette_skins = []
roulette_step = 0
roulette_next_ms = 0

load_config()
title_screen()


# Main game loop.
# Each iteration reads input, advances the game (unless paused), draws
# the screen, and limits the pace. Keeping these steps visible makes it
# easier to understand how keyboard actions affect what appears on screen.

while True:
    # Handle input and window events first, so keys can affect this turn.
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            quit_game()

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                quit_game()
            elif event.key == pygame.K_p:
                finish_roulette_if_spinning()
                game_on = not game_on
            elif event.key == pygame.K_r:
                snake, apple = start_game()
                pause_message = ""
            elif event.key == pygame.K_SPACE and not game_on:
                roll_skin()
            elif event.key == pygame.K_F12:
                if save_screenshot():
                    screenshot_notice_until = (
                        pygame.time.get_ticks() + NOTICE_DURATION_MS
                    )
                else:
                    screenshot_notice_until = 0
            elif event.key == pygame.K_TAB:
                # Abandon the current game and go back to the Title
                # Screen (works while paused too). The difficulty chosen
                # in Options is applied to the new game.
                finish_roulette_if_spinning()
                pause_message = ""
                game_on = True
                snake = Snake()
                apple = Apple(snake)
                title_screen()
                # Drop events queued for the old game.
                break
            
            # Ignore movement keys while paused.
            elif not game_on:
                continue
            elif event.key == pygame.K_c:
                snake.cycle_color()
            elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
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

    # Limit elapsed time to one normal frame so time spent waiting on a
    # start or game-over prompt does not instantly expire a new apple.
    current_frame_time = pygame.time.get_ticks()
    elapsed_seconds = min(
        (current_frame_time - previous_frame_time) / 1000,
        1 / GAME_SPEED,
    )
    previous_frame_time = current_frame_time

    # While paused, do not advance the snake, apple timer, or arena.
    # The existing objects are still displayed below.
    if game_on:
        snake.update()
        if apple.update(elapsed_seconds):
            apple = Apple(snake)
        arena.fill(ARENA_COLOR)
        draw_grid()
        apple.draw()

    arena.fill(ARENA_COLOR)
    if show_grid:
        draw_grid()
        for apple in apples:
            apple.draw()
    apple.update()

    # Draw tail segments first and the head last, so the head is visible.
    head_color, tail_color = SNAKE_PALETTES[snake.palette_index]
    for square in snake.tail:
        pygame.draw.rect(arena, tail_color, square)

    pygame.draw.rect(arena, head_color, snake.head)

    # The tail length represents the number of apples collected.
    draw_score(len(snake.tail))

    # Compare the current score and the session high score and draw it in the lower left corner
    high_score = max(high_score, len(snake.tail))
    draw_high_score(high_score)
    draw_coins(coins)
    draw_direction(snake)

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
    # A sound is played as well
    if apple.rect is not None and snake.head.colliderect(apple.rect):
        snake.get_apple()
        coins += 1
        apple = Apple(snake)
        if apple.rect is None:
            save_match_score(len(snake.tail) + 1)
            center_prompt("You Win!", "Press to restart")
            show_grid = True
            snake = Snake()
            apple = Apple(snake)

    if not game_on:
        draw_pause_menu()

    under_screenshot_label = None
    if pygame.time.get_ticks() < screenshot_notice_until:
        under_screenshot_label = arena.subsurface(screenshot_rect).copy()
        arena.blit(screenshot_label, screenshot_rect)

    # Stay below the screenshot notice if both are visible.
    under_warning = draw_config_warning(
        screenshot_rect.bottom if under_screenshot_label
        else screenshot_rect.top
    )

    pygame.display.update()
    for rect, covered in under_warning:
        arena.blit(covered, rect)
    if under_screenshot_label is not None:
        # Keep the notice out of subsequent screenshots and prompt screens.
        arena.blit(under_screenshot_label, screenshot_rect)

    # The selected difficulty controls both drawing and movement during play,
    # while the pause menu runs at 60 FPS for smooth roulette animation.
    clock.tick(DIFFICULTIES[difficulty_index][1] if game_on else 60)
