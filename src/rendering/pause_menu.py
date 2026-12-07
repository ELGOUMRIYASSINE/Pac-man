"""The pause menu: a box drawn on top of the frozen game."""

from .font import draw_text_centered
from .screen import Color, Event, Picture, Screen
from .widgets import Button, ButtonList

YELLOW: Color = (255, 255, 0)
BOX: Color = (20, 20, 60)
BOX_WIDTH, BOX_HEIGHT = 500, 320


class PauseMenu:
    """RESUME or go back to the MENU."""

    def __init__(self, screen: Screen) -> None:
        """Draw the box once, and place the buttons inside it."""
        self.screen = screen
        cx, cy = screen.width // 2, screen.height // 2
        self.box = Picture(BOX_WIDTH, BOX_HEIGHT, BOX)
        self.box_x = cx - BOX_WIDTH // 2
        self.box_y = cy - BOX_HEIGHT // 2
        self.buttons = ButtonList([
            Button("RESUME", "RESUME", cx, cy + 10),
            Button("MAIN MENU", "MENU", cx, cy + 90),
        ])

    def clicked(self, events: list[Event]) -> str | None:
        """RESUME / MENU, or None. P and ESCAPE also resume."""
        for event in events:
            if event.kind == "KEY" and event.key in ("P", "ESCAPE"):
                return "RESUME"
        return self.buttons.clicked(events, state="NONE")

    def draw(self) -> None:
        """Draw the box. The game is drawn before, so it stays behind."""
        cx = self.screen.width // 2
        self.screen.put(self.box, self.box_x, self.box_y)
        draw_text_centered(self.screen, "PAUSED", cx, self.box_y + 60,
                           YELLOW, 6, BOX)
        self.buttons.draw(self.screen)
