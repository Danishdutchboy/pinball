"""Pop bumper — scores points and kicks the ball outward on contact."""

from __future__ import annotations

import pymunk

from settings import CT, BUMPER_COLOR, YELLOW, WHITE, to_screen

FLASH_COLOR = (255, 255, 100)   # bright yellow when lit


class Bumper:
    RADIUS         = 22
    FLASH_DURATION = 0.12   # seconds to stay lit after a hit

    def __init__(
        self,
        world,
        position: tuple[float, float],
        bumper_id: str,
        points: int = 100,
    ) -> None:
        self.id       = bumper_id
        self.center   = position
        self.points   = points
        self._flash   = 0.0

        self._body = pymunk.Body(body_type=pymunk.Body.STATIC)
        self._body.position = position

        self._shape = pymunk.Circle(self._body, self.RADIUS)
        self._shape.elasticity    = 1.5   # extra bouncy pop
        self._shape.friction      = 0.0
        self._shape.collision_type = CT.BUMPER

        world.add(self._body, self._shape)

    @property
    def shape(self) -> pymunk.Circle:
        return self._shape

    # ------------------------------------------------------------------

    def hit(self) -> None:
        """Call after a collision is confirmed — starts the flash."""
        self._flash = self.FLASH_DURATION

    def update(self, dt: float) -> None:
        self._flash = max(0.0, self._flash - dt)

    def draw(self, surface) -> None:
        import pygame
        pos    = to_screen(self.center)
        lit    = self._flash > 0
        fill   = FLASH_COLOR if lit else BUMPER_COLOR
        ring   = WHITE       if lit else (200, 180, 0)
        pygame.draw.circle(surface, fill, pos, self.RADIUS)
        pygame.draw.circle(surface, ring, pos, self.RADIUS,     3)
        pygame.draw.circle(surface, ring, pos, self.RADIUS - 6, 2)
