# Switching from pygame to MLX rules

## The rule

> A graphical library counts as similar to MLX only if **every function you use**
> has an equivalent in MLX. If a function you rely on has no MLX equivalent, it
> is not allowed.

So we can keep pygame only for functions that also exist in MLX. Everything else
has to be rebuilt from the few things MLX offers: a window, an image you can
write pixels into, simple text, and input hooks.

This file:
1. lists what MLX has,
2. flags every place where the project uses something MLX doesn't have,
3. gives the replacement for each one, with code.

**No code was changed.** This is only the plan.

| Symbol | Meaning |
|---|---|
| ✅ | Has an MLX equivalent: allowed |
| ⚠️ | Has an MLX equivalent, but it behaves differently: needs care |
| ❌ | **No MLX equivalent: not allowed, must be replaced** |

---

## 1. What MLX has (the allowed list)

These are the functions of MiniLibX (`mlx.h`, Linux version). Anything we draw
must be built from these.

| Area | MLX functions |
|---|---|
| Start / stop | `mlx_init`, `mlx_new_window`, `mlx_destroy_window`, `mlx_destroy_display`, `mlx_loop`, `mlx_loop_end` |
| Images | `mlx_new_image`, `mlx_get_data_addr` (raw pixel buffer), `mlx_put_image_to_window`, `mlx_destroy_image` |
| Image files | `mlx_xpm_file_to_image`, `mlx_xpm_to_image` (`mlx_png_file_to_image` exists only in the macOS version) |
| Pixels | `mlx_pixel_put`, `mlx_get_color_value`, `mlx_clear_window` |
| Text | `mlx_string_put`, `mlx_set_font` (X11 fonts only, **no TTF files**) |
| Input | `mlx_hook`, `mlx_key_hook`, `mlx_mouse_hook`, `mlx_expose_hook`, `mlx_loop_hook`, `mlx_mouse_get_pos`, `mlx_mouse_move`, `mlx_mouse_hide`, `mlx_mouse_show`, `mlx_do_key_autorepeatoff`, `mlx_do_key_autorepeaton` |
| Other | `mlx_get_screen_size`, `mlx_do_sync` |

**Missing from MLX:** lines, circles, rectangles, scaling, rotation, transparency
blending, TTF fonts, rectangles as objects, vectors, clocks and timers.

> **Check on your machine.** MiniLibX isn't installed here, so this list comes from
> the standard Linux `mlx.h`. The Python MLX wrapper uses the same names, but the
> arguments and return values can differ slightly (for example, it may return a
> tuple). Confirm with `help(Mlx)` before writing the code.

---

## 2. Summary: every pygame function the project uses

| pygame | MLX equivalent | Status |
|---|---|---|
| `pygame.init()` | `mlx_init` | ✅ |
| `pygame.display.set_mode((w, h))` | `mlx_new_window(mlx, w, h, title)` | ✅ |
| `pygame.display.set_caption(t)` | the `title` argument of `mlx_new_window` | ✅ |
| `pygame.display.flip()` | `mlx_put_image_to_window` of the frame image | ✅ |
| `pygame.quit()` | `mlx_loop_end`, `mlx_destroy_window`, `mlx_destroy_display` | ✅ |
| `pygame.event.get()` | `mlx_hook`, `mlx_key_hook`, `mlx_mouse_hook` inside `mlx_loop` | ⚠️ callbacks, not polling |
| `pygame.QUIT` | `mlx_hook(win, 17, ...)` (window closed) | ✅ |
| `pygame.KEYDOWN`, `pygame.K_*` | `mlx_hook(win, 2, ...)` + X11 key codes | ✅ |
| `pygame.MOUSEBUTTONDOWN` | `mlx_mouse_hook` | ✅ |
| `pygame.mouse.get_pos()` | `mlx_mouse_get_pos` | ✅ |
| `surface.fill((0, 0, 0))` | `mlx_clear_window`, or write the buffer | ✅ |
| `surface.blit(img, pos)` | `mlx_put_image_to_window` | ⚠️ whole image only, transparency differs |
| `surface.get_size()` / `get_width()` | none needed: you choose the sizes | ⚠️ store them yourself |
| `pygame.Surface((w, h))` | `mlx_new_image` | ✅ |
| `pygame.SRCALPHA` (see-through surface) | none | ❌ |
| `surface.get_at` / `set_at` | read and write the `mlx_get_data_addr` buffer | ✅ |
| `surface.copy()` | `mlx_new_image` + copy the buffer bytes | ✅ |
| `pygame.image.load("x.png")` | `mlx_xpm_file_to_image` (XPM only on Linux) | ⚠️ convert to `.xpm` |
| `pygame.image.load("x.webp")` | none | ❌ convert to `.xpm` |
| `.convert_alpha()` | none | ❌ just remove it |
| `pygame.draw.line` | none | ❌ |
| `pygame.draw.circle` | none | ❌ |
| `pygame.draw.rect` | none | ❌ |
| `pygame.transform.scale` | none | ❌ |
| `pygame.transform.smoothscale` | none | ❌ |
| `pygame.transform.rotate` | none | ❌ |
| `pygame.font.init()` / `pygame.font.Font(ttf)` | `mlx_string_put` + `mlx_set_font` (no TTF) | ❌ as used now |
| `font.render(...)`, `font.get_linesize()` | `mlx_string_put` | ❌ as used now |
| `surface.get_rect(center=...)` | none | ❌ |
| `pygame.Rect`, `.collidepoint`, `.center` | none | ❌ |
| `pygame.math.Vector2` | none | ❌ |
| `pygame.time.get_ticks()` | none | ❌ |
| `pygame.time.Clock()` / `.tick(60)` | none | ❌ |

**In total, 16 kinds of call have no MLX equivalent (❌) and 4 need care (⚠️).**

Using the Python standard library (`time`, `math`, `dataclasses`) is fine for the
replacements, because it isn't a graphical library.

---

## 3. Where each problem is, file by file

### `src/rendering/maze_render.py`

This file has the most drawing, so it has the most work.

| Line | Code | Problem | Fix |
|---|---|---|---|
| 1, 6 | `import pygame`, `screen: pygame.Surface` | pygame type | `Canvas` (5.1) |
| 12, 70, 74 | `self.screen.get_size()` | ⚠️ | store `width` and `height` in `Canvas` |
| 22, 209 | `pygame.time.get_ticks()` | ❌ | `get_ticks()` (5.6) |
| 37 | `pygame.font.Font("…PressStart2P….ttf", 20)` | ❌ TTF font | text (5.4) |
| 83, 92 | `pygame.Surface(..., pygame.SRCALPHA)` | ❌ alpha | `Canvas` with no alpha |
| 85, 97, 104 | `pygame.draw.line(...)` (walls) | ❌ | `fill_rect`: walls are straight (5.2) |
| 87, 99, 106 | `pygame.draw.circle(...)` (wall joints) | ❌ | `canvas.circle` (5.1) |
| 89, 90 | `pygame.transform.smoothscale` (glow blur) | ❌ | precomputed glow colour (5.2) |
| 93, 129 | `layer.blit(glow)`, `screen.blit(wall_layer)` | ⚠️ | copy the static wall buffer (5.2) |
| 116, 117 | `score_font.render(...)` | ❌ | `mlx_string_put` (5.4) |
| 118–121 | `screen.blit(text)`, `lives_text.get_width()` | ❌ | `mlx_string_put` + text width (5.4) |
| 124 | `self.screen.fill((0, 0, 0))` | ✅ | `canvas.fill` |
| 151, 162 | `pygame.transform.scale(...)` | ❌ | `Sprite.scaled` (5.3) |
| 152, 163 | `pygame.image.load("….png" / "ghost.webp").convert_alpha()` | ⚠️ / ❌ | XPM + `Sprite.from_xpm` (5.3) |
| 159 | `pygame.transform.rotate(frame, angle)` | ❌ | `Sprite.rotated_ccw` (5.3) |
| 167–171 | `.copy()`, `get_at`, `set_at` (blue ghost) | ✅ through the buffer | `Sprite.swap_red_blue` (5.3) |
| 223, 226 | `pygame.draw.circle(...)` (gums) | ❌ | `canvas.circle` |
| 231–233, 240–242 | `screen.blit(image, image.get_rect(center=...))` | ❌ `get_rect` + ⚠️ transparency | `canvas.blit_sprite` (5.3) |

### `src/rendering/move.py`

| Line | Code | Problem | Fix |
|---|---|---|---|
| 2, 9–12, 17, 20, 26–29, 36, 42–43 | `pygame.math.Vector2` | ❌ | `Vec2` (5.5) |
| 14 | `pygame.time.get_ticks()` | ❌ | `get_ticks()` (5.6) |
| 38, 51–53 | `.lerp`, `.length_squared`, `.dot`, `.length` | ❌ (part of `Vector2`) | the same methods on `Vec2` |

### `src/GameEngine/Game_loop.py`

| Line | Code | Problem | Fix |
|---|---|---|---|
| 26 | `pygame.init()` | ✅ | `mlx_init` in `Window` (5.7) |
| 27, 28 | `set_caption`, `set_mode((1200, 740))` | ✅ | `mlx_new_window(mlx, 1200, 740, "Pac man")` |
| 30, 311 | `pygame.time.Clock()`, `self.clock.tick(60)` | ❌ | `Clock` (5.6) |
| 49–59, 252 | `pygame.KEYDOWN`, `pygame.K_UP` … `pygame.K_ESCAPE` | ✅ | X11 key codes (5.7) |
| 118, 123, 294 | `pygame.mouse.get_pos()` | ✅ | `mlx_mouse_get_pos`, or the click position |
| 168, 258 | `pygame.time.get_ticks()` | ❌ | `get_ticks()` (5.6) |
| 249, 297 | `pygame.QUIT` | ✅ | `mlx_hook(win, 17, ...)` |
| 295 | `pygame.event.get()` | ⚠️ | the event queue in `Window` (5.7) |
| 310 | `pygame.display.flip()` | ✅ | `canvas.present(win)` |
| 313 | `pygame.quit()` | ✅ | `mlx_loop_end` / `mlx_destroy_window` |
| 292–314 | the `while self.running:` loop | ⚠️ | MLX owns the loop: `mlx_loop_hook` calls your frame (5.7) |

### `src/rendering/main_menu.py`

| Line | Code | Problem | Fix |
|---|---|---|---|
| 18 | `self.screen.get_size()` | ⚠️ | `canvas.width`, `canvas.height` |
| 19–27 | 3 × `pygame.font.Font(ttf)` | ❌ | text (5.4) |
| 37–47 | `pygame.Rect(...)`, `.center = ...` | ❌ | `Rect` (5.5) |
| 49 | `pygame.MOUSEBUTTONDOWN` | ✅ | `mlx_mouse_hook` |
| 50–56 | `.collidepoint(mouse)` | ❌ | `Rect.collidepoint` (5.5) |
| 61 | `self.screen.fill((0, 0, 0))` | ✅ | `canvas.fill` |
| 64–67 | `pygame.draw.rect(...)` (buttons) | ❌ | `canvas.fill_rect` |
| 69–72 | `font_title.render(...)` | ❌ | `mlx_string_put` |
| 74–77 | `screen.blit(text, text.get_rect(center=...))` | ❌ | `draw_text_centered` (5.4) |

### `src/rendering/instructions.py`

| Line | Code | Problem | Fix |
|---|---|---|---|
| 13 | `pygame.init()` | ✅ (twice) | remove: MLX starts once in `Window` |
| 14, 20–22 | `pygame.font.init()`, 3 × `pygame.font.Font(ttf)` | ❌ | text (5.4) |
| 17 | `self.screen.get_size()` | ⚠️ | `canvas.width`, `canvas.height` |
| 34 | `pygame.Rect(...)` | ❌ | `Rect` |
| 42, 43 | `MOUSEBUTTONDOWN`, `.collidepoint` | ✅ / ❌ | `mlx_mouse_hook` + `Rect.collidepoint` |
| 49 | `self.screen.fill((0, 0, 0))` | ✅ | `canvas.fill` |
| 52, 60, 73 | `font.render(...)` | ❌ | `mlx_string_put` |
| 53, 62–63, 74 | `blit(text, text.get_rect(center=...))` | ❌ | `draw_text_centered` |
| 66–69 | `pygame.draw.rect(...)` (Back button) | ❌ | `canvas.fill_rect` |

### `src/rendering/entry_page/entry.py`

| Line | Code | Problem |
|---|---|---|
| 1, 7, 12–20 | `pygame.font.init()`, 3 × `pygame.font.Font(ttf)` | ❌ |
| 33 | `font.get_linesize()` | ❌ |
| 37, 44, 55, 64 | `font.render(...)` | ❌ |
| 38, 45, 58, 65 | `get_rect(center=...)` | ❌ |
| 41, 46, 61, 68 | `screen.blit(...)` | ⚠️ |
| 52 | `pygame.time.get_ticks()` | ❌ |

> **This screen is never shown.** `Game_loop.py:29` creates `EntryFace`, but its
> `draw()` is never called anywhere. You can delete this file and that line
> instead of porting it.

### `test.py` (project root)

This isn't part of the game, but it uses `pygame.key.get_pressed`,
`pygame.draw.rect` and `pygame.time.delay`, none of which exist in MLX. An
evaluator who opens it will see pygame. **Delete it.**

### `pyproject.toml`

Line 11 lists `"pygame>=2.6.1"` as a dependency. Once the switch is done, replace
it with the MLX Python wheel your school provides.

---

## 4. Assets to convert

| File | Used for | Problem | Do this |
|---|---|---|---|
| `assets/1.png`, `assets/2.png` | Pac-Man animation | PNG can't be loaded on Linux MLX | Convert to `1.xpm`, `2.xpm` |
| `assets/ghost.webp` | ghost | WebP has no MLX loader | Convert to `ghost.xpm` |
| `assets/*.ttf`, `assets/*.otf` | all text | MLX can't read font files | Not used anymore (see 5.4) |

You can convert images with GIMP (*Export As → .xpm*) or ImageMagick:

```bash
convert assets/1.png assets/1.xpm
convert assets/ghost.webp assets/ghost.xpm
```

Keep the background transparent, so it's exported as the XPM colour `None`.

---

## 5. The replacements, with code

The plan is to put these helpers in **one new file**, for example
`src/rendering/mlx_draw.py`, so the rest of the code changes as little as
possible. They only use MLX functions and the Python standard library.

### 5.1 `Canvas`: replaces `pygame.Surface`, `fill`, `draw.rect`, `draw.circle` and `flip`

MLX gives an image and the address of its pixels (`mlx_get_data_addr`).
Everything is drawn into that memory, and then the whole image is shown in one
call. This is also how `display.flip()` works: no flicker.

```python
import math


class Canvas:
    """An MLX image used as the screen buffer (replaces pygame.Surface)."""

    def __init__(self, m, mlx_ptr, width, height):
        self.m = m
        self.mlx = mlx_ptr
        self.width = width                     # replaces surface.get_size()
        self.height = height
        self.img = m.mlx_new_image(mlx_ptr, width, height)
        self.buf, bpp, self.line, self.endian = m.mlx_get_data_addr(self.img)

    @staticmethod
    def color(rgb):
        """4 bytes of one pixel. 32 bpp little endian = B, G, R, unused."""
        r, g, b = rgb[:3]
        return bytes((b, g, r, 0))

    def put_pixel(self, x, y, rgb):            # replaces set_at
        if 0 <= x < self.width and 0 <= y < self.height:
            offset = y * self.line + x * 4
            self.buf[offset:offset + 4] = self.color(rgb)

    def fill_rect(self, x, y, w, h, rgb):      # replaces pygame.draw.rect
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1 = min(self.width, int(x + w))
        y1 = min(self.height, int(y + h))
        if x1 <= x0 or y1 <= y0:
            return
        row = self.color(rgb) * (x1 - x0)      # one whole row at once: fast
        for yy in range(y0, y1):
            offset = yy * self.line + x0 * 4
            self.buf[offset:offset + len(row)] = row

    def fill(self, rgb):                       # replaces screen.fill
        self.fill_rect(0, 0, self.width, self.height, rgb)

    def circle(self, cx, cy, radius, rgb):     # replaces pygame.draw.circle
        cx, cy, radius = int(cx), int(cy), int(radius)
        for dy in range(-radius, radius + 1):
            half = int(math.sqrt(radius * radius - dy * dy))
            self.fill_rect(cx - half, cy + dy, 2 * half + 1, 1, rgb)

    def copy_from(self, other):                # replaces blit of a full layer
        self.buf[:] = other.buf                # same size: one memory copy

    def present(self, win):                    # replaces pygame.display.flip
        self.m.mlx_put_image_to_window(self.mlx, win, self.img, 0, 0)
```

> **Speed in Python:** never loop over single pixels for large areas. `fill_rect`
> writes one whole row per step, and `copy_from` copies the whole screen in one
> step. That keeps the game fast.

### 5.2 Walls: replaces `draw.line`, `smoothscale` and `SRCALPHA`

- **`draw.line`.** Every wall in this maze is perfectly horizontal or vertical,
  so a thick line is just a rectangle:

  ```python
  def thick_line(canvas, start, end, thickness, rgb):
      """Straight wall from start to end (same x or same y)."""
      (x1, y1), (x2, y2) = start, end
      half = thickness / 2
      left, right = min(x1, x2), max(x1, x2)
      top, bottom = min(y1, y2), max(y1, y2)
      canvas.fill_rect(left - half, top - half,
                       right - left + thickness, bottom - top + thickness, rgb)
  ```

  The round joints keep using circles: `canvas.circle(x, y, t // 2, rgb)`.

- **The glow** used `SRCALPHA` and `smoothscale`, and neither exists in MLX.
  Transparency over a black background is the same as a darker colour, so it can
  be computed once:

  ```python
  # glow colour (0, 40, 255) at alpha 60 over black -> (c * 60 / 255)
  wall_glow_color = (0, 9, 60)
  ```

  Draw `thick_line(..., t * 3, wall_glow_color)` first, then the walls on top. You
  get a halo with no blur.

- **Building the walls only once.** Walls never change during a level, so draw
  them once into a `walls` Canvas when the level loads. Each frame then does
  `frame.copy_from(walls)` and draws the gums and sprites on top.

### 5.3 `Sprite`: replaces `image.load`, `scale`, `rotate`, `get_rect` and transparent `blit`

`mlx_put_image_to_window` can only put a whole image on the window, and it can't
place it inside our frame buffer. So sprites are kept as plain Python pixel lists
and copied into the frame, skipping the transparent pixels.

```python
class Sprite:
    """Pixels of an image; None means transparent."""

    def __init__(self, rows):
        self.rows = rows                       # rows[y][x] = 4 bytes or None
        self.height = len(rows)
        self.width = len(rows[0])

    @classmethod
    def from_xpm(cls, m, mlx_ptr, path):       # replaces pygame.image.load
        img, w, h = m.mlx_xpm_file_to_image(mlx_ptr, path)
        buf, bpp, line, endian = m.mlx_get_data_addr(img)
        rows = []
        for y in range(h):
            row = []
            for x in range(w):
                px = bytes(buf[y * line + x * 4: y * line + x * 4 + 4])
                row.append(None if px == TRANSPARENT else px)
            rows.append(row)
        m.mlx_destroy_image(mlx_ptr, img)
        return cls(rows)

    def scaled(self, size):                    # replaces transform.scale
        """Nearest neighbour: keeps the pixel-art look."""
        return Sprite([
            [self.rows[y * self.height // size][x * self.width // size]
             for x in range(size)]
            for y in range(size)
        ])

    def rotated_ccw(self):                     # replaces transform.rotate(img, 90)
        n = self.width                         # sprites are square
        return Sprite([[self.rows[x][n - 1 - y] for x in range(n)]
                       for y in range(n)])

    def swap_red_blue(self):                   # replaces copy() + get_at / set_at
        return Sprite([[None if p is None else bytes((p[2], p[1], p[0], p[3]))
                        for p in row] for row in self.rows])


def blit_sprite(canvas, sprite, center_x, center_y):
    """Replaces screen.blit(img, img.get_rect(center=(x, y)))."""
    left = int(center_x) - sprite.width // 2
    top = int(center_y) - sprite.height // 2
    for dy, row in enumerate(sprite.rows):
        y = top + dy
        if not 0 <= y < canvas.height:
            continue
        for dx, px in enumerate(row):
            x = left + dx
            if px is not None and 0 <= x < canvas.width:
                offset = y * canvas.line + x * 4
                canvas.buf[offset:offset + 4] = px
```

How the current code maps onto it:

```python
# pygame rotate angles: LEFT = 0, DOWN = 90, RIGHT = 180, UP = 270 (counter-clockwise)
base = Sprite.from_xpm(m, mlx, "assets/1.xpm").scaled(size)
down = base.rotated_ccw()
right = down.rotated_ccw()
up = right.rotated_ccw()
weak_ghost = ghost.swap_red_blue()             # same blue ghost as now
```

> **Check `TRANSPARENT` once.** Load an XPM, print the 4 bytes of a pixel you
> know is transparent, and set `TRANSPARENT` to that value. It depends on the MLX
> version.

### 5.4 Text: replaces `font.Font`, `render`, `get_rect` and `get_linesize`

MLX can't load `.ttf` or `.otf` files. There are two allowed options.

**Option A, simplest: `mlx_string_put`.** It writes text straight onto the window
with an X11 font. Call it **after** `present()`, otherwise the frame image covers
the text.

```python
CHAR_W, CHAR_H = 6, 13      # size of the default X11 font: measure it once

def draw_text_centered(m, mlx_ptr, win, cx, cy, text, rgb):
    """Replaces blit(font.render(text), text.get_rect(center=(cx, cy)))."""
    color = (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]   # 0xRRGGBB
    x = int(cx - len(text) * CHAR_W / 2)
    y = int(cy + CHAR_H / 2)
    m.mlx_string_put(mlx_ptr, win, x, y, color, text)
```

To get bigger text, `mlx_set_font(mlx, win, "<X11 font name>")` picks another
font installed on the system. You'll lose the arcade fonts.

**Option B, keeps the arcade look: a pixel font.** Each letter is a small grid
drawn with `fill_rect`, so it goes into the frame buffer like everything else.

```python
FONT = {   # 5 x 7 grid per letter; add the letters you need
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    # ...
}

def draw_text(canvas, x, y, text, rgb, scale=3):
    for i, ch in enumerate(text.upper()):
        for row, bits in enumerate(FONT.get(ch, [])):
            for col, bit in enumerate(bits):
                if bit == "1":
                    canvas.fill_rect(x + (i * 6 + col) * scale,
                                     y + row * scale, scale, scale, rgb)
```

`get_linesize()` becomes `7 * scale + spacing`, and a text's width is
`len(text) * 6 * scale`.

**Recommendation:** use Option A first to get everything working, then switch to
Option B later if you want the arcade look back.

### 5.5 `Rect` and `Vec2`: replace `pygame.Rect` and `pygame.math.Vector2`

These are just maths, so they're easy to write ourselves.

```python
import math
from dataclasses import dataclass


@dataclass
class Rect:                                    # replaces pygame.Rect
    x: int
    y: int
    w: int
    h: int

    @classmethod
    def centered(cls, cx, cy, w, h):
        return cls(int(cx - w // 2), int(cy - h // 2), w, h)

    @property
    def center(self):
        return (self.x + self.w // 2, self.y + self.h // 2)

    def collidepoint(self, point):
        return (self.x <= point[0] < self.x + self.w
                and self.y <= point[1] < self.y + self.h)


@dataclass(frozen=True)
class Vec2:                                    # replaces pygame.math.Vector2
    x: float
    y: float

    def __add__(self, o): return Vec2(self.x + o.x, self.y + o.y)
    def __sub__(self, o): return Vec2(self.x - o.x, self.y - o.y)
    def __mul__(self, k): return Vec2(self.x * k, self.y * k)
    def dot(self, o): return self.x * o.x + self.y * o.y
    def length_squared(self): return self.dot(self)
    def length(self): return math.sqrt(self.length_squared())
    def lerp(self, o, t): return self + (o - self) * t
```

In `move.py`, `Vector2(pos)` becomes `Vec2(*pos)`. A copy like `Vector2(self.pos)`
becomes just `self.pos`, because `Vec2` is frozen and can't change. The menu's
`pygame.Rect(0, 0, w, h)` followed by `.center = (x, y)` becomes
`Rect.centered(x, y, w, h)`.

### 5.6 Time: replaces `pygame.time.get_ticks` and `pygame.time.Clock`

MLX has no timer, so we use Python's own `time` module.

```python
import time

_START = time.monotonic()


def get_ticks():                               # replaces pygame.time.get_ticks
    return int((time.monotonic() - _START) * 1000)


class Clock:                                   # replaces pygame.time.Clock
    def __init__(self):
        self.last = time.monotonic()

    def tick(self, fps):
        wait = 1 / fps - (time.monotonic() - self.last)
        if wait > 0:
            time.sleep(wait)
        self.last = time.monotonic()
```

All the game timing (`MOVE_DELAY`, `GHOST_MOVE_DELAY`, the super power, the death
pause, the sprite sliding) keeps working unchanged, because it only needs
milliseconds.

### 5.7 Window and events: replaces `display`, `event.get` and the `while` loop

This is the biggest structural change. With pygame, **our** `while` loop asks for
events. With MLX, `mlx_loop` owns the loop: it calls our frame function and
delivers input through callbacks.

The trick is to collect the callbacks into a list that looks like
`pygame.event.get()`. `game_frame`, `menu_frame` and `instructions_frame` can
then stay almost the same.

```python
QUIT, KEYDOWN, MOUSEBUTTONDOWN = "QUIT", "KEYDOWN", "MOUSEBUTTONDOWN"

# X11 key codes, which replace pygame.K_*
K_ESCAPE = 0xFF1B
K_LEFT, K_UP, K_RIGHT, K_DOWN = 0xFF51, 0xFF52, 0xFF53, 0xFF54
K_w, K_a, K_s, K_d = ord("w"), ord("a"), ord("s"), ord("d")


class Event:
    def __init__(self, type, key=None, pos=None):
        self.type = type
        self.key = key
        self.pos = pos


class Window:
    def __init__(self, width, height, title):
        self.m = Mlx()                          # the MLX Python wrapper
        self.mlx = self.m.mlx_init()                                # pygame.init
        self.win = self.m.mlx_new_window(self.mlx, width, height, title)  # set_mode
        self.screen = Canvas(self.m, self.mlx, width, height)
        self.events = []
        self.m.mlx_hook(self.win, 2, 1 << 0, self._on_key, None)    # KeyPress
        self.m.mlx_hook(self.win, 17, 0, self._on_close, None)      # window closed
        self.m.mlx_mouse_hook(self.win, self._on_click, None)

    def _on_key(self, keycode, param):
        self.events.append(Event(KEYDOWN, key=keycode))

    def _on_close(self, param):
        self.events.append(Event(QUIT))

    def _on_click(self, button, x, y, param):
        if button == 1:                                             # left click
            self.events.append(Event(MOUSEBUTTONDOWN, pos=(x, y)))

    def get_events(self):                                           # pygame.event.get
        events, self.events = self.events, []
        return events

    def run(self, frame):                       # replaces the while loop
        self.m.mlx_loop_hook(self.mlx, frame, None)
        self.m.mlx_loop(self.mlx)

    def stop(self):                                                 # pygame.quit
        self.m.mlx_loop_end(self.mlx)
```

`GameLoop.entry()` becomes one frame function:

```python
def frame(self, param):
    events = self.window.get_events()
    if any(e.type == QUIT for e in events):
        self.window.stop()
        return
    # ... same MENU / GAME / INSTRUCTIONS code as now ...
    self.window.screen.present(self.window.win)                     # flip
    # mlx_string_put text goes here, after present (Option A)
    self.clock.tick(60)
```

For the menu, a click's position comes with the event (`event.pos`), so
`pygame.mouse.get_pos()` is no longer needed for clicks. Hover colours can use
`mlx_mouse_get_pos`.

> **Check the callback signatures.** The arguments of the `mlx_hook`,
> `mlx_mouse_hook` and `mlx_loop_hook` callbacks above follow C MLX. The Python
> wrapper may pass them differently.

---

## 6. Order of work

Doing it in this order keeps the game working after every step.

1. **Non-graphical first, while still on pygame.** Add `get_ticks`, `Clock`,
   `Rect` and `Vec2` (5.5, 5.6), and use them everywhere. The game still runs and
   is easy to test.
2. **Delete what isn't needed:** `test.py`, and `entry.py` with its line in
   `Game_loop.py:29`.
3. **Convert the assets** to `.xpm` (section 4).
4. **Window and events:** add `Window` and change `entry()` into `frame()` (5.7).
5. **Drawing:** port `maze_render.py` to `Canvas`, `thick_line` and `Sprite`
   (5.1–5.3).
6. **Menus and text:** port `main_menu.py` and `instructions.py` to `Rect` +
   `fill_rect` + `mlx_string_put` (5.4).
7. **Remove pygame:** delete it from `pyproject.toml` and check that this prints
   **nothing**:

   ```bash
   grep -rn pygame src pac-man.py
   ```

8. **Play several full levels** to check speed and visuals.

---

## 7. Who owns what

| Part | Files | Work |
|---|---|---|
| 🎨 Simulation (drawing) | `maze_render.py`, `move.py`, `main_menu.py`, `instructions.py`, `entry.py` | Almost all of it: steps 1–3, 5 and 6 |
| 🧠🎨 Shared | `Game_loop.py` | Window, events, time and loop: step 4 |
| 🧠 Algorithm | `Maze/`, `player.py`, `move_ghosts.py`, `gosts.py`, `Parsing/` | **Nothing to change:** these files don't use pygame |

The game logic only needs a millisecond clock, so it doesn't care which graphics
library draws it.
