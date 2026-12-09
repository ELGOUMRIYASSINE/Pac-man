from typing import Literal
from .player import Move, Player, MovePlayer
from ..rendering.end_screen import game_over_screen, victory_screen
from ..rendering.maze_render import MazeRender
from ..rendering.move import closest_distance
from ..rendering.pause_menu import PauseMenu
from ..rendering.heightscores import Hightscores
from ..rendering.screen import Event, Screen, ticks
from .move_ghosts import Ghost, MoveGhost
from ..Maze.Maze import Cell, Maze
from ..rendering.main_menu import MainMenu
from ..rendering.instructions import Instructions
import sys
from ..metadata import MetaData


class GameLoop:
    """Run the game loop and coordinate its gameplay systems."""

    MOVE_DELAY = 200  # ms between player steps
    GHOST_MOVE_DELAY = 300 # ms between ghost steps
    GHOST_RESPAWN_MS = 4000
    DEATH_PAUSE_MS = 1000  # freeze after a death: the player sees what happened
    # Sprites are 0.8 cell wide, so they visibly overlap at 0.5 cell. It must
    # stay below 1.0: sprites separated by a wall are always 1 cell apart.
    COLLISION_LIMIT = 0.5
    EAT_AT_PROGRESS = 0.5  # gums are eaten when the sprite is half way there
    GHOST_SAFE_CELLS = 2   # no respawn this close to the player

    def __init__(self) -> None:
        """Initialize the window, game systems, and starting state."""
        self.screen = Screen(1200, 740, "Pac man")
        self.ghosts: list[Ghost] = [Ghost(id=x) for x in range(4)]
        self.screen_state = "MENU"
        self.menu = MainMenu(self.screen)
        self.instructions = Instructions(self.screen)
        self.pause_menu = PauseMenu(self.screen)
        self.high_scores =  Hightscores(self.screen)
        self.game_over = game_over_screen(self.screen)
        self.victory = victory_screen(self.screen)
        self.paused_at = 0
        self.moving = MovePlayer()
        self.ghost_ai = MoveGhost()
        self.direction: Move | None = None
        self.next_direction: Move | None = None
        self.last_move = 0
        self.last_ghost_moves = [0 for _ in self.ghosts]
        self.maze: list[list[Cell]] | None = None
        self.maze_render: MazeRender | None = None
        self.player: Player | None = None
        self.player_pos: tuple[int, int] | None = None
        self.level = 0
        self.freeze_until = 0        # > 0 during the pause after a death
        self.after_freeze: Literal["RESPOWN", "LOSE"] | None = None
        self.old_action = "None"
    def key_to_move(self, event: Event) -> Move | None:
        """Translate an arrow or WASD key event into a movement direction."""
        if event.kind != "KEY":
            return None
        key_moves: dict[str, Move] = {
            "UP": "UP",
            "W": "UP",
            "DOWN": "DOWN",
            "S": "DOWN",
            "LEFT": "LEFT",
            "A": "LEFT",
            "RIGHT": "RIGHT",
            "D": "RIGHT",
        }
        return key_moves.get(event.key)

    def start_game(self, data: MetaData) -> None:
        """Reset the player and load the first level."""
        self.level = 0
        self.player = None
        self.load_level(data)
        self.screen_state = "GAME"

    def load_level(self, data: MetaData) -> None:
        """Generate the current level and connect it to the renderer."""
        # should test multiple cases here
        wanted_pos = (
            data.get_height(self.level) // 2,
            data.get_width(self.level) // 2,
        )
        self.maze, self.ghosts, self.player_pos = Maze.creat_cells(
            self.level, data, wanted_pos, self.ghosts
        )
        if self.player is None:  # new game
            self.player = Player(lives=data.get_lives())
        player = self.player
        assert self.player_pos is not None
        player.position = self.player_pos
        player.positiony, player.positionx = self.player_pos
        player.super_power = False
        player.super_until = 0
        player.facing = None

        self.direction = None
        self.next_direction = None
        self.freeze_until = 0
        self.after_freeze = None
        self.update_ghost_movement()
        self.maze_render = MazeRender(
            self.maze, self.screen, self.MOVE_DELAY, self.GHOST_MOVE_DELAY
        )
        assert self.maze_render is not None
        self.maze_render.bind_entities(player, self.ghosts)

    def menu_frame(self, events: list[Event], data: MetaData) -> None:
        """Process menu input and draw the main menu."""
        action = self.menu.clicked(events)
        if action == "PLAY":
            self.start_game(data)
            return
        if action == "EXIT":
            self.screen.stop()
            return
        if action == "INSTRUCTIONS":
            self.screen_state = "INSTRUCTIONS"
            return
        if action == "HIGHSCORES":
            self.screen_state = "HIGHSCORES"
            return
        self.menu.draw()

    def instructions_frame(self, events: list[Event]) -> None:
        """Process instructions-screen input and draw the screen."""
        if self.instructions.clicked(events) == "BACK":
            self.screen_state = "MENU"
            return
        self.instructions.draw()

    def pause_frame(self, events: list[Event]) -> None:
        """Draw the frozen game with the pause box on top of it."""
        action = self.pause_menu.clicked(events)
        if action == "RESUME":
            self.resume_game()
            return
        if action == "MENU":
            self.screen_state = "MENU"
            return
        assert self.maze_render is not None
        self.maze_render.draw()
        self.pause_menu.draw()
    def highscore_frame(self, events, data):
        action = self.high_scores.clicked(events)
        if action == "BACK":
            self.screen_state = "MENU"
            return
        elif action == "PLAY":
            self.start_game(data)
            return
        self.high_scores.draw()

    def end_frame(self, events: list[Event], data: MetaData) -> None:
        """Game Over or Victory screen."""
        screen = self.victory if self.screen_state == "VICTORY" else (
            self.game_over)
        # state = "NORMAL"
        action = screen.clicked(events, self.old_action)
        self.old_action = action
        # print(action)
        # state = "BUTTON"
        if action == "PLAY":
            self.start_game(data)
            return
        if action == "MENU":
            self.screen_state = "MENU"
            return

        screen.draw(self.player.score if self.player else 0, action, events)

    def resume_game(self) -> None:
        """Leave the pause: push every timer forward by the paused time."""
        lost = ticks() - self.paused_at
        player = self.player
        assert player is not None and self.maze_render is not None
        self.last_move += lost
        self.last_ghost_moves = [t + lost for t in self.last_ghost_moves]
        if player.super_power:
            player.super_until += lost
        for ghost in self.ghosts:
            if ghost.eaten:
                ghost.respawn_at += lost
        if self.freeze_until:
            self.freeze_until += lost
        self.maze_render.shift_time(lost)
        self.screen_state = "GAME"

    def check_collision(self, now: int, data: MetaData) -> None:
        """Resolve player-ghost collisions using their rendered positions.

        Logical cells change as soon as a step starts, so they cannot detect
        sprites meeting midway through a step or passing through one another.
        """
        assert self.maze_render is not None
        assert self.player is not None
        render = self.maze_render
        assert render.player_mover is not None
        player_mover = render.player_mover

        limit = (
            min(render.cell_width, render.cell_height) * self.COLLISION_LIMIT
        )
        for ghost in self.ghosts:
            if ghost.eaten:
                continue

            # object of the mover for each ghost
            ghost_mover = render.ghosts[ghost.id]
            distance = closest_distance(
                player_mover.previous, player_mover.pos,
                ghost_mover.previous, ghost_mover.pos,
            )
            if distance >= limit:
                continue
            if ghost.weak:
                self.player.score += data.get_ghostpoint()
                ghost.eaten = True
                ghost.respawn_at = now + self.GHOST_RESPAWN_MS
            else:
                self.player.dead = True
                return

    def add_ghosts_to_cells(self) -> None:
        """Refresh each cell's ghost marker from the current ghost positions."""
        assert self.maze is not None
        for row in self.maze:
            for cell in row:
                cell.has_ghost = False
                cell.ghost_id = None
        for ghost in self.ghosts:
            if ghost.eaten:
                continue
            ghost_row, ghost_col = ghost.position
            self.maze[ghost_row][ghost_col].has_ghost = True
            self.maze[ghost_row][ghost_col].ghost_id = ghost.id

    def update_ghost_movement(self) -> None:
        """Reset the movement timers for all ghosts."""
        now = ticks()
        self.last_ghost_moves = [now for _ in self.ghosts]

    def respawn(self, now: int) -> None:
        """Return the player and ghosts to their start positions."""
        player = self.player
        assert player is not None
        assert self.maze is not None
        assert self.player_pos is not None
        assert self.maze_render is not None
        self.maze[player.positiony][player.positionx].has_player = False
        player.position = self.player_pos
        player.positiony, player.positionx = self.player_pos
        self.maze[player.positiony][player.positionx].has_player = True
        player.dead = False
        player.super_power = False
        player.super_until = 0
        player.facing = None
        self.direction = None
        self.next_direction = None
        for ghost in self.ghosts:
            ghost.reset()
        self.update_ghost_movement()
        self.add_ghosts_to_cells()
        self.maze_render.snap_all(now)

    def player_next_step(self, now: int, data: MetaData) -> None:
        """Apply buffered input and move the player when its timer allows."""
        if now - self.last_move < self.MOVE_DELAY:
            return
        player = self.player
        assert player is not None
        assert self.maze is not None
        if self.next_direction and self.moving.can_move(
            self.next_direction, player, data, self.maze
        ):
            self.direction = self.next_direction
            self.next_direction = None
        if self.direction and self.moving.move_player(
            self.direction, player, data, self.maze
        ):
            self.last_move = now

    def update_ghosts_steps(self, now: int, data: MetaData) -> None:
        """Move ghosts when their timers and respawn conditions allow."""
        player = self.player
        assert player is not None
        assert self.maze is not None
        assert self.maze_render is not None
        maze_size = (data.get_height(self.level), data.get_width(self.level))
        for index, ghost in enumerate(self.ghosts):
            if ghost.eaten:
                gap = (abs(ghost.home[0] - player.positiony)
                       + abs(ghost.home[1] - player.positionx))
                if (
                    now < ghost.respawn_at
                    or gap <= self.GHOST_SAFE_CELLS
                ):
                    continue
                ghost.reset()
                self.maze_render.snap_ghost(ghost, now)
                self.last_ghost_moves[index] = now
            if now - self.last_ghost_moves[index] < self.GHOST_MOVE_DELAY:
                continue
            cell = self.ghost_ai.next_cell(
                ghost, self.maze, maze_size, player.position
            )
            if cell is not None:
                ghost.previous = ghost.position
                ghost.position = cell
                self.last_ghost_moves[index] = now

    def player_eat_gums(self, now: int, data: MetaData) -> None:
        """Collect gum after the player sprite reaches the middle of a cell."""

        assert self.player is not None
        assert self.maze is not None
        assert self.maze_render is not None
        assert self.maze_render.player_mover is not None
        # This gives the player's progress toward the next cell.
        progress = self.maze_render.player_mover.progress(now)

        # check if the player close or far from a gum
        if progress < self.EAT_AT_PROGRESS:
            return

        # A super gum weakens ghosts until the power expires.
        if self.moving.eat_gum(self.player, data, self.maze, now):
            for ghost in self.ghosts:
                if not ghost.eaten:
                    ghost.weak = True
                    ghost.previous = None  # allowed to turn back and run

    def player_power_time(self, now: int) -> None:
        """Expire the player's super power and restore normal ghost behavior."""
        player = self.player
        assert player is not None
        if player.super_power and now >= player.super_until:
            player.super_power = False
            for ghost in self.ghosts:
                ghost.weak = False

    def game_frame(self, events: list[Event], data: MetaData) -> None:
        """Process input and update one frame of gameplay."""
        player = self.player
        if player is None:
            return
        now = ticks()
        for event in events:
            if event.kind == "KEY" and event.key in ("P", "ESCAPE"):
                self.screen_state = "PAUSE"
                self.paused_at = now
                return
            move = self.key_to_move(event)
            if move:
                self.next_direction = move

        if self.freeze_until:
            if now < self.freeze_until:
                return
            self.freeze_until = 0
            if self.after_freeze == "LOSE":
                self.screen_state = "GAME_OVER"
            else:
                self.respawn(now)
            return

        assert self.maze is not None
        assert self.maze_render is not None
        # Choose the player's next direction.
        self.player_next_step(now, data)

        # Expire the player's super power when its timer runs out.
        self.player_power_time(now)

        # Move ghosts when their timers allow it.
        self.update_ghosts_steps(now, data)

        # Refresh the ghost markers in each cell.
        self.add_ghosts_to_cells()

        # slide the sprites towards those cells
        self.maze_render.update_entities(now)

        # Make ghosts weak when the player eats a super gum.
        self.player_eat_gums(now, data)

        # Resolve collisions using the sprites' current positions.
        self.check_collision(now, data)

        result = self.moving.check_level(player, data, self.maze)
        if result == "END":
            self.screen_state = "VICTORY"
        elif result == "NEXT":
            self.level = player.level
            self.load_level(data)
        elif result in ("RESPOWN", "LOSE"):
            player.lives -= 1
            self.after_freeze = result
            self.freeze_until = now + self.DEATH_PAUSE_MS

    def frame(self, events: list[Event], data: MetaData) -> None:
        """One frame: send the input to the current screen, which draws."""
        if any(event.kind == "QUIT" for event in events):
            self.screen.stop()
            return
        state = self.screen_state
        if state == "MENU":
            self.menu_frame(events, data)
        elif state == "INSTRUCTIONS":
            self.instructions_frame(events)
        elif state == "PAUSE":
            self.pause_frame(events)
        elif state in ("GAME_OVER", "VICTORY"):
            self.end_frame(events, data)
        elif state == "HIGHSCORES":
            self.highscore_frame(events, data)
        elif state == "GAME":
            self.game_frame(events, data)
            if self.screen_state == "GAME" and self.maze_render is not None:
                self.maze_render.draw()

    def entry(self, data: MetaData) -> None:
        """Run the application loop until the user closes the game."""
        self.screen.run(lambda events: self.frame(events, data))
        sys.exit()
