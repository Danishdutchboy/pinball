"""Pinball ball — dynamic rigid body with velocity cap."""

from __future__ import annotations

import pymunk

from settings import (
    BALL_RADIUS, BALL_MASS, MAX_BALL_SPEED, CT,
    BALL_COLOR, to_screen,
)


class Ball:
    def __init__(self, world, position: tuple[float, float]) -> None:
        moment = pymunk.moment_for_circle(BALL_MASS, 0, BALL_RADIUS)
        self.body = pymunk.Body(BALL_MASS, moment)
        self.body.position = position

        self.shape = pymunk.Circle(self.body, BALL_RADIUS)
        self.shape.elasticity = 0.6
        self.shape.friction = 0.4
        self.shape.collision_type = CT.BALL

        # Attach velocity cap callback
        self.body.velocity_func = self._limit_velocity

        world.add(self.body, self.shape)
        self._world = world

    @staticmethod
    def _limit_velocity(body: pymunk.Body, gravity, damping, dt) -> None:
        pymunk.Body.update_velocity(body, gravity, damping, dt)
        speed = body.velocity.length
        if speed > MAX_BALL_SPEED:
            body.velocity = body.velocity * (MAX_BALL_SPEED / speed)

    def remove(self) -> None:
        self._world.remove(self.body, self.shape)

    def draw(self, surface) -> None:
        import pygame
        pos = to_screen(self.body.position)
        pygame.draw.circle(surface, BALL_COLOR, pos, BALL_RADIUS)
        # Small shine dot
        shine = (pos[0] - BALL_RADIUS // 3, pos[1] - BALL_RADIUS // 3)
        pygame.draw.circle(surface, (230, 230, 255), shine, BALL_RADIUS // 4)
