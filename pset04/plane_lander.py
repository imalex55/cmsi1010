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

Enchancements: 

1. Detailed plane drawing: wheels, windows, a stripe, wings, an engine and
   a tail fin, all tilting with the plane.
2. Crash color scheme: when the plane crashes, the body turns red and the
   blue tail fin, stripe and engine turn dark red.
3. Parallax clouds that drift past more slowly than the ground and wrap
   around the screen.
4. Speedometer: the speed in knots, with a bar that fills as the plane
   approaches top speed.
5. Endless scenery: the trees wrap around, so they keep appearing however
   far the plane flies.
6. The screen keeps redrawing while the plane is stopped, so the
   speedometer shows the speed dropping to zero.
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
TRUNK_COLOR = (139, 69, 19)
LEAVES_COLOR = (0, 128, 0)
MAX_PLANE_SPEED = 23
CRUISING_ALTITUDE = 50

# The plane is drawn in its own coordinates (about 40 units long) and scaled
# up by PLANE_SCALE pixels per unit. It is always drawn at PLANE_SCREEN_X.
PLANE_SCALE = 4
PLANE_SCREEN_X = WIDTH // 2
BODY_COLOR = (240, 240, 245)
ACCENT_COLOR = (30, 80, 180)
CRASH_BODY_COLOR = (255, 0, 0)
CRASH_ACCENT_COLOR = (150, 0, 0)
METAL_COLOR = (170, 175, 185)
DARK_COLOR = (40, 40, 50)
OUTLINE_COLOR = (60, 60, 70)

CLOUD_COLOR = (255, 255, 255)
CLOUD_PARALLAX = 0.3  # clouds move slower than the ground
CLOUD_MARGIN = 150  # how far off-screen a cloud goes before wrapping around
CLOUD_WRAP_WIDTH = WIDTH + 2 * CLOUD_MARGIN
# Each cloud is a few overlapping circles, given as (dx, dy, scale): the
# circle's offset from the cloud's center, as a fraction of the cloud's size,
# and its radius, as a fraction of the cloud's size.
CLOUD_PARTS = [(-1.0, 0.2, 0.7), (0.0, 0.0, 1.0),
               (1.0, 0.1, 0.8), (0.4, -0.5, 0.7)]

TEXT_COLOR = (20, 20, 20)
GAUGE_COLOR = (247, 86, 255)
SPEED_DISPLAY_FACTOR = 10  # plane speed units to the knots shown

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Plane Landing")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 40)
small_font = pygame.font.SysFont(None, 24)


def point(pose, x, y):
    """Convert a point from plane coordinates to a screen position.

    The pose is (plane_y, cos, sin): the plane's height on the screen and
    the cosine and sine of its tilt, calculated once per frame in
    Plane.draw.
    """
    plane_y, cos, sin = pose
    return (PLANE_SCREEN_X + PLANE_SCALE * (x * cos - y * sin),
            plane_y - PLANE_SCALE * (x * sin + y * cos))


def shape(pose, color, coords):
    """Draw an outlined polygon whose corners are in plane coordinates."""
    points = [point(pose, x, y) for x, y in coords]
    pygame.draw.polygon(screen, color, points)
    pygame.draw.polygon(screen, OUTLINE_COLOR, points, 1)


def draw_wheels(pose):
    """Draw the two landing-gear wheels under the plane."""
    for wheel_x in (-3, 12):
        top = point(pose, wheel_x, -2)
        hub = point(pose, wheel_x, -6.5)
        pygame.draw.line(screen, DARK_COLOR, top, hub, 3)
        pygame.draw.circle(screen, DARK_COLOR, hub, 6)
        pygame.draw.circle(screen, METAL_COLOR, hub, 2)


def draw_tail_fin(pose, accent):
    """Draw the tail fin sticking up at the back of the plane."""
    shape(pose, accent, [(-15, 2), (-18, 10), (-14, 10), (-8, 2)])


def draw_body(pose, body, accent):
    """Draw the fuselage with its stripe, passenger windows and cockpit."""
    shape(pose, body, [(-18, 2), (-12, 3), (11, 3), (15, 2), (18, 0),
                       (19, -1), (17, -2), (13, -3), (-8, -3), (-15, -0.5)])
    pygame.draw.line(screen, accent, point(pose, -14, -0.3),
                     point(pose, 17, -0.3), 3)
    for window_x in range(-8, 11, 3):
        pygame.draw.circle(screen, DARK_COLOR, point(pose, window_x, 1.3), 3)
    shape(pose, DARK_COLOR, [(12, 2.4), (14.5, 2), (16, 0.8), (12.5, 0.8)])


def draw_wings(pose, accent):
    """Draw the small tail wing, the main wing and the engine."""
    shape(pose, METAL_COLOR,
          [(-12, 0.5), (-18, -1.5), (-15.5, -1.5), (-8, 0.5)])
    shape(pose, METAL_COLOR, [(3, -1), (-8, -5.5), (-5, -5.5), (7, -1)])
    shape(pose, accent, [(0, -3), (5, -3), (6, -3.6), (6, -4.4),
                         (5, -5), (0, -5), (-0.5, -4)])


@dataclass
class Plane:
    x: float
    y: float
    state: str = "flying"
    speed: float = MAX_PLANE_SPEED
    rotation: float = 0.0
    color: tuple = BODY_COLOR  # the body color; turns red after a crash

    def draw(self):
        """Draw the plane at its height, tilted by its rotation."""
        pose = (self.y, math.cos(self.rotation), math.sin(self.rotation))
        accent = ACCENT_COLOR
        if self.state == "crashed":
            accent = CRASH_ACCENT_COLOR
        draw_wheels(pose)
        draw_tail_fin(pose, accent)
        draw_body(pose, self.color, accent)
        draw_wings(pose, accent)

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
                self.color = CRASH_BODY_COLOR  # red for crashed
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
    x: float
    y: float
    size: float

    def draw(self, camera_x):
        """Draw the cloud, scrolling slowly as the plane (the camera) moves."""
        offset = self.x - camera_x * CLOUD_PARALLAX
        screen_x = offset % CLOUD_WRAP_WIDTH - CLOUD_MARGIN
        for dx, dy, scale in CLOUD_PARTS:
            pygame.draw.circle(
                screen, CLOUD_COLOR,
                (screen_x + dx * self.size, self.y + dy * self.size),
                self.size * scale)


# Cloud(x, y, size): x is where the cloud sits in the world (it scrolls
# slowly past the plane), y is its height on the screen, and size is the
# radius, in pixels, of its biggest puff.
clouds = [
    Cloud(x=100, y=110, size=30),
    Cloud(x=400, y=220, size=38),
    Cloud(x=650, y=90, size=26),
    Cloud(x=900, y=180, size=34),
    Cloud(x=1150, y=130, size=28),
]


def draw_tree(x, y):
    """Draw a tree with the bottom of its trunk at (x, y)."""
    pygame.draw.rect(screen, TRUNK_COLOR, (x - 5, y - 20, 10, 20))
    pygame.draw.polygon(
        screen, LEAVES_COLOR,
        [(x - 30, y - 20), (x + 30, y - 20), (x, y - 100)])


def draw_speedometer():
    """Draw the speed in knots and a bar that fills up to top speed."""
    left, top, width, height = WIDTH - 260, 40, 240, 16
    speed_text = f"Speed: {plane.speed * SPEED_DISPLAY_FACTOR:.0f} knots"
    screen.blit(font.render(speed_text, True, TEXT_COLOR), (left, 14))
    filled_width = width * plane.speed / MAX_PLANE_SPEED
    pygame.draw.rect(screen, GAUGE_COLOR, (left, top, filled_width, height))
    pygame.draw.rect(screen, TEXT_COLOR, (left, top, width, height), 2)
    caption = small_font.render("Full bar = top speed", True, TEXT_COLOR)
    screen.blit(caption, (left, top + height + 4))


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