"""A animation of a plane landing, controlled by the user.

The plane begins in a flying state. The user presses the down arrow key to
start descending. When the plane is close to the ground, the user must
press the up arrow key to raise the nose, otherwise the plane will crash.
After the plane touches the ground, the user presses the down arrow key
to lower the nose. Then they must press the return key to start braking.
The plane will come to a stop. At this point, the user can press the right
arrow key to start the plane again. It will accelerate on the ground until
it is going fast enough, at which point the user presses the up arrow key
to take off. The plane will then rise to a cruising altitude and fly until
the user presses the down arrow key to start descending again.
"""

import math
from dataclasses import dataclass
import pygame

WIDTH, HEIGHT = 1024, 600
SKY_COLOR = (135, 240, 255)
GRASS_COLOR = (128, 255, 100)
GRASS_HEIGHT = 100
GRASS_TOP = HEIGHT - GRASS_HEIGHT
GRASS_RECTANGLE = (0, GRASS_TOP, WIDTH, GRASS_HEIGHT)
GROUND_LEVEL = HEIGHT - (GRASS_HEIGHT // 2)
TREE_SPACING = 173
MAX_PLANE_SPEED = 23
CRUISING_ALTITUDE = 50
CLOUD_COLOR = (255, 255, 255)
CLOUD_PARALLAX = 0.3  
CLOUD_WRAP_WIDTH = WIDTH + 300

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Plane Landing")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 40)


@dataclass
class Plane:
    x: int
    y: int
    state: str = "flying"
    speed: int = MAX_PLANE_SPEED
    rotation: int = 0
    color: tuple = (196, 197, 199)


    def draw(self):
        def point(x, y):
            cos, sin = math.cos(self.rotation), math.sin(self.rotation)
            return (WIDTH//2 + 4 * (x*cos - y*sin),
                    self.y - 4 * (x*sin + y*cos))

        def shape(color, coords):
            points = [point(x, y) for x, y in coords]
            pygame.draw.polygon(screen, color, points)
            pygame.draw.polygon(screen, (60, 60, 70), points, 1)  # outline

        crashed = self.state == "crashed"
        body = self.color if crashed else (240, 240, 245)
        accent = (150, 0, 0) if crashed else (30, 80, 180)
        metal = (170, 175, 185)
        dark = (40, 40, 50)

      
        for wheel_x in (-3, 12):
            pygame.draw.line(screen, dark, point(wheel_x, -2),
                             point(wheel_x, -6.5), 3)
            pygame.draw.circle(screen, dark, point(wheel_x, -6.5), 6)
            pygame.draw.circle(screen, metal, point(wheel_x, -6.5), 2)


        shape(accent, [(-15, 2), (-18, 10), (-14, 10), (-8, 2)])


        shape(body, [(-18, 2), (-12, 3), (11, 3), (15, 2), (18, 0),
                     (19, -1), (17, -2), (13, -3), (-8, -3), (-15, -0.5)])

  
        pygame.draw.line(screen, accent, point(-14, -0.3), point(17, -0.3), 3)
        for window_x in range(-8, 11, 3):
            pygame.draw.circle(screen, dark, point(window_x, 1.3), 3)
        shape(dark, [(12, 2.4), (14.5, 2), (16, 0.8), (12.5, 0.8)])

    
        shape(metal, [(-12, 0.5), (-18, -1.5), (-15.5, -1.5), (-8, 0.5)])
        shape(metal, [(3, -1), (-8, -5.5), (-5, -5.5), (7, -1)])
        shape(accent, [(0, -3), (5, -3), (6, -3.6), (6, -4.4),
                       (5, -5), (0, -5), (-0.5, -4)])

        
    # The states are:
    #
    # "flying"     : the plane is in the air at the cruising altitude,
    #                moving forward. The user can press the down arrow
    #                key to start descending.
    # "descending" : the plane is descending towards the ground, facing
    #                downwards. The user can press the up arrow key to
    #                raise the nose and start landing. If they raise the
    #                nose too early, the plane will start rising again.
    #                If they raise the nose too late, the plane will
    #                crash. Raising it just right will put the plane
    #                in the "landing" state.
    # "landing"    : the plane has just brought the nose up, right above
    #                the ground, and is still going down. When it hits
    #                the ground, it will be in the "touching" state.
    # "touching"   : the plane has just touched the ground, and is
    #                still moving forward with the nose up. The user
    #                can press the down arrow key to lower the nose,
    #                but it will still be moving forward fast.
    # "down"       : the user has just lowered the nose so all wheels
    #                are on the ground and the plane is moving
    #                forward. The user needs to press the Return key
    #                here to start braking.
    # "braking"    : the plane is on the ground, decelerating. When
    #                it comes to a stop, it will be in the "stopped"
    #                state.
    # "stopped"    : the plane has come to a stop on the ground.
    #                In the stopped state, the user can press the right
    #                arrow key to start the plane moving again.
    # "starting"   : the plane is starting to move on the ground, and
    #                the user can press the up arrow key to take off.
    # "rising"     : the plane is rising after touching down. It will
    #                keep rising until it reaches the cruising altitude
    #                in which case it will automatically level off and
    #                return to the "flying" state.
    # "crashed"    : the plane has crashed and is no longer moving.

    def move(self):
        if self.state != "stopped":
            self.x += self.speed % TREE_SPACING
        if self.state == "flying":
            pass
        elif self.state == "descending":
            self.y += self.speed * 0.1
            if self.y >= GROUND_LEVEL:
                self.state = "crashed"
                self.color = (255, 0, 0)  # red for crashed
                self.speed = 0
                self.y = GROUND_LEVEL
        elif self.state == "landing":
            self.y += self.speed * 0.1
            if self.y >= GROUND_LEVEL:
                self.state = "touching"
                self.y = GROUND_LEVEL
        elif self.state == "touching":
            pass
        elif self.state == "down":
            pass
        elif self.state == "braking":
            self.speed -= 0.1
            if self.speed <= 0:
                self.speed = 0
                self.state = "stopped"
        elif self.state == "starting":
            self.y = GROUND_LEVEL
            self.speed += 0.1
            if self.speed >= MAX_PLANE_SPEED:
                self.speed = MAX_PLANE_SPEED
        elif self.state == "rising":
            self.y -= self.speed * 0.1
            if self.y <= CRUISING_ALTITUDE:
                self.y = CRUISING_ALTITUDE
                self.state = "flying"
                self.rotation = 0


plane = Plane(0, y=CRUISING_ALTITUDE)


@dataclass
class Cloud:
    x: int
    y: int
    size: int

    def draw(self, camera_x):
        screen_x = (self.x - camera_x * CLOUD_PARALLAX) % CLOUD_WRAP_WIDTH - 150
        for dx, dy, scale in [(-1.0, 0.2, 0.7), (0, 0, 1.0),
                              (1.0, 0.1, 0.8), (0.4, -0.5, 0.7)]:
            pygame.draw.circle(
                screen, CLOUD_COLOR,
                (screen_x + dx * self.size, self.y + dy * self.size),
                self.size * scale)


clouds = [Cloud(100, 110, 30), Cloud(400, 220, 38), Cloud(650, 90, 26),
          Cloud(900, 180, 34), Cloud(1150, 130, 28)]

def draw_tree(x, y):
    pygame.draw.rect(screen, (139, 69, 19), (x-5, y-20, 10, 20))
    pygame.draw.polygon(screen, (0, 128, 0), [(x-30, y-20), (x+30, y-20), (x, y-100)])


def draw_speedometer():
    left, top, width, height = WIDTH - 200, 40, 180, 16
    text = f"Speed: {plane.speed * 10:.0f}"
    screen.blit(font.render(text, True, (20, 20, 20)), (left, 14))
    filled_width = width * plane.speed / MAX_PLANE_SPEED
    pygame.draw.rect(screen, (247, 86, 255), (left, top, filled_width, height))
    pygame.draw.rect(screen, (20, 20, 20), (left, top, width, height), 2)


def draw_scene():
    screen.fill(SKY_COLOR)
    for cloud in clouds:
        cloud.draw(plane.x)
    pygame.draw.rect(screen, GRASS_COLOR, GRASS_RECTANGLE)
    x = -plane.x % TREE_SPACING - TREE_SPACING
    while x < WIDTH + TREE_SPACING:
        draw_tree(x, GRASS_TOP)
        x += TREE_SPACING
    plane.draw()
    draw_speedometer()
    plane.move()
    clock.tick(60)
    pygame.display.flip()


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.display.quit()
            raise SystemExit
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_DOWN and plane.state == "flying":
                plane.rotation = -0.2
                plane.state = "descending"
            elif event.key == pygame.K_UP and plane.state == "descending":
                plane.rotation = 0.2
                if plane.y < GROUND_LEVEL - 100:
                    plane.state = "rising"
                else:
                    plane.state = "landing"
            elif event.key == pygame.K_DOWN and plane.state == "touching":
                plane.rotation = 0
                plane.state = "down"
            elif event.key == pygame.K_RETURN and plane.state == "down":
                plane.state = "braking"
            elif event.key == pygame.K_RIGHT and plane.state == "stopped":
                plane.state = "starting"
            elif event.key == pygame.K_UP and plane.state == "starting" \
                    and plane.speed == MAX_PLANE_SPEED:
                plane.rotation = 0.1
                plane.state = "rising"
    draw_scene()