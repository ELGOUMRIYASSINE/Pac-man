"""The instructions screen: the text of assets/instructions.txt."""

import os

from .font import draw_text_centered
from .screen import Color, Event, Screen
from .widgets import Button, ButtonList

YELLOW: Color = (255, 255, 0)
WHITE: Color = (255, 255, 255)
FILE = "assets/instructions.txt"


class Instructions:
    """Show the rules, with a BACK button."""

    def __init__(self, screen: Screen) -> None:
        """Read the text file once."""
        self.screen = screen
        self.lines = ["INSTRUCTIONS.TXT NOT FOUND"]
        if os.path.exists(FILE):
            with open(FILE, encoding="utf-8") as file:
                self.lines = [line.strip() for line in file]
        self.buttons = ButtonList([
            Button("BACK", "BACK", screen.width // 2, screen.height - 70),
        ])

    def clicked(self, events: list[Event]) -> str | None:
        """BACK, or None."""
        return self.buttons.clicked(events, state="NONE")

    def draw(self) -> None:
        """Title, then one line of text every 36 pixels."""
        self.screen.clear()
        cx = self.screen.width // 2
        draw_text_centered(self.screen, "INSTRUCTIONS", cx, 70, YELLOW, 5)
        for index, line in enumerate(self.lines):
            draw_text_centered(self.screen, line, cx, 160 + index * 36,
                               WHITE, 2)
        self.buttons.draw(self.screen)
