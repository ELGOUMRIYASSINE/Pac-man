"""Game Over and Victory screens (same layout, different title)."""

from .font import draw_text_centered
from .screen import Color, Event, Screen
from .widgets import Button, ButtonList

WHITE: Color = (255, 255, 255)
RED: Color = (255, 40, 40)
GREEN: Color = (40, 255, 90)


class EndScreen:
    """A big title, the final score, and two buttons."""

    def __init__(self, screen: Screen, title: str, color: Color) -> None:
        """``title`` is "GAME OVER" or "YOU WIN!"."""
        self.screen = screen
        self.title = title
        self.color = color
        cx = screen.width // 2
        self.buttons = ButtonList([
            Button("ENTER YOUR NAME UPPER CASE", "INPUT", cx, 360, "INPUT"),
            Button("PLAY AGAIN", "PLAY", cx, 440),
            Button("MAIN MENU", "MENU", cx, 520),
        ])

    def clicked(self, events: list[Event], state: str) -> str | None:
        """PLAY / MENU, or None."""
        return self.buttons.clicked(events, state)

    def draw(self, score: int, state: str = "kk", events="NONE") -> None:
        """Draw the screen with the final score."""
        self.screen.clear()
        cx = self.screen.width // 2
        draw_text_centered(self.screen, self.title, cx, 180, self.color, 9)
        draw_text_centered(self.screen, f"SCORE {score}", cx, 300, WHITE, 4)
        self.buttons.draw(self.screen, state, events)


def game_over_screen(screen: Screen) -> EndScreen:
    """Shown when the player has no lives left."""
    return EndScreen(screen, "GAME OVER", RED)


def victory_screen(screen: Screen) -> EndScreen:
    """Shown when the last level is finished."""
    return EndScreen(screen, "YOU WIN!", GREEN)
