"""Static table walls — hard-coded polygon outline for Phase 1.

Coordinates are in pymunk Y-up space (origin = bottom-left of screen).
Later phases will load these from a TOML file via table_loader.py.
"""

from __future__ import annotations

import pymunk

from settings import CT, SCREEN_WIDTH, SCREEN_HEIGHT, WALL_COLOR, to_screen


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _make_segment(
    body: pymunk.Body,
    a: tuple[float, float],
    b: tuple[float, float],
    radius: float = 2.0,
    elasticity: float = 0.55,
    friction: float = 0.4,
) -> pymunk.Segment:
    seg = pymunk.Segment(body, a, b, radius)
    seg.elasticity = elasticity
    seg.friction = friction
    seg.collision_type = CT.WALL
    return seg


# ---------------------------------------------------------------------------
# TableWalls
# ---------------------------------------------------------------------------

class TableWalls:
    """Creates all static boundary segments for the pinball table."""

    # Table geometry constants (physics / Y-up coordinates)
    # The table occupies the full screen width with thin side rails.
    RAIL   = 30          # rail width in px
    TOP    = SCREEN_HEIGHT - 20
    BOTTOM = 60          # bottom-most static geometry (above drain)

    # Flipper lane insets — gap in the bottom wall for the drain
    LEFT_FLIPPER_END  = 210
    RIGHT_FLIPPER_END = 390

    # Angled lower guides (slingshot-style corners)
    LEFT_GUIDE  = [(RAIL, 200), (RAIL + 60, 300)]
    RIGHT_GUIDE = [(SCREEN_WIDTH - RAIL, 200), (SCREEN_WIDTH - RAIL - 60, 300)]

    def __init__(self, world) -> None:
        self._world = world
        self._body = pymunk.Body(body_type=pymunk.Body.STATIC)
        self._segments: list[pymunk.Segment] = []

        self._build()
        world.add(self._body, *self._segments)

    def _add(self, a, b, **kw) -> None:
        self._segments.append(_make_segment(self._body, a, b, **kw))

    def _build(self) -> None:
        R = self.RAIL
        W = SCREEN_WIDTH
        T = self.TOP
        B = self.BOTTOM

        # --- Top wall ---
        self._add((R, T), (W - R, T))

        # --- Left side rail (full height) ---
        self._add((R, B), (R, T))

        # --- Right side rail (full height) ---
        self._add((W - R, B), (W - R, T))

        # --- Bottom gutter walls (left and right of drain opening) ---
        self._add((R, B), (self.LEFT_FLIPPER_END, B))
        self._add((self.RIGHT_FLIPPER_END, B), (W - R, B))


        # --- Inlane guide walls (lane separators beside each flipper) ---
        # Start at flipper pivot height (100) and run UP to the slingshot area.
        # Stopping at y=100 avoids enclosing the corner areas into dead boxes.
        LFE = self.LEFT_FLIPPER_END    # 210  (also the left  flipper pivot x)
        RFE = self.RIGHT_FLIPPER_END   # 390  (also the right flipper pivot x)

        # --- User-placed walls ---
        self._add((210, 110), (100, 150))                 # left  inner slope
        self._add((390, 110), (500, 150))                 # right inner slope (mirror)
        self._add((500, B),   (500, 350))                 # right-side vertical (x=500)
        self._add((500, 350), (535, 375))               # diagonal to right rail
        self._add((535, 300), (535, 600))                 # right inner vertical
        self._add((535, 650), (570, 600))                 # diagonal to right rail
        self._add((535, 650), (570, 700))                 # right outer vertical
        self._add((535, 300), (570, 300))                # horizontal to right rail
        self._add((100, B),   (100, 350))                 # left-side vertical  (mirror x=100)
        self._add((R,   400), (100, 350))                 # diagonal to left rail

    def draw(self, surface) -> None:
        import pygame
        for seg in self._segments:
            a = to_screen(seg.a)
            b = to_screen(seg.b)
            pygame.draw.line(surface, WALL_COLOR, a, b, 4)

    def remove(self) -> None:
        self._world.remove(self._body, *self._segments)
