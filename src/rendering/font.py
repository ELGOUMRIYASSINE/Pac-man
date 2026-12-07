"""A tiny pixel font: every letter is a 5 x 7 grid of pixels.

MLX cannot load .ttf font files, so we draw our own letters.
"1" means "colored pixel", "0" means "background".
Small letters are shown as capital letters.
"""

from .screen import BLACK, Color, Picture, Screen
from .characters import GLYPHS



# each letter is drawn only once per (letter, color, size, background)
_cache: dict[tuple[str, Color, int, Color], Picture] = {}


def _letter(char: str, color: Color, scale: int, bg: Color) -> Picture:
    """Return the picture of one letter, drawing it the first time."""
    key = (char, color, scale, bg)
    if key not in _cache:
        rows = GLYPHS.get(char, GLYPHS[" "])
        
        picture = Picture(5 * scale, 7 * scale, bg)
        for y, row in enumerate(rows):
            for x, bit in enumerate(row):
                if bit == "1":  # one font pixel = a scale x scale square
                    picture.rect(x * scale, y * scale, scale, scale, color)
        _cache[key] = picture
    return _cache[key]


def text_width(text: str, scale: int) -> int:
    """Width in pixels: 5 pixels per letter + 1 pixel of space."""
    return len(text) * 6 * scale - scale


def draw_text(screen: Screen, text: str, x: int, y: int, color: Color,
              scale: int = 2, bg: Color = BLACK) -> None:
    """Draw ``text`` with its top-left corner at (x, y)."""
    for char in text.upper():
        screen.put(_letter(char, color, scale, bg), x, y)
        x += 6 * scale


def draw_text_centered(screen: Screen, text: str, cx: int, cy: int,
                       color: Color, scale: int = 2,
                       bg: Color = BLACK) -> None:
    """Draw ``text`` with its center at (cx, cy)."""
    x = cx - text_width(text, scale) // 2
    y = cy - 7 * scale // 2
    draw_text(screen, text, x, y, color, scale, bg)
