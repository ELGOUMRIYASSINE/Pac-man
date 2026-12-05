# Pac-Man: what was fixed and why

This file lists every bug that was fixed, what caused it, and the code that
fixes it. Each fix is tagged with the part of the project it belongs to:

| Tag | Meaning | Main files |
|---|---|---|
| 🧠 **ALGORITHM** | Game logic and data: cells, positions, rules, ghost decisions, score | `GameEngine/`, `Maze/` |
| 🎨 **SIMULATION** | Pixels: sprites, animation, drawing, screen | `rendering/` |
| 🧠🎨 **BOTH** | The bug came from how the two parts work together | both |

---

## The main idea: logic and pixels were out of sync

Most of the bugs have the same cause. The game has **two positions** for each
character:

```
LOGIC position  (cell)    jumps to the next cell instantly
SPRITE position (pixels)  slides there over 200 ms (player) or 400 ms (ghost)
```

The old code decided what happens from the **logic** position, but the player
sees the **sprite**. For up to 400 ms the two disagree, and that caused the
early deaths, the pass-throughs and the gums vanishing too early.

**The new rule:** the logic decides where each character goes, and the sprites
decide when they actually meet. `game_frame` now always runs in this order:

```python
# 1) logic: decide the next cells
self.step_player(now, data)
self.end_expired_power(now)
self.step_ghosts(now, data)
self.sync_ghost_cells()
# 2) pixels: slide the sprites towards those cells
self.maze_render.update_entities(now)
# 3) what the player sees decides what happens
self.eat_when_arrived(now, data)
self.check_collision(now, data)
```

---

## Collisions

### 1. Ghosts ate the player before they touched: 🧠🎨 BOTH

**Cause:** `move_player` killed the player the moment the logic position
entered a ghost's cell, while the sprites were still a full cell apart.

```python
# old code, repeated 4 times in player.py
elif maze[y][x].has_ghost and not player.super_power:
    player.dead = True
```

**Fix:**
- 🧠 `move_player` now only moves. Nobody dies inside it.
- 🎨 Only `GameLoop.check_collision` can kill the player, and it measures the
  real distance between the two sprites in pixels.

### 2. The player sometimes passed through ghosts: 🎨 SIMULATION

**Cause:** when a player and a ghost walk towards each other they **swap
cells**. They never share a cell, so `ghost.position != player.position` stayed
true and the collision check was skipped.

```
frame 1:   P→ ←G      cells A, B
frame 2:   G  P       cells B, A: never the same cell, no collision
```

**Fix:** the check no longer looks at cells. It also tests the whole movement
of the frame instead of only the end positions, so a slow frame can't make two
sprites jump over each other.

```python
# src/rendering/move.py
def closest_distance(a_from, a_to, b_from, b_to) -> float:
    gap = a_from - b_from
    closing = (a_to - a_from) - (b_to - b_from)
    speed = closing.length_squared()
    t = 0.0 if speed == 0 else max(0.0, min(1.0, -gap.dot(closing) / speed))
    return (gap + closing * t).length()
```

```python
# src/GameEngine/Game_loop.py, check_collision
distance = closest_distance(
    player_mover.previous, player_mover.pos,
    ghost_mover.previous, ghost_mover.pos,
)
if distance >= limit:
    continue
```

**Can they collide through a wall?** No. `limit` is 0.5 cell and sprites only
walk along cell centres, so two sprites separated by a wall are always at least
1 cell apart.

### 3. Some ghost and player states had no collision at all: 🧠 ALGORITHM

**Cause:** the old rule only covered two of the four combinations. With super
power on and a ghost that wasn't weak (or the opposite), nothing happened and
the player walked through it.

```python
# old
if self.player.super_power and ghost.weak: ...       # eat
elif not ghost.weak and not self.player.super_power: ...  # die
```

**Fix:** each ghost has one state, and it alone decides the result.

```python
if ghost.weak:
    self.player.score += data.get_ghostpoint()
    ghost.eaten = True
    ghost.respawn_at = now + self.GHOST_RESPAWN_MS
else:
    self.player.dead = True
    return
```

### 4. Two ghosts on one cell: one sprite froze: 🎨 SIMULATION

**Cause:** the renderer found ghosts through `cell.ghost_id`, and a cell can
only hold one id. The second ghost stopped being updated, so its sprite stayed
behind while its logic kept moving. This also caused "invisible" deaths and
pass-throughs.

**Fix:** the renderer reads `ghost.position` directly from the ghost objects.

```python
# src/rendering/maze_render.py
def update_entities(self, now):
    self.player_mover.set_target(self._center(*self.player.position), now)
    self.player_mover.update(now)
    for ghost in self.ghost_list:
        if ghost.eaten:
            continue
        mover = self.ghosts[ghost.id]
        mover.set_target(self._center(*ghost.position), now)
        mover.update(now)
```

---

## Respawn

### 5. An eaten ghost stayed on the screen: 🎨 SIMULATION

**Cause:** the renderer kept the ghost's last position and kept drawing it.

**Fix:** `draw_content` skips any ghost with `ghost.eaten` set.

### 6. Eaten ghosts came back on the spot when the power ended: 🧠 ALGORITHM

**Cause:** when the power ended, the code set `ghost.eaten = False` without
moving the ghost home and ignored its respawn timer. It could reappear right
next to the player and kill them.

**Fix:** only `step_ghosts` brings a ghost back, using its timer, and always at
its home cell.

### 7. Sprites slid through walls after a respawn: 🎨 SIMULATION

**Cause:** a respawn is a teleport, but `Mover` animated it like a normal step,
so the sprite crossed the whole maze in 200–400 ms.

**Fix:** a new `Mover.snap()` moves the sprite with no animation.

```python
def snap(self, pos, now: int) -> None:
    """Teleport with no sliding (respawn): never crosses the walls."""
    self.start = Vector2(pos)
    self.target = Vector2(pos)
    self.pos = Vector2(pos)
    self.previous = Vector2(pos)
    self.t0 = now - self.duration
```

### 8. Every death generated a whole new maze and left state behind: 🧠 ALGORITHM

**Cause:** a death called `Maze.creat_cells`, which builds a complete new maze,
and then threw that maze away just to reset the ghosts. `eaten`, `weak` and the
super power weren't reset at all.

**Fix:** a `respawn()` method keeps the same maze and gums and resets everyone
through `Ghost.reset()`.

```python
# src/GameEngine/gosts.py
def reset(self) -> None:
    """Back to the spawn cell, dangerous and visible."""
    self.position = self.home
    self.weak = False
    self.eaten = False
    self.respawn_at = 0
    self.previous = None
    self.neighboars = []
```

### 9. The player teleported instantly on death: 🎨 SIMULATION

**Fix:** the game freezes for `DEATH_PAUSE_MS` (800 ms) so the player sees what
happened, and the lives counter drops immediately.

### 10. A ghost could respawn on top of the player: 🧠 ALGORITHM

**Fix:** a ghost waits while the player is within `GHOST_SAFE_CELLS` (2 cells)
of its home.

### 11. A new level started with old ghost states: 🧠 ALGORITHM

**Cause:** `load_level` didn't reset `eaten`, so a ghost eaten at the end of a
level stayed gone in the next one.

**Fix:** `creat_cells` calls `ghost.reset()` on every ghost.

---

## Gums, super power and levels

### 12. Gums disappeared before Pac-Man reached them: 🧠🎨 BOTH

**Cause:** the same sync problem as bug 1. Gums were eaten when the step
started, with the sprite still a full cell away.

**Fix:** 🧠 eating moved to its own `MovePlayer.eat_cell()`, and 🎨 it's called
only when the sprite is halfway to the cell.

```python
def eat_when_arrived(self, now, data):
    progress = self.maze_render.player_mover.progress(now)
    if progress < self.EAT_AT_PROGRESS:
        return
    ...
```

### 13. The super power never ended while the player stood still: 🧠 ALGORITHM

**Cause:** the timer was only checked inside the player's step code.

**Fix:** `end_expired_power(now)` runs every frame.

### 14. Winning the last level crashed the game: 🧠 ALGORITHM

**Cause:** `player.level < 10` was hard-coded, so finishing the last level asked
for a level that doesn't exist (`IndexError`), and `"END"` could never happen.

**Fix:** the check uses the real level count.

```python
if player.level + 1 >= data.get_level_count():
    return "END"
```

### 15. The player could spawn sealed inside the "42": 🧠 ALGORITHM

**Cause:** on 20×20 mazes the centre cell is part of the closed "42" pattern. The
player couldn't move, no ghost could find a path, and the level couldn't be won.

**Fix:** `Maze._open_cell_near()` picks the closest cell that isn't sealed.

### 16. Eaten ghosts weren't counted correctly: 🧠 ALGORITHM

**Cause:** ghost points were hard-coded to 200, ignoring `gost_points` in the
config, and kept in a hidden `edible_score` because finishing a level depended
on `score == required_score`.

**Fix:** a level ends when **no gum is left**, so ghost points can go straight
into the visible score.

```python
if any(cell.gum or cell.supgum for row in maze for cell in row):
    return "CON"
```

### 17. Level 1 ignored `player_lives` from the config: 🧠 ALGORITHM

**Fix:** a new game now uses `Player(lives=data.get_lives())` instead of the
default of 6.

---

## Ghost behaviour and controls

### 18. Ghosts could shake between two cells: 🧠 ALGORITHM

**Cause:** "take the neighbour closest to the player" ignores walls, so a ghost
could keep picking cell A, then B, then A again.

**Fix:** ghosts remember `ghost.previous` and only turn back at a dead end. The
decision also moved out of `game_frame` into `MoveGhost.next_cell()`, next to
the BFS.

### 19. Fleeing depended on the player, not the ghost: 🧠 ALGORITHM

**Fix:** a ghost flees if `ghost.weak` is set, not if `player.super_power` is. A
ghost that respawns during the power is dangerous, so it chases the player.

### 20. Pressing a key too early stopped Pac-Man at the wall: 🧠 ALGORITHM

**Fix:** the key is stored in `next_direction` and used as soon as that way is
open. Pac-Man keeps moving until then, as in the original game.

---

## Drawing

### 21. Slow frames: 🎨 SIMULATION

**Cause:** every frame reloaded the images from disk and recreated the font, the
whole scene was drawn 3 times, and `print()` ran on every menu frame.

**Fix:** images and font load once per level, the scene is drawn once per frame,
and the prints are gone. **Frame cost went from about 12.6 ms to about 2.2 ms**
(measured headless on this machine).

### 22. Weak ghosts looked the same as dangerous ones: 🎨 SIMULATION

**Fix:** weak ghosts are drawn blue, by swapping the red and blue channels of the
sprite. This matters more now, because a respawned ghost can be dangerous while
the others are weak.

### 23. The score covered part of the maze: 🎨 SIMULATION

**Fix:** a `hud_height` band of 40 px above the maze, with the score on the left
and the lives on the right.

### 24. Pac-Man's rotation followed the key, not the movement: 🎨 SIMULATION

**Cause:** the sprite turned on key press, even towards a wall.

**Fix:** a new `player.facing` is set only when a step really happens, and the
rotated images are prepared in advance.

---

## Test results

The same test script ran on the old commit and on the new code, headless, with a
simulated clock.

| Test | Before | After |
|---|---|---|
| Head-on meetings (112 runs): passed through the ghost | **33** | **0** |
| Deaths before the sprites touched | **79 of 79** | **0 of 112** |
| Sprite distance at death (sprite is 37–39 px wide) | 79–162 px | 23–32 px |
| Ghost sharing a cell follows its logic position | off by 79 px | off by 0 px |
| Eaten ghost hidden | no | yes |
| Eaten ghost stays gone when the power ends | no | yes |
| Respawned ghost's distance from home on its first frame | 791 px | 0 px |
| Frames of player sliding after a respawn | 12 | 0 |
| Pac-Man's distance from a gum when it disappears | 79 px | 35 px |
| Power ends while standing still | no | yes |
| Winning the last level | crash | back to menu |
| 20×20 spawn sealed in the "42" | yes | no |
| Eaten state carried into the next level | yes | no |
| Score after eating a ghost (`gost_points` = 65) | 0 | 65 |
| Frame cost | ~12.6 ms | ~2.2 ms |

A bot also played complete games through the real game loop with real key events,
using the real `config.json`. Every frame it checked that nobody crossed a wall
and that no death happened through a wall or from a distance. On the final code
it played 6 games, with **no violations** and no stuck games:

- 5 games won all 10 levels.
- 1 game was a normal loss: the bot lost its 20 lives on the 6th level and the
  game returned to the menu.

An earlier version of the bot got stuck in 3 games, always moving back and forth
to dodge ghosts. All the remaining gums were reachable and everything was still
moving, so the bot was at fault. Once it took short risks when stuck, those same
3 seeds finished all 10 levels.

**Not tested:** all of this ran without a real window (SDL dummy driver), checked
through numbers and screenshots. Nobody has played it by hand yet, so game feel
still needs checking.

---

## Changes your code needs to know about

**Changed functions**

| Function | Before | Now |
|---|---|---|
| `Maze.creat_cells` | returns `maze, score, ghosts, player_pos` | returns `maze, ghosts, player_pos` |
| `MovePlayer.check_level` | `(player, data)` | `(player, data, maze)` |
| `MovePlayer.move_player` | moved, ate and could kill | only moves, returns `True` or `False` |
| `MazeRender.draw` | `draw(move, player)` | `draw()`, after `bind_entities(player, ghosts)` |

**Removed:** `Player.required_score`, `Player.edible_score`, `Player.can_move`

**New:** `MovePlayer.eat_cell`, `MovePlayer.can_move`, `MoveGhost.next_cell`,
`Ghost.reset`, `Ghost.previous`, `Player.facing`, `MetaData.get_level_count`,
`Mover.snap`, `Mover.progress`, `closest_distance`

**Behaviour you may notice**

- A ghost is now worth `gost_points` from the config (65), not 200.
- Level 1 now starts with `player_lives` from the config (20), not 6.
- `pacgum_points` is `-13` in `config.json`. The parser rejects it and uses 13,
  which is why a warning prints at startup.

---

## Known and not changed

- **Ghosts can stack:** ghosts 0 and 2 both follow the shortest path, so they can
  end up on the same cell and look like one ghost.
- **Ghost speed:** ghosts move at half the player's speed (400 ms vs 200 ms per
  cell). This wasn't changed because it's a balance choice. It's set by
  `GHOST_MOVE_DELAY`.
- **Scores:** final scores still aren't saved, and the end of the game just
  returns to the menu without a Game Over or Victory screen.
- **Instructions page:** `assets/instructions.txt` is still placeholder text.
