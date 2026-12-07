"""The ONLY file of the project that talks to pygame.

Rule of the subject: every graphical function we use must have an
equivalent in MLX. So this file uses only a few pygame functions, and the
comment on each one names the MLX function it stands for.
The rest of the front end never imports pygame: it only uses
``Screen``, ``Picture``, ``Event`` and ``ticks`` from here.
To switch to the real MLX later, only this file has to be rewritten.
"""

import time
from dataclasses import dataclass
from typing import Callable

import pygame

Color = tuple[int, int, int]
BLACK: Color = (0, 0, 0)

_START = time.monotonic()


def ticks() -> int:
    """Milliseconds since the program started.

    Uses the Python standard library (not a graphical library), so it is
    allowed. It replaces pygame.time.get_ticks(), which MLX does not have.
    """
    return int((time.monotonic() - _START) * 1000)


@dataclass
class Event:
    """One input event, in a simple form that MLX hooks can also give.

    kind is "QUIT" (window closed), "KEY" (a key was pressed)
    or "CLICK" (left mouse button pressed at x, y).
    """

    kind: str
    key: str = ""
    x: int = 0
    y: int = 0
    unicode: str = ""


# pygame key code -> our key name.
# With MLX these would be the X11 key codes given to mlx_hook(win, 2, ...).
KEY_NAMES: dict[int, str] = {
    pygame.K_UP: "UP",
    pygame.K_DOWN: "DOWN",
    pygame.K_LEFT: "LEFT",
    pygame.K_RIGHT: "RIGHT",
    pygame.K_w: "W",
    pygame.K_a: "A",
    pygame.K_s: "S",
    pygame.K_d: "D",
    pygame.K_p: "P",
    pygame.K_ESCAPE: "ESCAPE",
    pygame.K_RETURN: "ENTER",
}


class Picture:
    """An image in memory that we fill pixel by pixel.

    MLX: mlx_new_image + writing pixels in the mlx_get_data_addr buffer.
    We draw a picture ONCE (when it is created), then we only put it on
    the window, which is fast.
    """

    def __init__(self, width: int, height: int, color: Color = BLACK):
        """Create a width x height picture filled with ``color``."""
        self.width = width
        self.height = height
        self.surface = pygame.Surface((width, height))  # mlx_new_image
        if color != BLACK:  # a new image is already black
            self.rect(0, 0, width, height, color)

    def pixel(self, x: int, y: int, color: Color) -> None:
        """Set one pixel (MLX: write 4 bytes in the image buffer)."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.surface.set_at((x, y), color)

    def rect(self, x: int, y: int, w: int, h: int, color: Color) -> None:
        """Fill a rectangle, pixel by pixel."""
        for yy in range(max(0, y), min(self.height, y + h)):
            for xx in range(max(0, x), min(self.width, x + w)):
                self.surface.set_at((xx, yy), color)

    def circle(self, cx: float, cy: float, r: float, color: Color) -> None:
        """Fill a disc: every pixel closer than ``r`` to the center."""
        for y in range(int(cy - r), int(cy + r) + 2):
            for x in range(int(cx - r), int(cx + r) + 2):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.pixel(x, y, color)


class Screen:
    """The game window."""

    FPS = 60

    def __init__(self, width: int, height: int, title: str) -> None:
        """Open the window (MLX: mlx_init + mlx_new_window)."""
        pygame.init()                                       # mlx_init
        pygame.display.set_caption(title)                   # title argument
        self.window = pygame.display.set_mode((width, height))
        self.width = width
        self.height = height
        self.running = False

    def clear(self) -> None:
        """Paint the whole window black (MLX: mlx_clear_window)."""
        self.window.fill(BLACK)

    def put(self, picture: Picture, x: int, y: int) -> None:
        """Show a picture at (x, y) (MLX: mlx_put_image_to_window)."""
        self.window.blit(picture.surface, (x, y))

    def mouse(self) -> tuple[int, int]:
        """Mouse position in the window (MLX: mlx_mouse_get_pos)."""
        x, y = pygame.mouse.get_pos()
        return x, y

    def read_events(self) -> list[Event]:
        """Collect the input of this frame.

        MLX calls our hooks instead: mlx_hook(win, 17, ...) for QUIT,
        mlx_hook(win, 2, ...) for KEY and mlx_mouse_hook for CLICK.
        Each hook would just add an Event to this list.
        """
        events: list[Event] = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                events.append(Event("QUIT"))
            elif event.type == pygame.KEYDOWN:
                print(event.unicode)
                if event.key in KEY_NAMES:
                    events.append(Event("KEY",
                                        key=KEY_NAMES[event.key],
                                        unicode=event.unicode))
                else:
                    if event.key == pygame.K_BACKSPACE:
                        events.append(Event("KEY", key="BACKSPACE"))
                    else:
                        events.append(Event("KEY",
                                            key=event.key,
                                            unicode=event.unicode))
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                x, y = event.pos
                events.append(Event("CLICK", x=x, y=y))
        return events

        

    def run(self, frame: Callable[[list[Event]], None]) -> None:
        """Call ``frame`` 60 times per second until stop() is called.

        MLX: mlx_loop_hook(mlx, frame) + mlx_loop(mlx).
        """
        self.running = True
        while self.running:
            started = time.monotonic()
            frame(self.read_events())
            pygame.display.flip()                           # mlx_do_sync
            spare = 1 / self.FPS - (time.monotonic() - started)
            if spare > 0:
                time.sleep(spare)
        pygame.quit()                                       # destroy window

    def stop(self) -> None:
        """Leave the loop (MLX: mlx_loop_end)."""
        self.running = False
