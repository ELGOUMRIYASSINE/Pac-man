"""Pac-Man and ghost pictures, drawn pixel by pixel with simple math.

No image file is loaded, so we need no scaling and no rotation
(MLX has neither): we draw every picture directly at the right size
and in the right direction.
"""

import math

from .screen import Color, Picture

PACMAN_YELLOW: Color = (255, 230, 0)
WEAK_BLUE: Color = (40, 40, 255)
EYE_WHITE: Color = (255, 255, 255)
PUPIL: Color = (20, 20, 120)
GHOST_COLORS: list[Color] = [
    (255, 0, 0), (255, 150, 200), (0, 230, 230), (255, 160, 40),
]

# direction -> (x, y) of the arrow the mouth points to
DIRECTIONS: dict[str | None, tuple[int, int]] = {
    None: (1, 0),
    "RIGHT": (1, 0),
    "LEFT": (-1, 0),
    "UP": (0, -1),
    "DOWN": (0, 1),
}
MOUTHS = [100, 10]  # mouth opening in degrees: frame 0 open, frame 1 almost


def pacman(size: int, direction: str | None, mouth: int) -> Picture:
    """A yellow disc with a triangle (the mouth) cut out of it.

    A pixel is in the mouth when the angle between "center -> pixel"
    and the direction is smaller than half the mouth.
    """
    picture = Picture(size, size)
    center = (size - 1) / 2
    radius = size / 2
    dir_x, dir_y = DIRECTIONS[direction]
    half_mouth = math.cos(math.radians(mouth / 2))
    for y in range(size):
        for x in range(size):
            dx, dy = x - center, y - center
            distance = math.sqrt(dx * dx + dy * dy)
            if distance > radius:
                continue  # outside the disc
            in_mouth = (distance > 0
                        and (dx * dir_x + dy * dir_y) / distance > half_mouth)
            if not in_mouth:
                picture.pixel(x, y, PACMAN_YELLOW)
    return picture


def pacman_frames(size: int) -> dict[str | None, list[Picture]]:
    """Every direction, with 2 frames each (mouth open / almost closed)."""
    return {
        direction: [pacman(size, direction, mouth) for mouth in MOUTHS]
        for direction in DIRECTIONS
    }


def ghost(size: int, body: Color) -> Picture:
    """Half disc on top + rectangle + 3 pointed feet + 2 eyes."""
    picture = Picture(size, size)
    radius = size / 2
    feet_height = size // 5
    foot_width = size / 3
    # head: half disc
    picture.circle((size - 1) / 2, radius, radius, body)
    # body: rectangle from the middle to the feet
    picture.rect(0, int(radius), size, size - int(radius) - feet_height, body)
    # feet: 3 triangles pointing down
    for y in range(size - feet_height, size):
        depth = (y - (size - feet_height)) / feet_height  # 0 top, 1 bottom
        for x in range(size):
            middle = (x % foot_width) / foot_width        # 0 .. 1 in a foot
            if abs(middle - 0.5) * 2 <= 1 - depth:
                picture.pixel(x, y, body)
    # eyes
    eye_y = size * 0.4
    for eye_x in (size * 0.32, size * 0.68):
        picture.circle(eye_x, eye_y, size * 0.14, EYE_WHITE)
        picture.circle(eye_x, eye_y, size * 0.07, PUPIL)
    return picture


def ghost_pictures(size: int) -> list[Picture]:
    """One ghost picture per ghost color."""
    return [ghost(size, color) for color in GHOST_COLORS]
