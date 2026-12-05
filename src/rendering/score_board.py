"""In-game HUD: score, level and lives in the band above the maze."""

from .font import draw_text, draw_text_centered, text_width
from .screen import Color, Screen

YELLOW: Color = (255, 255, 0)
WHITE: Color = (255, 255, 255)


class ScoreBoard:
    """Draw the top band of the game screen."""

    HEIGHT = 40   # the maze starts below this band
    SCALE = 3     # letters are 15 x 21 pixels

    def __init__(self, screen: Screen) -> None:
        """Keep the window to draw on."""
        self.screen = screen

    def draw(self, score: int, level: int, lives: int) -> None:
        """SCORE on the left, LEVEL in the middle, LIVES on the right."""
        y = (self.HEIGHT - 7 * self.SCALE) // 2
        draw_text(self.screen, f"SCORE {score}", 10, y, YELLOW, self.SCALE)
        draw_text_centered(self.screen, f"LEVEL {level + 1}",
                           self.screen.width // 2, self.HEIGHT // 2,
                           WHITE, self.SCALE)
        lives_text = f"LIVES {lives}"
        x = self.screen.width - text_width(lives_text, self.SCALE) - 10
        draw_text(self.screen, lives_text, x, y, YELLOW, self.SCALE)
