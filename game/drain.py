"""Drain sensor — detects when a ball exits the bottom of the table."""

from __future__ import annotations

import pymunk

from settings import CT
from game.physics_world import BallDrainEvent


class Drain:
    """A thin horizontal sensor just below the flippers."""

    def __init__(self, world, x_start: float, x_end: float, y: float) -> None:
        self._world = world
        self.body = pymunk.Body(body_type=pymunk.Body.STATIC)
        self.shape = pymunk.Segment(self.body, (x_start, y), (x_end, y), 2)
        self.shape.collision_type = CT.DRAIN
        self.shape.sensor = True  # ghost — no physical collision, only event

        world.add(self.body, self.shape)

        # Register collision handler: ball hits drain → enqueue event
        world.add_collision_handler(
            CT.BALL, CT.DRAIN,
            begin=self._on_ball_drain,
            data=world.event_queue,
        )

    @staticmethod
    def _on_ball_drain(arbiter: pymunk.Arbiter, space, data) -> None:
        ball_body = arbiter.shapes[0].body
        data.append(BallDrainEvent(ball_body=ball_body))

    def remove(self) -> None:
        self._world.remove(self.body, self.shape)
