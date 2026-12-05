"""Smooth sprite movement between two cells, and collision distance.

Points are plain (x, y) tuples: pygame.math.Vector2 has no MLX equivalent.
"""

from .screen import ticks

Point = tuple[float, float]


class Mover:
    """Slide a sprite from ``start`` to ``target`` in ``duration`` ms."""

    def __init__(self, pos: Point, duration: int) -> None:
        """Place the sprite at ``pos``, not moving."""
        self.start = pos
        self.target = pos
        self.pos = pos
        self.previous = pos   # position on the previous frame
        self.duration = duration
        self.t0 = ticks() - duration

    def set_target(self, new_target: Point, now: int) -> None:
        """Start moving toward ``new_target`` at time ``now``."""
        if new_target == self.target:
            return
        self.start = self.pos
        self.target = new_target
        self.t0 = now

    def snap(self, pos: Point, now: int) -> None:
        """Jump to ``pos`` at once, without sliding."""
        self.start = self.target = self.pos = self.previous = pos
        self.t0 = now - self.duration

    def progress(self, now: int) -> float:
        """0.0 = just left the start, 1.0 = arrived."""
        return max(0.0, min(1.0, (now - self.t0) / self.duration))

    def update(self, now: int) -> Point:
        """Compute where the sprite is now (a straight line, start -> end)."""
        t = self.progress(now)
        self.previous = self.pos
        self.pos = (
            self.start[0] + (self.target[0] - self.start[0]) * t,
            self.start[1] + (self.target[1] - self.start[1]) * t,
        )
        return self.pos


def closest_distance(a_from: Point, a_to: Point,
                     b_from: Point, b_to: Point) -> float:
    """Smallest distance between two sprites moving during the same frame.

    Checking the whole movement instead of only the end positions means a
    slow frame cannot make two sprites jump over each other.
    """
    gap_x, gap_y = a_from[0] - b_from[0], a_from[1] - b_from[1]
    close_x = (a_to[0] - a_from[0]) - (b_to[0] - b_from[0])
    close_y = (a_to[1] - a_from[1]) - (b_to[1] - b_from[1])
    speed = close_x * close_x + close_y * close_y
    t = 0.0
    if speed != 0:
        t = -(gap_x * close_x + gap_y * close_y) / speed
        t = max(0.0, min(1.0, t))
    dx, dy = gap_x + close_x * t, gap_y + close_y * t
    return float((dx * dx + dy * dy) ** 0.5)
