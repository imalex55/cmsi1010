"""A bird-themed Pygame game: steer the bird through the pipes.

Use the UP and DOWN arrow keys to move the bird. Every pipe you pass is one
point. When the bird hits a pipe, a game over screen shows your score and a
random quote fetched from the Quotes API, and a line with the current date,
time and score is appended to scores.txt.
"""

import json
import random
import threading
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pygame

WIDTH, HEIGHT = 480, 640
FPS = 60

BIRD_X = 120
BIRD_RADIUS = 16
BIRD_SPEED = 5
BIRD_FALL_SPEED = 2  # how fast the bird sinks when no key is pressed

PIPE_WIDTH = 70
PIPE_GAP = 170
PIPE_SPACING = 260
PIPE_SPEED = 3
PIPE_MARGIN = 60  # minimum distance between a gap and the top/bottom edge

SKY_COLOR = (135, 206, 235)
PIPE_COLOR = (60, 160, 60)
PIPE_EDGE_COLOR = (30, 100, 30)
BIRD_COLOR = (255, 210, 40)
WING_COLOR = (230, 160, 20)
WING_FLAP_MS = 120  # how long the wing stays up or down before flipping
# Wing outline relative to the bird's center, drawn here pointing down.
WING_SHAPE = [(-2, 3), (-6, 14), (-26, 22), (-18, 5), (-14, -2)]
BEAK_COLOR = (255, 130, 0)
TEXT_COLOR = (255, 255, 255)
SHADOW_COLOR = (30, 30, 30)

SCORES_FILE = Path(__file__).with_name("scores.txt")

# TODO: confirm this endpoint and the JSON field names against the docs at
# https://thequoteshub.com/api/docs/ (see parse_quote below).
QUOTE_API_URL = "https://thequoteshub.com/api/random-quote"
QUOTE_TIMEOUT = 3  # seconds

# Shown when the API cannot be reached, so the game over screen always works.
FALLBACK_QUOTES = [
    ("The journey of a thousand miles begins with a single step.", "Lao Tzu"),
    ("Fall seven times, stand up eight.", "Japanese proverb"),
    ("It does not matter how slowly you go as long as you do not stop.",
     "Confucius"),
]


@dataclass
class Pipe:
    """A pair of pipes (top and bottom) with a gap the bird can fly through."""
    x: float
    gap_top: int
    passed: bool = False

    def rects(self):
        """Return the (top, bottom) pipe rectangles."""
        top = pygame.Rect(int(self.x), 0, PIPE_WIDTH, self.gap_top)
        bottom_y = self.gap_top + PIPE_GAP
        bottom = pygame.Rect(int(self.x), bottom_y, PIPE_WIDTH,
                             HEIGHT - bottom_y)
        return top, bottom


def circle_hits_rect(cx, cy, radius, rect):
    """Return True if the circle at (cx, cy) overlaps the rectangle."""
    nearest_x = max(rect.left, min(cx, rect.right))
    nearest_y = max(rect.top, min(cy, rect.bottom))
    return (cx - nearest_x) ** 2 + (cy - nearest_y) ** 2 < radius ** 2


def parse_quote(data):
    """Return (text, author) from the API's JSON response.

    The response may be a single object or a list holding one object, and
    the text may be stored under a few different field names.
    """
    if isinstance(data, list):
        data = data[0]
    text = data.get("quote") or data.get("text") or data.get("content")
    if not text:
        raise ValueError("No quote text in response")
    return text, data.get("author") or "Unknown"


def fetch_quote():
    """Fetch a random quote as (text, author), or use a fallback quote."""
    try:
        request = urllib.request.Request(
            QUOTE_API_URL, headers={"User-Agent": "bird-game"})
        with urllib.request.urlopen(request, timeout=QUOTE_TIMEOUT) as reply:
            return parse_quote(json.load(reply))
    except (OSError, ValueError, IndexError, AttributeError):
        return random.choice(FALLBACK_QUOTES)


def append_score(score, path=SCORES_FILE):
    """Append one line with the current date and time and the score."""
    timestamp = datetime.now().isoformat(sep=" ", timespec="seconds")
    with open(path, "a", encoding="utf-8") as scores_file:
        scores_file.write(f"{timestamp} {score}\n")


def wrap_text(text, font, max_width):
    """Split text into lines that each fit within max_width pixels."""
    lines = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if font.size(candidate)[0] <= max_width:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    lines.append(line)
    return lines


class Game:
    """Holds the game state and knows how to update and draw itself."""

    def __init__(self):
        self.big_font = pygame.font.SysFont(None, 72)
        self.font = pygame.font.SysFont(None, 36)
        self.small_font = pygame.font.SysFont(None, 28)
        self.reset()

    def reset(self):
        """Start a new game."""
        self.state = "playing"  # or "game_over"
        self.bird_y = HEIGHT / 2
        self.score = 0
        self.pipes = [self.new_pipe(WIDTH)]
        self.quote = None  # (text, author) once fetched
        self.flapping = False  # True while an arrow key is held

    @staticmethod
    def new_pipe(x):
        """Make a pipe at x with the gap at a random height."""
        gap_top = random.randint(PIPE_MARGIN, HEIGHT - PIPE_GAP - PIPE_MARGIN)
        return Pipe(x, gap_top)

    def update(self):
        """Advance the game by one frame."""
        if self.state != "playing":
            return
        self.move_bird()
        self.move_pipes()
        if self.hit_pipe():
            self.end_game()

    def move_bird(self):
        """Move the bird up or down while an arrow key is held.

        With no key pressed, the bird slowly sinks.
        """
        keys = pygame.key.get_pressed()
        self.flapping = bool(keys[pygame.K_UP] or keys[pygame.K_DOWN])
        if keys[pygame.K_UP]:
            self.bird_y -= BIRD_SPEED
        elif keys[pygame.K_DOWN]:
            self.bird_y += BIRD_SPEED
        else:
            self.bird_y += BIRD_FALL_SPEED
        # Keep the bird on the screen.
        self.bird_y = max(BIRD_RADIUS, min(HEIGHT - BIRD_RADIUS, self.bird_y))

    def move_pipes(self):
        """Scroll the pipes, score passed pipes, and add or remove pipes."""
        for pipe in self.pipes:
            pipe.x -= PIPE_SPEED
            if not pipe.passed and pipe.x + PIPE_WIDTH < BIRD_X - BIRD_RADIUS:
                pipe.passed = True
                self.score += 1
        self.pipes = [p for p in self.pipes if p.x + PIPE_WIDTH > 0]
        if self.pipes[-1].x < WIDTH - PIPE_SPACING:
            self.pipes.append(self.new_pipe(WIDTH))

    def hit_pipe(self):
        """Return True if the bird is touching any pipe."""
        return any(circle_hits_rect(BIRD_X, self.bird_y, BIRD_RADIUS, rect)
                   for pipe in self.pipes for rect in pipe.rects())

    def end_game(self):
        """Record the score and fetch a quote without freezing the game."""
        self.state = "game_over"
        self.flapping = False
        append_score(self.score)
        threading.Thread(target=self.load_quote, daemon=True).start()

    def load_quote(self):
        """Fetch a quote (runs in a background thread)."""
        quote = fetch_quote()
        if self.state == "game_over":
            self.quote = quote

    def draw(self, screen):
        """Draw the current frame."""
        screen.fill(SKY_COLOR)
        for pipe in self.pipes:
            for rect in pipe.rects():
                pygame.draw.rect(screen, PIPE_COLOR, rect)
                pygame.draw.rect(screen, PIPE_EDGE_COLOR, rect, 3)
        self.draw_bird(screen)
        self.draw_text(screen, str(self.score), self.big_font, 50)
        if self.state == "game_over":
            self.draw_game_over(screen)

    def draw_bird(self, screen):
        """Draw the bird as a circle with a flapping wing, eye and beak."""
        center = (BIRD_X, int(self.bird_y))
        pygame.draw.circle(screen, BIRD_COLOR, center, BIRD_RADIUS)
        self.draw_wing(screen, center, self.flapping)
        beak = [(BIRD_X + BIRD_RADIUS - 2, center[1] - 4),
                (BIRD_X + BIRD_RADIUS + 10, center[1] + 1),
                (BIRD_X + BIRD_RADIUS - 2, center[1] + 6)]
        pygame.draw.polygon(screen, BEAK_COLOR, beak)
        pygame.draw.circle(screen, SHADOW_COLOR,
                           (BIRD_X + 5, center[1] - 5), 3)

    @staticmethod
    def draw_wing(screen, center, flapping):
        """Draw the wing; it flips up and down only while the bird flaps."""
        x, y = center
        phase = (pygame.time.get_ticks() // WING_FLAP_MS) % 2
        wing_up = flapping and phase == 0
        flip = -1 if wing_up else 1  # mirror the wing shape when it is up
        wing = [(x + dx, y + dy * flip) for dx, dy in WING_SHAPE]
        pygame.draw.polygon(screen, WING_COLOR, wing)
        pygame.draw.polygon(screen, SHADOW_COLOR, wing, 1)

    def draw_game_over(self, screen):
        """Draw the game over overlay with the score and the quote."""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        screen.blit(overlay, (0, 0))

        y = self.draw_text(screen, "Game Over", self.big_font, 130)
        y = self.draw_text(screen, f"Final score: {self.score}", self.font,
                           y + 10)
        y += 30
        if self.quote is None:
            y = self.draw_text(screen, "Fetching a quote...",
                               self.small_font, y)
        else:
            text, author = self.quote
            for line in wrap_text(f"\"{text}\"", self.small_font, WIDTH - 80):
                y = self.draw_text(screen, line, self.small_font, y)
            y = self.draw_text(screen, f"- {author}", self.small_font, y + 8)
        self.draw_text(screen, "R: play again    Q: quit", self.small_font,
                       HEIGHT - 60)

    @staticmethod
    def draw_text(screen, text, font, y):
        """Draw centered text with its top at y; return the y below it."""
        surface = font.render(text, True, TEXT_COLOR)
        screen.blit(surface, surface.get_rect(midtop=(WIDTH // 2, y)))
        return y + surface.get_height() + 4


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Bird Game")
    clock = pygame.time.Clock()
    game = Game()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN and game.state == "game_over":
                if event.key == pygame.K_r:
                    game.reset()
                elif event.key in (pygame.K_q, pygame.K_ESCAPE):
                    pygame.quit()
                    return
        game.update()
        game.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()