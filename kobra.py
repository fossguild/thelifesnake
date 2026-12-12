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
POISON_COLOR = "#800080"
POISON_BLINK_COLOR = "#c050c0"
APPLE_COLOR = "#aa0000"
APPLE_BLINK_COLOR = "#ff6040"
ARENA_COLOR = "#202020"
GRID_COLOR = "#3c3c3b"
SCORE_COLOR = "#ffffff"
HIGH_SCORE_COLOR = "#808080"
COIN_COLOR = "#ffd700"
NEW_RECORD_COLOR = "#ffd700"  # Gold, to stand out on the Game Over screen.
MESSAGE_COLOR = "#808080"
SELECTED_COLOR = "#00ff00"  # Marks the chosen difficulty in the menus.

WINDOW_TITLE = "KobraPy"
GAME_SPEED = 7  # Game-loop iterations per second.
POISON_CLEARANCE = 3  # Grid steps from the head when spawning.
APPLE_LIFETIME_SECONDS = 10  # Time before an uneaten apple is replaced.
APPLE_WARNING_SECONDS = 3
APPLE_BLINK_INTERVAL = 0.4  # Seconds between color changes.
SPEED_INCREMENT_PER_APPLE = 0.05
MIN_GAME_SPEED = 1
MAX_GAME_SPEED = 30
SPEED_BOOST_FACTOR = 2.0
BOOST_MAX_SPEED = MAX_GAME_SPEED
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
CONTROLS = (
    "Arrows/WASD/keypad: Move",
    "Shift (hold): Boost",
    "P: Pause menu",
    "R: Restart",
    "TAB: Main menu",
    "G: Grid",
    "V: Toggle HUD",
    "C: Color",
    "Space (paused): Roll skin",
    "F12: Screenshot",
    "Q or Escape: Quit",
)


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
    APPLE_TIMER_FONT = pygame.font.Font(FONT_PATH, GRID_SIZE // 3)
    HINT_FONT = pygame.font.Font(FONT_PATH, WIDTH // 64)
except (FileNotFoundError, pygame.error):
    BIG_FONT = pygame.font.Font(None, int(WIDTH / 8))
    SMALL_FONT = pygame.font.Font(None, int(WIDTH / 20))
    APPLE_TIMER_FONT = pygame.font.Font(None, GRID_SIZE // 3)
    HINT_FONT = pygame.font.Font(None, WIDTH // 64)

pygame.display.set_caption(WINDOW_TITLE)

game_on = True
game_speed = GAME_SPEED
apple_count = 1
show_grid = True
show_hud = True
wrap_enabled = False  # Wrap around the arena edges instead of dying.
poison_enabled = False
speed_progression_enabled = False
games_played = 0
difficulty_index = DEFAULT_DIFFICULTY
prevent_immediate_reversals = False
config_warning = ()
config_warning_until = 0
high_score = 0
high_score_before_game = 0  # Session record when the current game started.
coins = 0
head_color, tail_color = SNAKE_PALETTES[0]
selected_palette_index = 0
pause_message = ""
roulette_skins = []
roulette_step = 0
roulette_next_ms = 0
sounds = {}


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
    global screenshot_notice_until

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

    # Modifier-only key presses should not start or restart the game. The same
    # prompt is used when a new game starts and when a game ends.
    ignored_keys = (
        pygame.K_LSHIFT,
        pygame.K_RSHIFT,
        pygame.K_LCTRL,
        pygame.K_RCTRL,
        pygame.K_LALT,
        pygame.K_RALT,
        pygame.K_LGUI,
        pygame.K_RGUI,
        pygame.K_MODE,
        pygame.K_MENU,
    )

    # Pause here until the player presses an actionable key. The window-close
    # event must also work while we are waiting.
    while (event := pygame.event.wait()):
        if event.type == pygame.QUIT:
            quit_game()
        if event.type != pygame.KEYDOWN:
            continue
        if event.key in ignored_keys:
            continue
        if event.key in (pygame.K_q, pygame.K_ESCAPE):
            quit_game()
        if event.key == pygame.K_F12:
            if save_screenshot():
                screenshot_notice_until = (
                    pygame.time.get_ticks() + NOTICE_DURATION_MS
                )
            else:
                screenshot_notice_until = 0
            continue
        if show_options and event.key == pygame.K_o:
            configuration_panel()
            return
        return event.key


def draw_menu(title, options, cursor, chosen=None):
    """Draw a menu screen and return option bounding rectangles.

    The option under the cursor is shown between "> <" markers. The
    option whose index is `chosen` is shown in SELECTED_COLOR.
    """
    arena.fill(ARENA_COLOR)

    title_surface = BIG_FONT.render(title, True, MESSAGE_COLOR)
    arena.blit(title_surface, title_surface.get_rect(center=(WIDTH / 2, HEIGHT / 4)))

    rects = []
    spacing = min(HEIGHT // 10, (HEIGHT // 2) // len(options))
    for index, label in enumerate(options):
        if index == chosen:
            color = SELECTED_COLOR
        elif index == cursor:
            color = SCORE_COLOR
        else:
            color = MESSAGE_COLOR

        text = f"> {label} <" if index == cursor else label
        surface = SMALL_FONT.render(text, True, color)
        if surface.get_width() > WIDTH:
            surface = pygame.transform.smoothscale_by(
                surface, (WIDTH - 20) / surface.get_width()
            )
        rect = surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + index * spacing))
        arena.blit(surface, rect)
        rects.append(rect)

    # The whole menu is redrawn each time, so nothing needs restoring.
    # Menus use a higher position, so the warning does not hide the title.
    draw_config_warning(HEIGHT // 20)
    pygame.display.update()
    return rects


def run_menu(title, options, cursor=0, chosen=None):
    """Show a menu and return the index of the chosen option.

    Navigate with W/S, Up/Down arrows, or the mouse. Q (or Esc) quits.
    """
    rects = draw_menu(title, options, cursor, chosen)

    while True:
        # Wake up regularly, even without input, so warnings can expire.
        event = pygame.event.wait(100)

        if event.type == pygame.QUIT:
            quit_game()

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                quit_game()
            elif event.key == pygame.K_o:
                configuration_panel()
            elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_KP8):
                cursor = (cursor - 1) % len(options)
            elif event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_KP2):
                cursor = (cursor + 1) % len(options)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return cursor
        elif event.type == pygame.MOUSEMOTION:
            for index, rect in enumerate(rects):
                if rect.collidepoint(event.pos):
                    cursor = index
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, rect in enumerate(rects):
                if rect.collidepoint(event.pos):
                    return index

        # Redraw after any event, so the screen also recovers from
        # being covered by another window.
        rects = draw_menu(title, options, cursor, chosen)


def options_screen():
    """Let the player choose the difficulty and toggle gameplay options."""
    global difficulty_index, game_speed, prevent_immediate_reversals
    global poison_enabled, speed_progression_enabled

    cursor = difficulty_index
    reversal_index = len(DIFFICULTIES)
    poison_index = reversal_index + 1
    speed_prog_index = poison_index + 1
    back_index = speed_prog_index + 1

    while True:
        labels = [label for label, _ in DIFFICULTIES]
        labels.append(
            f"Prevent immediate reversals: "
            f"{'On' if prevent_immediate_reversals else 'Off'}"
        )
        labels.append(f"Poisoned apples: {'On' if poison_enabled else 'Off'}")
        labels.append(f"Speed progression: {'On' if speed_progression_enabled else 'Off'}")
        labels.append("Back")

        choice = run_menu("Options", labels, cursor, difficulty_index)

        if choice == back_index:
            return

        if choice == reversal_index:
            prevent_immediate_reversals = not prevent_immediate_reversals
        elif choice == poison_index:
            poison_enabled = not poison_enabled
        elif choice == speed_prog_index:
            speed_progression_enabled = not speed_progression_enabled
        else:
            difficulty_index = choice
            game_speed = DIFFICULTIES[difficulty_index][1]

        cursor = choice

        try:
            save_config()
        except OSError as error:
            show_config_warning("Could not update config.json", str(error))


def list_screen(heading, rows):
    """Show a list of rows until the player goes back."""
    while True:
        arena.fill(ARENA_COLOR)

        title = SMALL_FONT.render(heading, True, SCORE_COLOR)
        arena.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 10)))

        for index, text in enumerate(rows):
            line = SMALL_FONT.render(text, True, SCORE_COLOR)
            # Shrink long rows so they fit in the window.
            if line.get_width() > WIDTH - 20:
                line = pygame.transform.smoothscale_by(
                    line, (WIDTH - 20) / line.get_width()
                )
            y = HEIGHT // 5 + index * HEIGHT // 16
            arena.blit(line, line.get_rect(center=(WIDTH // 2, y)))

        back = SMALL_FONT.render("> Back <", True, SCORE_COLOR)
        back_rect = back.get_rect(center=(WIDTH // 2, 9 * HEIGHT // 10))
        arena.blit(back, back_rect)
        pygame.display.update()

        event = pygame.event.wait()
        if event.type == pygame.QUIT:
            quit_game()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                quit_game()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if back_rect.collidepoint(event.pos):
                return


def title_screen():
    """Show the title screen. Return when the player selects Start."""
    try:
        scores = load_scores()
        rows = [
            f"{rank}.  {score}  {mode}".rstrip()
            for rank, (score, mode) in enumerate(scores, start=1)
        ]
        if not rows:
            rows = ["No scores yet."]
    except (OSError, ValueError, RecursionError) as error:
        print(f"Could not load the leaderboard: {error}", file=sys.stderr)
        rows = ["Could not load scores."]

    options = ["Start", "Options", "Controls", "Leaderboard"]
    cursor = 0
    while True:
        cursor = run_menu(WINDOW_TITLE, options, cursor)
        if cursor == 0:
            return
        elif cursor == 1:
            options_screen()
        elif cursor == 2:
            list_screen("Controls", CONTROLS)
        else:
            list_screen("Leaderboard", rows)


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
    data = {
        "difficulty": difficulty_index,
        "game_speed": game_speed,
        "apple_count": apple_count,
        "wrap": wrap_enabled,
        "poisoned_apples": poison_enabled,
        "prevent_immediate_reversals": prevent_immediate_reversals,
        "speed_progression": speed_progression_enabled,
    }
    # The temporary file must be in the same directory as the target,
    # so that os.replace() can swap them atomically.
    temp_path = CONFIG_PATH.with_name(f"{CONFIG_PATH.name}.{os.getpid()}.tmp")
    try:
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file)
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
    global apple_count, difficulty_index, game_speed, wrap_enabled
    global poison_enabled, prevent_immediate_reversals, speed_progression_enabled

    difficulty_index = DEFAULT_DIFFICULTY
    game_speed = DIFFICULTIES[DEFAULT_DIFFICULTY][1]
    apple_count = 1
    wrap_enabled = False
    poison_enabled = False
    speed_progression_enabled = False
    prevent_immediate_reversals = False
    fallback = f"Using {DIFFICULTIES[DEFAULT_DIFFICULTY][0]} difficulty"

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

    if not isinstance(data, dict):
        show_config_warning("Invalid config.json format", fallback)
        return

    # type() rather than isinstance(), because bool is a subclass of int.
    saved_difficulty = data.get("difficulty")
    if type(saved_difficulty) is int and 0 <= saved_difficulty < len(DIFFICULTIES):
        difficulty_index = saved_difficulty
        game_speed = DIFFICULTIES[difficulty_index][1]
    elif "difficulty" in data:
        show_config_warning("Invalid difficulty in config.json", fallback)

    saved_speed = data.get("game_speed")
    if type(saved_speed) is int and MIN_GAME_SPEED <= saved_speed <= MAX_GAME_SPEED:
        game_speed = saved_speed
    elif "game_speed" in data:
        show_config_warning("Invalid game speed in config.json", fallback)

    saved_apple_count = data.get("apple_count")
    if type(saved_apple_count) is int and 1 <= saved_apple_count <= MAX_APPLE_COUNT:
        apple_count = saved_apple_count
    elif "apple_count" in data:
        show_config_warning("Invalid apple count in config.json", fallback)

    saved_wrap = data.get("wrap")
    if type(saved_wrap) is bool:
        wrap_enabled = saved_wrap
    elif "wrap" in data:
        show_config_warning("Invalid wrap option in config.json", "Edge wrap disabled")
    saved_reversals = data.get("prevent_immediate_reversals")
    if type(saved_reversals) is bool:
        prevent_immediate_reversals = saved_reversals
    elif "prevent_immediate_reversals" in data:
        show_config_warning(
            "Invalid reversal protection in config.json",
            "Reversal protection disabled",
        )

    saved_poison = data.get("poisoned_apples", False)
    if type(saved_poison) is bool:
        poison_enabled = saved_poison
    else:
        show_config_warning("Invalid poison option", "Poisoned apples disabled")

    saved_speed_progression = data.get("speed_progression", False)
    if type(saved_speed_progression) is bool:
        speed_progression_enabled = saved_speed_progression
    else:
        show_config_warning(
            "Invalid speed progression option",
            "Speed progression disabled",
        )


def load_scores():
    """Load the ten best matches as (score, mode) pairs, highest first."""
    try:
        with LEADERBOARD_PATH.open(encoding="utf-8") as file:
            entries = json.load(file)
    except FileNotFoundError:
        return []

    if not isinstance(entries, list):
        raise ValueError("Invalid scores in leaderboard.json")

    scores = []
    for entry in entries:
        # Older files store only the number, so their mode is unknown.
        if type(entry) is int:
            entry = {"score": entry}
        if not isinstance(entry, dict):
            raise ValueError("Invalid scores in leaderboard.json")
        score, mode = entry.get("score"), entry.get("mode", "")
        if type(score) is not int or score < 0 or not isinstance(mode, str):
            raise ValueError("Invalid scores in leaderboard.json")
        scores.append((score, mode))

    scores.sort(key=lambda item: item[0], reverse=True)
    return scores[:LEADERBOARD_LIMIT]


def mode_label():
    """Describe the gameplay options of the current match."""
    names = {speed: name for name, speed in DIFFICULTIES}
    parts = [names.get(game_speed, f"Speed {game_speed}")]
    if apple_count > 1:
        parts.append(f"{apple_count} apples")
    if wrap_enabled:
        parts.append("Wrap")
    if poison_enabled:
        parts.append("Poison")
    if prevent_immediate_reversals:
        parts.append("No reverse")
    return ", ".join(parts)


def record_score(score):
    """Record one finished match and return the updated top ten."""
    if type(score) is not int or score < 0:
        raise ValueError("Expected a non-negative integer score")

    previous = load_scores()
    if score == 0:
        return previous
    updated = sorted(
        [*previous, (score, mode_label())],
        key=lambda item: item[0],
        reverse=True,
    )[:LEADERBOARD_LIMIT]
    if updated == previous:
        return previous

    temp_path = LEADERBOARD_PATH.with_suffix(f".json.{os.getpid()}.tmp")
    try:
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(
                [{"score": value, "mode": mode} for value, mode in updated],
                file,
            )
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


def draw_new_record(final_score):
    """Announce a new session record below the final score."""
    if high_score_before_game == 0 or final_score <= high_score_before_game:
        return
    new_record_text = SMALL_FONT.render(
        "New record!", True, NEW_RECORD_COLOR, ARENA_COLOR
    )
    new_record_rect = new_record_text.get_rect(
        center=(WIDTH / 2, HEIGHT * 0.4)
    )
    arena.blit(new_record_text, new_record_rect)


def draw_grid():
    """Draw the arena grid."""
    for x in range(0, WIDTH, GRID_SIZE):
        for y in range(0, HEIGHT, GRID_SIZE):
            rect = pygame.Rect(x, y, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(arena, GRID_COLOR, rect, 1)

def boosted_speed(speed_snake):
    """Return the game speed, raised while Shift is held."""
    speed = speed_snake
    shift_held = pygame.key.get_mods() & pygame.KMOD_SHIFT

    if shift_held and pygame.key.get_focused():
        boosted = int(speed * SPEED_BOOST_FACTOR)
        speed = max(speed, min(boosted, BOOST_MAX_SPEED))
        
    return speed


def configuration_panel():
    """Let the player configure the game before starting a new game."""
    global apple_count, game_speed, wrap_enabled, poison_enabled

    def apply_option_change(option_index, change):
        global apple_count, game_speed, wrap_enabled

        if option_index == 0:
            game_speed = min(
                MAX_GAME_SPEED,
                max(MIN_GAME_SPEED, game_speed + change),
            )
        elif option_index == 1:
            apple_count = min(
                MAX_APPLE_COUNT,
                max(1, apple_count + change),
            )
        elif option_index == 2:
            wrap_enabled = not wrap_enabled

    selected_option = 0
    while True:
        arena.fill(ARENA_COLOR)
        draw_grid()

        title = BIG_FONT.render("Options", True, SCORE_COLOR)
        arena.blit(title, title.get_rect(center=(WIDTH / 2, HEIGHT / 4)))

        options = (
            f"Snake speed: {game_speed}",
            f"Apples at once: {apple_count}",
            f"Wrap at edges: {'On' if wrap_enabled else 'Off'}",
            f"Poisoned apples: {'On' if poison_enabled else 'Off'}",
        )

        option_rects = []
        for index, option in enumerate(options):
            prefix = "> " if index == selected_option else "  "
            color = SCORE_COLOR if index == selected_option else MESSAGE_COLOR
            text = SMALL_FONT.render(prefix + option, True, color)
            rect = text.get_rect(center=(WIDTH / 2, HEIGHT * 0.4 + index * 65))
            arena.blit(text, rect)
            option_rects.append(rect)

        instructions = (
            "Up/Down: select option",
            "Left/Right or Click: change value",
            "Enter or Click here: save options",
            "Q or Escape: quit",
        )
        start_rect = None
        for index, instruction in enumerate(instructions):
            text = SMALL_FONT.render(instruction, True, MESSAGE_COLOR)
            rect = text.get_rect(center=(WIDTH / 2, HEIGHT * 3 / 4 + index * 45))
            arena.blit(text, rect)
            if index == 2:
                start_rect = rect

        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()

            if event.type == pygame.MOUSEMOTION:
                for index, rect in enumerate(option_rects):
                    if rect.collidepoint(event.pos):
                        selected_option = index
                        break

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                if event.button == 1 and start_rect and start_rect.collidepoint(event.pos):
                    try:
                        save_config()
                    except OSError as error:
                        show_config_warning("Could not update config.json", str(error))
                    return

                for index, rect in enumerate(option_rects):
                    if rect.collidepoint(event.pos):
                        selected_option = index
                        change = 1 if event.button == 1 else -1
                        apply_option_change(index, change)
                        break

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_q, pygame.K_ESCAPE):
                    quit_game()
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    try:
                        save_config()
                    except OSError as error:
                        show_config_warning("Could not update config.json", str(error))
                    return
                if event.key == pygame.K_UP:
                    selected_option = (selected_option - 1) % len(options)
                elif event.key == pygame.K_DOWN:
                    selected_option = (selected_option + 1) % len(options)
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    change = -1 if event.key == pygame.K_LEFT else 1
                    apply_option_change(selected_option, change)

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
    if not pygame.mixer.get_init():
        return {}

    loaded = {}
    for key, paths in (
        ("apple", (
            APPLE_SOUND_1_PATH,
            APPLE_SOUND_2_PATH,
            APPLE_SOUND_3_PATH,
            APPLE_SOUND_4_PATH,
        )),
        ("game_over", (GAME_OVER_SOUND_PATH,)),
    ):
        for path in paths:
            try:
                loaded.setdefault(key, []).append(
                    pygame.mixer.Sound(str(path))
                )
            except (OSError, pygame.error) as error:
                print(f"Could not load sound {path}: {error}", file=sys.stderr)

    return loaded


# Play a sound from the global dictionary of sounds
def play_sound(key, index=-1):
    sound_list = sounds.get(key, [])
    if not sound_list:
        return -1

    if index < 0:
        index = random.randrange(len(sound_list))
        sound_list[index].play()
        return index

    if index < len(sound_list):
        sound_list[index].play()
    return len(sound_list)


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
    global head_color, selected_palette_index, tail_color, roulette_skins

    if roulette_skins:
        head_color, tail_color = roulette_skins[-1]
        selected_palette_index = _palette_index(head_color, tail_color)
        roulette_skins = []


def update_roulette():
    """Step through rolled colors with a slowing delay."""
    global head_color, pause_message, roulette_skins, roulette_step
    global roulette_next_ms, selected_palette_index, tail_color

    if not roulette_skins:
        return

    now = pygame.time.get_ticks()
    if now < roulette_next_ms:
        return

    head_color, tail_color = roulette_skins[roulette_step]
    selected_palette_index = _palette_index(head_color, tail_color)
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

    option = SMALL_FONT.render("> Controls (Enter) <", True, SCORE_COLOR)
    arena.blit(option, option.get_rect(center=(WIDTH / 2, HEIGHT * 0.76)))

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


def draw_menu_hint(snake, apples):
    hint = HINT_FONT.render('Press "P" to toggle the menu', True, HIGH_SCORE_COLOR)
    hint_rect = hint.get_rect(topleft=(WIDTH / 32, HEIGHT * 0.03))
    objects = [snake.head, *snake.tail]
    objects += [apple.rect for apple in apples if apple.rect is not None]
    if hint_rect.collidelist(objects) == -1:
        arena.blit(hint, hint_rect)


def _palette_index(head, tail):
    """Return a palette index for a built-in skin, or -1 for a custom skin."""
    try:
        return SNAKE_PALETTES.index((head, tail))
    except ValueError:
        return -1


# Game objects.
# A snake is made of a head and a list of tail segments.
class Snake:
    """Track the snake's segments, movement, and collisions."""

    def __init__(self):
        global head_color, selected_palette_index, tail_color, game_speed

        self.x = random.randrange(2 * GRID_SIZE, WIDTH - 2 * GRID_SIZE, GRID_SIZE)
        self.y = random.randrange(2 * GRID_SIZE, HEIGHT - 2 * GRID_SIZE, GRID_SIZE)

        self._set_random_direction()
        self.last_direction = (self.xmov, self.ymov)

        # Rect stores a segment's position and size. The tail is a list
        # of earlier head positions, with the newest segment first.
        self.head = pygame.Rect(self.x, self.y, GRID_SIZE, GRID_SIZE)
        self.tail = []
        self.alive = True
        self.got_apple = False
        self.curr_apple_sound = 0
        self.palette_index = selected_palette_index
        self.head_color, self.tail_color = head_color, tail_color
        self.palette_index = 0
        self.curr_apple_sound = -1
        self.speed = game_speed

    def cycle_color(self):
        """Select the next palette, wrapping back to green."""
        global head_color, selected_palette_index, tail_color

        if selected_palette_index < 0:
            selected_palette_index = 0
        else:
            selected_palette_index = (
                selected_palette_index + 1
            ) % len(SNAKE_PALETTES)
        self.palette_index = selected_palette_index
        self.head_color, self.tail_color = SNAKE_PALETTES[selected_palette_index]
        head_color, tail_color = self.head_color, self.tail_color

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

    def change_direction(self, xmov, ymov):
        """Ignore an immediate reversal when protection is enabled."""
        last_x, last_y = self.last_direction

        if (
            prevent_immediate_reversals
            and self.tail
            and xmov == -last_x
            and ymov == -last_y
        ):
            return

        self.xmov, self.ymov = xmov, ymov

    def increase_speed(self):
        self.speed = min(self.speed + SPEED_INCREMENT_PER_APPLE, MAX_GAME_SPEED)

    def get_apple(self):
        """Grow on the next move and play the next available apple sound."""
        self.got_apple = True
        if speed_progression_enabled:
            self.increase_speed()
        n_apple_sounds = play_sound("apple", self.curr_apple_sound)
        if n_apple_sounds > 0:
            self.curr_apple_sound = (self.curr_apple_sound + 1) % n_apple_sounds

    def update(self):
        """Advance one cell, marking the snake dead if the move collides."""
        if not self.alive:
            return False

        next_head = self.head.move(
            self.xmov * GRID_SIZE, self.ymov * GRID_SIZE
        )
        if not (0 <= next_head.x < WIDTH and 0 <= next_head.y < HEIGHT):
            if not wrap_enabled:
                self.alive = False
                return False
            # Wrap around: leave one edge and reappear at the opposite one.
            next_head.x %= WIDTH
            next_head.y %= HEIGHT

        # A direct reversal into the segment immediately behind the head is
        # treated as a collision, including when the snake has length one.
        if self.tail and next_head.colliderect(self.tail[0]):
            self.alive = False
            return False

        # The last segment vacates its cell on a normal move, but not when
        # the snake is growing after eating an apple.
        occupied_tail = self.tail if self.got_apple else self.tail[:-1]
        if any(next_head.colliderect(segment) for segment in occupied_tail):
            self.alive = False
            return False

        self.tail.insert(0, self.head.copy())
        if self.got_apple:
            self.got_apple = False
        elif self.tail:
            self.tail.pop()

        self.head = next_head
        self.x, self.y = self.head.topleft
        self.last_direction = (self.xmov, self.ymov)
        return True


def unsafe_poison_cells(snake):
    """Exclude nearby cells and the next few cells straight ahead."""
    x, y = snake.head.topleft
    offsets = [
        (dx, dy)
        for dx in range(1 - POISON_CLEARANCE, POISON_CLEARANCE)
        for dy in range(1 - POISON_CLEARANCE, POISON_CLEARANCE)
        if abs(dx) + abs(dy) < POISON_CLEARANCE
    ]
    # The closer cells straight ahead are already in the distance check.
    offsets.append((snake.xmov * POISON_CLEARANCE, snake.ymov * POISON_CLEARANCE))
    for dx, dy in offsets:
        px, py = x + dx * GRID_SIZE, y + dy * GRID_SIZE
        if wrap_enabled:
            px %= WIDTH
            py %= HEIGHT
        yield px, py


def choose_apple_position(snake, other_apples=(), *, poisoned=False):
    """Return a random free cell for a new apple, or None if none is left.

    A free cell is a grid cell inside the arena that is not occupied by
    the snake's head or tail. It is returned as the (x, y) coordinates of
    its top-left corner.
    """
    occupied_cells = {(snake.head.x, snake.head.y)}
    occupied_cells.update(
        (segment.x, segment.y) for segment in snake.tail
    )
    occupied_cells.update(
        (apple.rect.x, apple.rect.y)
        for apple in other_apples
        if apple.rect is not None
    )
    if poisoned:
        occupied_cells.update(unsafe_poison_cells(snake))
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

    def __init__(self, snake, other_apples=(), *, poisoned=False):
        self.poisoned = poisoned
        self.remaining_seconds = APPLE_LIFETIME_SECONDS
        position = choose_apple_position(snake, other_apples, poisoned=poisoned)
        if position is not None:
            x, y = position
            self.rect = pygame.Rect(x, y, GRID_SIZE, GRID_SIZE)
        else:
            self.rect = None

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
        if self.rect is None:
            return

        color = POISON_COLOR if self.poisoned else APPLE_COLOR
        # Use each apple's countdown so blinking freezes when paused.
        warning_elapsed = APPLE_WARNING_SECONDS - self.remaining_seconds
        if warning_elapsed >= 0:
            phase = int(warning_elapsed / APPLE_BLINK_INTERVAL)
            if phase % 2 == 0:
                color = POISON_BLINK_COLOR if self.poisoned else APPLE_BLINK_COLOR
        pygame.draw.rect(arena, color, self.rect)
        timer = APPLE_TIMER_FONT.render(
            f"{math.ceil(self.remaining_seconds)}s", True, SCORE_COLOR
        )
        if self.poisoned:
            mark = APPLE_TIMER_FONT.render("X", True, SCORE_COLOR)
            arena.blit(mark, mark.get_rect(midbottom=self.rect.center))
            timer_rect = timer.get_rect(midtop=self.rect.center)
        else:
            timer_rect = timer.get_rect(center=self.rect.center)
        arena.blit(timer, timer_rect)


def refill_apples(snake, apples, *, spawn_poison=True):
    """Prioritize regular apples, then add one hazard if space permits."""
    poison = next((a for a in apples if a.poisoned), None)
    regular_count = len(apples) if poison is None else len(apples) - 1
    for _ in range(regular_count, apple_count):
        apple = Apple(snake, apples)
        if apple.rect is None:
            if poison is not None:
                poison.poisoned = False
                poison.remaining_seconds = APPLE_LIFETIME_SECONDS
            return
        apples.append(apple)
    if spawn_poison and poison_enabled and poison is None:
        apple = Apple(snake, apples, poisoned=True)
        if apple.rect is not None:
            apples.append(apple)


screenshot_label = SMALL_FONT.render(
    "Screenshot saved", True, SCORE_COLOR, ARENA_COLOR
)
screenshot_rect = screenshot_label.get_rect(midtop=(WIDTH // 2, HEIGHT // 5))
screenshot_notice_until = 0


def start_game():
    """Create a fresh snake and the configured number of apples."""
    global game_on, high_score_before_game, pause_message, roulette_skins
    global show_grid, show_hud

    high_score_before_game = high_score
    game_on = True
    show_grid = True
    show_hud = True
    pause_message = ""
    roulette_skins = []
    snake = Snake()
    apples = []
    refill_apples(snake, apples)
    return snake, apples


def draw_game_over(snake, apples):
    """Display the final board and wait for restart or return to the menu."""
    global games_played, high_score, show_grid

    games_played += 1
    final_score = len(snake.tail) + int(snake.got_apple)
    save_match_score(final_score)
    high_score = max(high_score, final_score)
    arena.fill(ARENA_COLOR)
    if show_grid:
        draw_grid()
    if tail_color == "rainbow":
        for index, square in enumerate(snake.tail):
            _, color = get_rainbow_colors(index * 8)
            pygame.draw.rect(arena, color, square)
    else:
        for square in snake.tail:
            pygame.draw.rect(arena, tail_color, square)
    pygame.draw.rect(arena, DEAD_HEAD_COLOR, snake.head)
    for apple in apples:
        apple.draw()
    draw_games_played(games_played)
    draw_final_score(final_score)
    draw_new_record(final_score)
    draw_high_score(high_score)
    pygame.display.update()
    play_sound("game_over")
    key = center_prompt(
        "Game Over", "Press any key to restart", "Press TAB for menu"
    )
    stop_sound("game_over")
    show_grid = True
    return key


def draw_game(snake, apples):
    """Render the current game state and short-lived notices."""
    global high_score

    arena.fill(ARENA_COLOR)
    if show_grid:
        draw_grid()
    for apple in apples:
        apple.draw()

    if tail_color == "rainbow":
        head, _ = get_rainbow_colors()
        pygame.draw.rect(arena, head, snake.head)
        for index, square in enumerate(snake.tail):
            _, color = get_rainbow_colors(index * 8)
            pygame.draw.rect(arena, color, square)
    else:
        for square in snake.tail:
            pygame.draw.rect(arena, tail_color, square)
        pygame.draw.rect(arena, head_color, snake.head)

    high_score = max(high_score, len(snake.tail))
    if show_hud:
        draw_score(len(snake.tail))
        draw_high_score(high_score)
        draw_coins(coins)
        draw_direction(snake)

    if game_on:
        if show_hud:
            draw_menu_hint(snake, apples)
    else:
        draw_pause_menu()

    under_screenshot_label = None
    if pygame.time.get_ticks() < screenshot_notice_until:
        under_screenshot_label = arena.subsurface(screenshot_rect).copy()
        arena.blit(screenshot_label, screenshot_rect)

    under_warning = draw_config_warning(
        screenshot_rect.bottom if under_screenshot_label
        else screenshot_rect.top
    )
    pygame.display.update()

    # Restore the pixels covered by notices so they do not accumulate on the
    # next frame or appear in screenshots.
    for rect, covered in under_warning:
        arena.blit(covered, rect)
    if under_screenshot_label is not None:
        arena.blit(under_screenshot_label, screenshot_rect)

def main():
    """Load settings and run the game loop."""
    global coins, game_on, games_played, high_score, screenshot_notice_until
    global show_grid, show_hud, sounds, game_speed

    sounds = load_sounds()
    load_config()
    title_screen()
    snake, apples = start_game()
    previous_frame_time = pygame.time.get_ticks()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            if event.type != pygame.KEYDOWN:
                continue

            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                quit_game()
            if event.key == pygame.K_v:
                show_hud = not show_hud
            elif event.key == pygame.K_p:
                finish_roulette_if_spinning()
                game_on = not game_on
            elif event.key == pygame.K_r:
                finish_roulette_if_spinning()
                snake, apples = start_game()
            elif event.key == pygame.K_SPACE and not game_on:
                roll_skin()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not game_on:
                finish_roulette_if_spinning()
                list_screen("Controls", CONTROLS)
            elif event.key == pygame.K_F12:
                if save_screenshot():
                    screenshot_notice_until = (
                        pygame.time.get_ticks() + NOTICE_DURATION_MS
                    )
                else:
                    screenshot_notice_until = 0
            elif event.key == pygame.K_TAB:
                finish_roulette_if_spinning()
                title_screen()
                snake, apples = start_game()
                previous_frame_time = pygame.time.get_ticks()
            elif event.key == pygame.K_g and game_on:
                show_grid = not show_grid
            elif not game_on:
                continue
            elif event.key == pygame.K_c:
                snake.cycle_color()
            elif event.key in (
                pygame.K_DOWN, pygame.K_s, pygame.K_KP2, pygame.K_KP5
            ):
                snake.change_direction(0, 1)
            elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_KP8):
                snake.change_direction(0, -1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_KP6):
                snake.change_direction(1, 0)
            elif event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_KP4):
                snake.change_direction(-1, 0)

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
            remaining_apples = []
            for apple in apples:
                if not apple.update(elapsed_seconds):
                    remaining_apples.append(apple)
            apples = remaining_apples
            # Wait for the move so the clearance matches the displayed head.
            refill_apples(snake, apples, spawn_poison=False)

            if snake.update():
                for apple in apples:
                    if snake.head.colliderect(apple.rect):
                        if apple.poisoned:
                            snake.alive = False
                        else:
                            apples.remove(apple)
                            snake.get_apple()
                            coins += 1
                        break

            if not snake.alive:
                key = draw_game_over(snake, apples)
                if key == pygame.K_TAB:
                    title_screen()
                snake, apples = start_game()
                previous_frame_time = pygame.time.get_ticks()
                continue

            refill_apples(snake, apples)
            if not apples and choose_apple_position(snake) is None:
                games_played += 1
                final_score = len(snake.tail) + int(snake.got_apple)
                save_match_score(final_score)
                high_score = max(high_score, final_score)
                center_prompt("You Win!", "Press any key to start again")
                snake, apples = start_game()
                previous_frame_time = pygame.time.get_ticks()
                continue

        draw_game(snake, apples)
        clock.tick(boosted_speed(snake.speed) if game_on else 60)


if __name__ == "__main__":
    try:
        main()
    finally:
        pygame.quit()
