"""Buttons used by every menu screen."""

from .font import draw_text_centered
from .screen import Color, Event, Picture, Screen

YELLOW: Color = (255, 255, 0)
BUTTON: Color = (60, 60, 140)
BUTTON_HOVER: Color = (110, 110, 220)


class Button:
    """A rectangle with a label. Clicking it gives back its ``action``."""

    def __init__(self, label: str, action: str, cx: int, cy: int,
                 width: int = 360, height: int = 56) -> None:
        """Create a button centered on (cx, cy)."""
        self.label = label
        self.action = action
        self.x = cx - width // 2
        self.y = cy - height // 2
        self.width = width
        self.height = height
        # drawn once here, then only put on the window
        self.normal = Picture(width, height, BUTTON)
        self.hover = Picture(width, height, BUTTON_HOVER)

    def contains(self, x: int, y: int) -> bool:
        """Is the point (x, y) inside the button? (replaces Rect)."""
        return (self.x <= x < self.x + self.width
                and self.y <= y < self.y + self.height)

    def draw(self, screen: Screen, mouse: tuple[int, int]) -> None:
        """Draw the button, lighter when the mouse is on it."""
        hovered = self.contains(*mouse)
        color = BUTTON_HOVER if hovered else BUTTON
        screen.put(self.hover if hovered else self.normal, self.x, self.y)
        draw_text_centered(
            screen, self.label,
            self.x + self.width // 2, self.y + self.height // 2,
            YELLOW, 3, color,
        )


class ButtonList:
    """A group of buttons: draws them and tells which one was clicked."""

    def __init__(self, buttons: list[Button]) -> None:
        """Keep the buttons of one screen."""
        self.buttons = buttons

    def clicked(self, events: list[Event]) -> str | None:
        """Return the action of the clicked button, or None."""
        for event in events:
            if event.kind != "CLICK":
                continue
            for button in self.buttons:
                if button.contains(event.x, event.y):
                    return button.action
        return None

    def draw(self, screen: Screen) -> None:
        """Draw all the buttons."""
        mouse = screen.mouse()
        for button in self.buttons:
            button.draw(screen, mouse)
