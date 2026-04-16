"""Scoring targets: StandupTarget, DropTarget, BonusLane, Slingshot."""

from __future__ import annotations

import math
import pymunk

from settings import CT, WHITE, to_screen, GREEN, RED, CYAN, YELLOW, ORANGE


# ---------------------------------------------------------------------------
# Standup target
# ---------------------------------------------------------------------------

class StandupTarget:
    """Flat solid target — scores on hit, flashes briefly."""

    HALF_LEN       = 18
    THICKNESS      = 4
    FLASH_DURATION = 0.20
    COLOR_IDLE     = GREEN
    COLOR_FLASH    = (180, 255, 180)

    def __init__(self, world, position: tuple, target_id: str,
                 angle_deg: float = 90, points: int = 250) -> None:
        self.id     = target_id
        self.center = position
        self.points = points
        self._flash = 0.0

        self._body = pymunk.Body(body_type=pymunk.Body.STATIC)
        self._body.position = position

        a = math.radians(angle_deg)
        p1 = (-math.cos(a) * self.HALF_LEN, -math.sin(a) * self.HALF_LEN)
        p2 = ( math.cos(a) * self.HALF_LEN,  math.sin(a) * self.HALF_LEN)

        self._shape = pymunk.Segment(self._body, p1, p2, self.THICKNESS)
        self._shape.elasticity     = 0.6
        self._shape.friction       = 0.4
        self._shape.collision_type = CT.STANDUP_TARGET

        world.add(self._body, self._shape)

    @property
    def shape(self) -> pymunk.Segment:
        return self._shape

    def hit(self) -> None:
        self._flash = self.FLASH_DURATION

    def update(self, dt: float) -> None:
        self._flash = max(0.0, self._flash - dt)

    def draw(self, surface) -> None:
        import pygame
        a = to_screen((self._body.position.x + self._shape.a.x,
                       self._body.position.y + self._shape.a.y))
        b = to_screen((self._body.position.x + self._shape.b.x,
                       self._body.position.y + self._shape.b.y))
        color = self.COLOR_FLASH if self._flash > 0 else self.COLOR_IDLE
        pygame.draw.line(surface, color, a, b, self.THICKNESS * 2 + 2)
        # Score label
        font = pygame.font.SysFont("Arial", 10)
        lbl  = font.render(f"{self.points}", True, WHITE)
        cx, cy = to_screen(self._body.position)
        surface.blit(lbl, (cx - lbl.get_width() // 2, cy - 22))


# ---------------------------------------------------------------------------
# Drop target
# ---------------------------------------------------------------------------

class DropTarget:
    """Solid target that folds down when hit; resets automatically."""

    HALF_LEN       = 16
    THICKNESS      = 4
    RESET_DELAY    = 5.0   # seconds before it resets
    COLOR_ACTIVE   = ORANGE
    COLOR_DOWN     = (80, 40, 0)
    FLASH_DURATION = 0.15

    def __init__(self, world, position: tuple, target_id: str,
                 angle_deg: float = 90, points: int = 500) -> None:
        self.id     = target_id
        self.center = position
        self.points = points
        self._flash      = 0.0
        self._reset_timer: float | None = None   # counting down to reset
        self._world = world

        self._body = pymunk.Body(body_type=pymunk.Body.STATIC)
        self._body.position = position

        a = math.radians(angle_deg)
        p1 = (-math.cos(a) * self.HALF_LEN, -math.sin(a) * self.HALF_LEN)
        p2 = ( math.cos(a) * self.HALF_LEN,  math.sin(a) * self.HALF_LEN)

        self._shape = pymunk.Segment(self._body, p1, p2, self.THICKNESS)
        self._shape.elasticity     = 0.4
        self._shape.friction       = 0.3
        self._shape.collision_type = CT.DROP_TARGET

        world.add(self._body, self._shape)

    @property
    def shape(self) -> pymunk.Segment:
        return self._shape

    @property
    def active(self) -> bool:
        return not self._shape.sensor

    def hit(self) -> None:
        if not self.active:
            return
        self._shape.sensor   = True   # ghost — ball passes through
        self._flash          = self.FLASH_DURATION
        self._reset_timer    = self.RESET_DELAY

    def update(self, dt: float) -> None:
        self._flash = max(0.0, self._flash - dt)
        if self._reset_timer is not None:
            self._reset_timer -= dt
            if self._reset_timer <= 0:
                self._shape.sensor = False   # solid again
                self._reset_timer  = None

    def draw(self, surface) -> None:
        import pygame
        a = to_screen((self._body.position.x + self._shape.a.x,
                       self._body.position.y + self._shape.a.y))
        b = to_screen((self._body.position.x + self._shape.b.x,
                       self._body.position.y + self._shape.b.y))
        if not self.active:
            color = self.COLOR_DOWN
        elif self._flash > 0:
            color = (255, 200, 100)
        else:
            color = self.COLOR_ACTIVE
        pygame.draw.line(surface, color, a, b, self.THICKNESS * 2 + 2)
        if self.active:
            font = pygame.font.SysFont("Arial", 10)
            lbl  = font.render(f"{self.points}", True, WHITE)
            cx, cy = to_screen(self._body.position)
            surface.blit(lbl, (cx - lbl.get_width() // 2, cy - 22))
        elif self._reset_timer is not None:
            font = pygame.font.SysFont("Arial", 9)
            lbl  = font.render(f"{self._reset_timer:.1f}", True, (120, 80, 40))
            cx, cy = to_screen(self._body.position)
            surface.blit(lbl, (cx - lbl.get_width() // 2, cy - 20))


# ---------------------------------------------------------------------------
# Bonus lane sensor
# ---------------------------------------------------------------------------

class BonusLane:
    """Horizontal sensor near the top wall — scores when ball passes through."""

    FLASH_DURATION = 0.25
    COLOR_IDLE     = (50, 50, 150)
    COLOR_FLASH    = CYAN
    THICKNESS      = 6

    def __init__(self, world, x1: float, x2: float, y: float,
                 lane_id: str, points: int = 200) -> None:
        self.id     = lane_id
        self.points = points
        self._flash = 0.0
        self._p1    = (x1, y)
        self._p2    = (x2, y)

        body = pymunk.Body(body_type=pymunk.Body.STATIC)
        shape = pymunk.Segment(body, (x1, y), (x2, y), self.THICKNESS)
        shape.sensor         = True
        shape.collision_type = CT.RAMP_ENTRY   # reuse an unused CT slot

        world.add(body, shape)
        self._shape = shape

    @property
    def shape(self) -> pymunk.Segment:
        return self._shape

    def hit(self) -> None:
        self._flash = self.FLASH_DURATION

    def update(self, dt: float) -> None:
        self._flash = max(0.0, self._flash - dt)

    def draw(self, surface) -> None:
        import pygame
        a = to_screen(self._p1)
        b = to_screen(self._p2)
        color = self.COLOR_FLASH if self._flash > 0 else self.COLOR_IDLE
        pygame.draw.line(surface, color, a, b, self.THICKNESS)
        font = pygame.font.SysFont("Arial", 10)
        lbl  = font.render(f"{self.points}", True, color)
        mid  = ((a[0] + b[0]) // 2, a[1] - 14)
        surface.blit(lbl, (mid[0] - lbl.get_width() // 2, mid[1]))


# ---------------------------------------------------------------------------
# Slingshot kicker
# ---------------------------------------------------------------------------

class Slingshot:
    """Wraps an existing wall segment — kicks ball outward and scores."""

    FLASH_DURATION = 0.10
    KICK_IMPULSE   = 250
    COLOR_IDLE     = (100, 60, 160)
    COLOR_FLASH    = (200, 120, 255)
    THICKNESS      = 5

    def __init__(self, world, p1: tuple, p2: tuple,
                 sling_id: str, points: int = 50) -> None:
        self.id     = sling_id
        self.points = points
        self._flash = 0.0
        self._p1    = p1
        self._p2    = p2
        # midpoint normal for kick direction
        mx = (p2[0] - p1[0])
        my = (p2[1] - p1[1])
        length = math.hypot(mx, my) or 1
        # perpendicular (inward kick — rotate 90° CCW)
        self._normal = (-my / length, mx / length)

        body = pymunk.Body(body_type=pymunk.Body.STATIC)
        shape = pymunk.Segment(body, p1, p2, self.THICKNESS)
        shape.elasticity     = 1.2
        shape.friction       = 0.0
        shape.collision_type = CT.RAMP_EXIT   # reuse unused CT slot

        world.add(body, shape)
        self._shape = shape

    @property
    def shape(self) -> pymunk.Segment:
        return self._shape

    @property
    def normal(self) -> tuple:
        return self._normal

    def hit(self) -> None:
        self._flash = self.FLASH_DURATION

    def update(self, dt: float) -> None:
        self._flash = max(0.0, self._flash - dt)

    def draw(self, surface) -> None:
        import pygame
        a = to_screen(self._p1)
        b = to_screen(self._p2)
        color = self.COLOR_FLASH if self._flash > 0 else self.COLOR_IDLE
        pygame.draw.line(surface, color, a, b, self.THICKNESS * 2)
