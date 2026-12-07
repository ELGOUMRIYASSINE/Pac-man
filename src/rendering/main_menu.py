"""The main menu: title + 4 buttons."""

from .font import draw_text_centered
from .screen import Color, Event, Screen
from .widgets import Button, ButtonList

YELLOW: Color = (255, 255, 0)
GREY: Color = (150, 150, 150)


class MainMenu:
    """First screen of the game."""

    def __init__(self, screen: Screen) -> None:
        """Place the buttons in a column in the middle of the window."""
        self.screen = screen
        cx = screen.width // 2
        self.buttons = ButtonList([
            Button("PLAY", "PLAY", cx, 300),
            Button("INSTRUCTIONS", "INSTRUCTIONS", cx, 380),
            Button("HIGHSCORES", "HIGHSCORES", cx, 460),
            Button("EXIT", "EXIT", cx, 540),
        ])

    def clicked(self, events: list[Event]) -> str | None:
        """PLAY / INSTRUCTIONS / HIGHSCORES / EXIT, or None."""
        return self.buttons.clicked(events, state="NONE")

    def draw(self) -> None:
        """Draw the whole menu."""
        self.screen.clear()
        cx = self.screen.width // 2
        draw_text_centered(self.screen, "PAC-MAN", cx, 150, YELLOW, 10)
        self.buttons.draw(self.screen)
        draw_text_centered(self.screen, "ARROWS OR WASD TO MOVE - P TO PAUSE",
                           cx, self.screen.height - 60, GREY, 2)
