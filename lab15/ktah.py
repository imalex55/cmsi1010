import math
import random
from dataclasses import dataclass

import pygame
import pygame.freetype

WIDTH, HEIGHT = 1024, 768
FPS = 60
BACKGROUND_COLOR = (0, 100, 0)
ARRIVAL_LEEWAY = 3.0  # pixels; stops agents from jittering on their target
TEXT_COLOR = (255, 255, 255)
HEALTH_TEXT_POS = (WIDTH // 2 - 70, HEIGHT - 50)  # bottom center
GAME_OVER_COLOR = (255, 0, 0)

# Superpowers: each one lasts this many milliseconds.
SUPERPOWER_MS = 5000
SCARECROW_COLOR = (255, 200, 0)
SCARECROW_RADIUS = 20

# Challenge: health and health pick-ups.
MAX_HEALTH = 100
ZOMBIE_DAMAGE = 25
INVULNERABLE_MS = 1000  # grace period after a hit, so one touch is one hit
HIT_COLOR = (255, 150, 150)  # the player's color during the grace period
PICKUP_HEAL = 25
PICKUP_RADIUS = 12
PICKUP_COLOR = (255, 80, 120)
PICKUP_SPAWN_MS = 6000  # how often a new pick-up may appear
PICKUP_LIFETIME_MS = 5000  # how long an uncollected pick-up stays
PICKUP_MARGIN = 60  # keep pick-ups this far from the edges of the window

# Custom events, each one sent by a timer.
UNFREEZE = pygame.USEREVENT + 1
REMOVE_SCARECROW = pygame.USEREVENT + 2
END_INVULNERABLE = pygame.USEREVENT + 3
SPAWN_PICKUP = pygame.USEREVENT + 4
REMOVE_PICKUP = pygame.USEREVENT + 5

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("K'tah")
clock = pygame.time.Clock()
font = pygame.freetype.SysFont("sans", 100)
small_font = pygame.freetype.SysFont("sans", 32)


@dataclass
class Agent:
    """Anything in the game that is a circle: it can move and be drawn."""
    x: float
    y: float
    radius: int
    speed: float
    color: tuple

    def draw(self):
        pygame.draw.circle(screen, self.color, (self.x, self.y), self.radius)

    def move_towards(self, target):
        """Take one step of self.speed pixels toward the (x, y) target."""
        dx = target[0] - self.x
        dy = target[1] - self.y
        distance = math.hypot(dx, dy)
        if distance > ARRIVAL_LEEWAY:
            self.x += (dx / distance) * self.speed
            self.y += (dy / distance) * self.speed

    def is_collided_with(self, other):
        """Return True if this agent's circle overlaps the other's."""
        distance = math.hypot(self.x - other.x, self.y - other.y)
        return distance < self.radius + other.radius


@dataclass
class Player(Agent):
    x: float = WIDTH // 2
    y: float = HEIGHT // 2
    radius: int = 20
    speed: float = 5
    color: tuple = (200, 200, 255)
    health: int = MAX_HEALTH
    invulnerable: bool = False

    def teleport(self, pos):
        """Jump straight to the (x, y) position."""
        self.x, self.y = pos

    def is_caught_by_any_of(self, zombies):
        """Return True if the player is touching any of the zombies."""
        return any(self.is_collided_with(zombie) for zombie in zombies)

    def take_hit(self):
        """Lose some health, then be safe from zombies for a moment."""
        self.health = max(0, self.health - ZOMBIE_DAMAGE)
        self.invulnerable = True
        pygame.time.set_timer(END_INVULNERABLE, INVULNERABLE_MS, loops=1)

    def heal(self, amount):
        """Gain health, up to the maximum."""
        self.health = min(MAX_HEALTH, self.health + amount)

    def draw(self):
        """Draw the player, tinted while it is safe from zombies."""
        color = HIT_COLOR if self.invulnerable else self.color
        pygame.draw.circle(screen, color, (self.x, self.y), self.radius)


@dataclass
class Zombie(Agent):
    speed: float = 2
    radius: int = 20
    color: tuple = (80, 255, 0)


@dataclass
class HealthPickup(Agent):
    speed: float = 0
    radius: int = PICKUP_RADIUS
    color: tuple = PICKUP_COLOR


player = Player()
zombies = [
    Zombie(x=20, y=20, speed=1.8),
    Zombie(x=WIDTH - 20, y=20),
    Zombie(x=20, y=HEIGHT - 20, speed=2.5),
    Zombie(x=WIDTH - 20, y=HEIGHT - 20, speed=0.9)]
pickups = []  # holds at most one health pick-up at a time
frozen = False
scarecrow = None
pygame.time.set_timer(SPAWN_PICKUP, PICKUP_SPAWN_MS)


def move_agents():
    """Move the player toward the mouse and the zombies toward the target."""
    player.move_towards(pygame.mouse.get_pos())
    if not frozen:
        target = scarecrow if scarecrow is not None else (player.x, player.y)
        for zombie in zombies:
            zombie.move_towards(target)


def handle_collisions():
    """Take health from the player for zombie hits; collect pick-ups."""
    if not player.invulnerable and player.is_caught_by_any_of(zombies):
        player.take_hit()
    if pickups and player.is_collided_with(pickups[0]):
        player.heal(PICKUP_HEAL)
        pickups.clear()
        pygame.time.set_timer(REMOVE_PICKUP, 0)  # cancel its expiry timer


def draw_scene():
    """Play one frame of the game and draw it."""
    if player.health <= 0:
        font.render_to(screen, (20, 20), "GAME OVER", GAME_OVER_COLOR)
        pygame.display.flip()
        return
    move_agents()
    handle_collisions()
    screen.fill(BACKGROUND_COLOR)
    if scarecrow is not None:
        pygame.draw.circle(screen, SCARECROW_COLOR, scarecrow,
                           SCARECROW_RADIUS)
    for pickup in pickups:
        pickup.draw()
    player.draw()
    for zombie in zombies:
        zombie.draw()
    small_font.render_to(screen, HEALTH_TEXT_POS, f"Health: {player.health}",
                         TEXT_COLOR)
    pygame.display.flip()


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit
        elif event.type == pygame.MOUSEBUTTONDOWN:
            player.teleport(event.pos)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_f:
                if not frozen:
                    frozen = True
                    pygame.time.set_timer(UNFREEZE, SUPERPOWER_MS, loops=1)
            elif event.key == pygame.K_s:
                if scarecrow is None:
                    scarecrow = (player.x, player.y)
                    pygame.time.set_timer(REMOVE_SCARECROW, SUPERPOWER_MS,
                                          loops=1)
        elif event.type == UNFREEZE:
            frozen = False
        elif event.type == REMOVE_SCARECROW:
            scarecrow = None
        elif event.type == END_INVULNERABLE:
            player.invulnerable = False
        elif event.type == SPAWN_PICKUP:
            if not pickups:
                pickups.append(HealthPickup(
                    x=random.randint(PICKUP_MARGIN, WIDTH - PICKUP_MARGIN),
                    y=random.randint(PICKUP_MARGIN, HEIGHT - PICKUP_MARGIN)))
                pygame.time.set_timer(REMOVE_PICKUP, PICKUP_LIFETIME_MS,
                                      loops=1)
        elif event.type == REMOVE_PICKUP:
            pickups.clear()
    clock.tick(FPS)
    draw_scene()