"""Buttons used by every menu screen."""

from .font import draw_text_centered
from .screen import Color, Event, Picture, Screen

YELLOW: Color = (255, 255, 0)
BUTTON: Color = (60, 60, 140)
BUTTON_HOVER: Color = (110, 110, 220)
TEXT_INPUT: Color = (117, 117, 117)


class Button:
    """A rectangle with a label. Clicking it gives back its ``action``."""

    def __init__(self, label: str, action: str, cx: int, cy: int,
                  type = "BUTTON", width: int = 360, height: int = 56,) -> None:
        """Create a button centered on (cx, cy)."""
        self.label = label
        self.action = action
        self.x = cx - width // 2
        self.y = cy - height // 2
        self.width = width
        self.height = height
        self.type = type
        # if type == "BUTTON":
            # exit()
        # drawn once here, then only put on the window
        self.normal = Picture(width, height, BUTTON)
        self.hover = Picture(width, height, BUTTON_HOVER)
        self.backup = self.label
        self.char_count = 0
        self.text = ""

    def contains(self, x: int, y: int) -> bool:
        """Is the point (x, y) inside the button? (replaces Rect)."""
        return (self.x <= x < self.x + self.width
                and self.y <= y < self.y + self.height)

    def alpha_space(self, char):
        if "a" <= char <= "z":
            return True
        elif "A" <= char <= "Z":
            return True
        elif "0" <= char <= "9":
            return True
        elif char == " ":
            return True
        return False 

    def draw(self, screen: Screen, mouse: tuple[int, int], state: str = "kk", events = None) -> None:
        """Draw the button, lighter when the mouse is on it."""
        hovered = self.contains(*mouse)
        color = BUTTON_HOVER if hovered else BUTTON
        TCOLOR = YELLOW
        scale = 3
        if self.type == "INPUT" and state != "INPUT":
            TCOLOR = TEXT_INPUT
            scale = 2
            if self.text == "":
                self.label = self.backup
        elif self.type == "INPUT" and state == "INPUT":
            if self.text == "":
                self.label = ""
                self.char_count += 1
            for event in events:
                if event.kind == "KEY":
                    # if isinstance(event.key, str):
                    if event.key == "BACKSPACE":
                        self.label = self.label[:-1]
                        self.text += self.label[:-1]
                    elif len(self.label) < 10:
                        if self.alpha_space(event.unicode):
                            self.label += event.unicode
                            self.text += event.unicode
            hovered = True
        # print(state)
        screen.put(self.hover if hovered else self.normal, self.x, self.y)

        draw_text_centered(
            screen, self.label,
            self.x + self.width // 2, self.y + self.height // 2,
            TCOLOR, scale, color,
        )


class ButtonList:
    """A group of buttons: draws them and tells which one was clicked."""

    def __init__(self, buttons: list[Button]) -> None:
        """Keep the buttons of one screen."""
        self.buttons = buttons

    def clicked(self, events: list[Event], state: str) -> str | None:
        """Return the action of the clicked button, or None."""
        if events == []:
            if state == "INPUT":
                return "INPUT"
        for event in events:
            # print(event.key)
            if event.kind != "CLICK":
                if state == "INPUT":
                    return "INPUT"
                else:
                    continue
            for button in self.buttons:
                # print("here", event.x, event.y)
                if button.contains(event.x, event.y):
                    print(button.action)
                    return button.action
            if state == "INPUT" and event.x and event.y:
                return "NONE"
        return None

    def draw(self, screen: Screen, state: str = "kk", events = "NONE") -> None:
        """Draw all the buttons."""
        mouse = screen.mouse()
        for button in self.buttons:
            button.draw(screen, mouse, state, events)
