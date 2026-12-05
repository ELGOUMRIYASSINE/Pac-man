"""Draw the game screen: walls, gums, Pac-Man, ghosts and the HUD."""

from .move import Mover, Point
from .score_board import ScoreBoard
from .screen import Color, Picture, Screen, ticks
from .sprites import WEAK_BLUE, ghost, ghost_pictures, pacman_frames
from ..GameEngine.gosts import Ghost
from ..GameEngine.player import Player
from ..Maze.Maze import Cell

WALL: Color = (180, 100, 205)
WALL_INSIDE: Color = (0, 0, 0)
GUM: Color = (255, 184, 174)


class MazeRender:
    """Draw one level, and slide the sprites from cell to cell."""

    WALL_SIZE = 10     # wall thickness in pixels
    MARGIN = 10        # free space around the maze
    ANIM_MS = 150      # time between two Pac-Man mouth frames

    def __init__(self, maze: list[list[Cell]], screen: Screen,
                 player_step_ms: int = 200,
                 ghost_step_ms: int = 400) -> None:
        """Compute the sizes, then draw every picture of the level ONCE."""
        self.maze = maze
        self.screen = screen
        self.rows = len(maze)
        self.cols = len(maze[0])
        self.player_step_ms = player_step_ms
        self.ghost_step_ms = ghost_step_ms
        self.hud = ScoreBoard(screen)

        # 1) sizes: square cells, maze centered under the HUD
        free_w = screen.width - 2 * self.MARGIN
        free_h = screen.height - 2 * self.MARGIN - ScoreBoard.HEIGHT
        self.cell = min(free_w / self.cols, free_h / self.rows)
        self.cell_width = self.cell_height = self.cell   # used by GameLoop
        self.left = (screen.width - self.cols * self.cell) / 2
        self.top = (ScoreBoard.HEIGHT
                    + (screen.height - ScoreBoard.HEIGHT
                       - self.rows * self.cell) / 2)

        # 2) pictures, drawn once (drawing pixels is slow, showing is fast)
        self.walls = self.build_walls()
        self.small_gum = self.build_gum(max(2, int(self.cell * 0.06)))
        self.big_gum = self.build_gum(max(3, int(self.cell * 0.15)))
        # sprites fit inside a corridor, so they never cover a wall
        self.sprite_size = max(6, min(64, int(self.cell) - self.WALL_SIZE - 4))
        self.pacman = pacman_frames(self.sprite_size)
        self.ghost_images = ghost_pictures(self.sprite_size)
        self.weak_ghost = ghost(self.sprite_size, WEAK_BLUE)

        # 3) what is on screen
        self.frame = 0                 # Pac-Man mouth: 0 open, 1 closed
        self.last_anim = ticks()
        self.player: Player | None = None
        self.ghost_list: list[Ghost] = []
        self.player_mover: Mover | None = None
        self.ghosts: dict[int, Mover] = {}

    # ---------- positions ----------

    def corner(self, row: int, col: int) -> tuple[int, int]:
        """Pixel of the top-left corner of a cell (a grid point)."""
        return (int(self.left + col * self.cell),
                int(self.top + row * self.cell))
    
    def center(self, row: int, col: int) -> Point:
        """Pixel of the middle of a cell."""
        return (self.left + (col + 0.5) * self.cell,
                self.top + (row + 0.5) * self.cell)

    # ---------- pictures drawn once ----------

    def wall_lines(self) -> set[tuple[tuple[int, int], tuple[int, int]]]:
        """Every wall as (start grid point, end grid point), once each."""
        lines = set()
        for row in range(self.rows):
            for col in range(self.cols):
                cell = self.maze[row][col]
                if cell.North:
                    lines.add(((row, col), (row, col + 1)))
                if cell.South:
                    lines.add(((row + 1, col), (row + 1, col + 1)))
                if cell.West:
                    lines.add(((row, col), (row + 1, col)))
                if cell.Est:
                    lines.add(((row, col + 1), (row + 1, col + 1)))
        return lines

    def build_walls(self) -> Picture:
        """The whole window with the walls: a blue tube, dark inside.

        Every wall is horizontal or vertical, so a thick line is just
        a rectangle. We draw all the blue rectangles first, then all the
        dark ones a bit thinner on top: corners join cleanly.
        """
        picture = Picture(self.screen.width, self.screen.height)
        lines = [(self.corner(*a), self.corner(*b))
                 for a, b in self.wall_lines()]

        for thickness, color in ((self.WALL_SIZE, WALL),
                                 (self.WALL_SIZE - 6, WALL_INSIDE)):
            half = thickness // 2
            for (x1, y1), (x2, y2) in lines:
                picture.rect(min(x1, x2) - half, min(y1, y2) - half,
                             abs(x2 - x1) + thickness,
                             abs(y2 - y1) + thickness, color)
        return picture

    @staticmethod
    def build_gum(radius: int) -> Picture:
        """A small pink disc."""
        size = 2 * radius + 1
        picture = Picture(size, size)
        picture.circle(radius, radius, radius + 0.5, GUM)
        return picture

    # ---------- sprites movement (used by GameLoop) ----------

    def bind_entities(self, player: Player, ghosts: list[Ghost]) -> None:
        """Remember the player and ghosts, and put a Mover on each."""
        self.player = player
        self.ghost_list = ghosts
        self.player_mover = Mover(self.center(*player.position),
                                  self.player_step_ms)
        self.ghosts = {
            g.id: Mover(self.center(*g.position), self.ghost_step_ms)
            for g in ghosts
        }

    def snap_ghost(self, ghost: Ghost, now: int) -> None:
        """Put one ghost at its cell at once."""
        self.ghosts[ghost.id].snap(self.center(*ghost.position), now)

    def snap_all(self, now: int) -> None:
        """Put everybody at their cell at once (after a death)."""
        assert self.player is not None and self.player_mover is not None
        self.player_mover.snap(self.center(*self.player.position), now)
        for g in self.ghost_list:
            self.snap_ghost(g, now)

    def update_entities(self, now: int) -> None:
        """Slide every sprite toward its cell. Call once per frame."""
        assert self.player is not None and self.player_mover is not None
        self.player_mover.set_target(self.center(*self.player.position), now)
        self.player_mover.update(now)
        for g in self.ghost_list:
            if not g.eaten:
                mover = self.ghosts[g.id]
                mover.set_target(self.center(*g.position), now)
                mover.update(now)

    def shift_time(self, ms: int) -> None:
        """After a pause: move every timer forward by the paused time."""
        movers = [self.player_mover, *self.ghosts.values()]
        for mover in movers:
            if mover is not None:
                mover.t0 += ms
        self.last_anim += ms

    # ---------- drawing, every frame ----------

    def put_centered(self, picture: Picture, pos: Point) -> None:
        """Show a picture with its middle at ``pos``."""
        self.screen.put(picture, round(pos[0]) - picture.width // 2,
                        round(pos[1]) - picture.height // 2)

    def draw(self) -> None:
        """Draw one frame of the game, from the back to the front."""
        assert self.player is not None and self.player_mover is not None
        now = ticks()
        if now - self.last_anim >= self.ANIM_MS:      # mouth animation
            self.frame = 1 - self.frame
            self.last_anim = now

        self.screen.clear()
        self.screen.put(self.walls, 0, 0)           # 1) walls
        for row in range(self.rows):                  # 2) gums
            for col in range(self.cols):
                cell = self.maze[row][col]
                if cell.supgum:
                    self.put_centered(self.big_gum, self.center(row, col))
                elif cell.gum:
                    self.put_centered(self.small_gum, self.center(row, col))
        for g in self.ghost_list:                     # 3) ghosts
            if not g.eaten:
                image = self.ghost_images[g.id % len(self.ghost_images)]
                if g.weak:
                    image = self.weak_ghost
                self.put_centered(image, self.ghosts[g.id].pos)
        frames = self.pacman[self.player.facing]      # 4) Pac-Man
        self.put_centered(frames[self.frame], self.player_mover.pos)
        self.hud.draw(self.player.score, self.player.level,  # 5) HUD
                      self.player.lives)
