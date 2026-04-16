"""pymunk Space wrapper with fixed-timestep loop and event queue."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Union

import pymunk
import pymunk.pygame_util

from settings import PHYSICS_DT, GRAVITY


# ---------------------------------------------------------------------------
# Game events produced by collision callbacks
# ---------------------------------------------------------------------------

@dataclass
class BallDrainEvent:
    ball_body: pymunk.Body

@dataclass
class BumperHitEvent:
    bumper_id: str
    ball_body: pymunk.Body
    bumper_center: tuple[float, float]
    points: int

@dataclass
class TargetHitEvent:
    target_id: str
    points: int

@dataclass
class DropTargetHitEvent:
    target_id: str
    points: int

@dataclass
class BonusLaneEvent:
    lane_id: str
    points: int

@dataclass
class SlingshotEvent:
    sling_id: str
    ball_body: pymunk.Body
    normal: tuple[float, float]
    points: int

GameEvent = Union[BallDrainEvent, BumperHitEvent, TargetHitEvent,
                  DropTargetHitEvent, BonusLaneEvent, SlingshotEvent]


# ---------------------------------------------------------------------------
# PhysicsWorld
# ---------------------------------------------------------------------------

class PhysicsWorld:
    """Wraps a pymunk Space and drives it at a fixed 240 Hz timestep."""

    def __init__(self) -> None:
        self.space = pymunk.Space()
        self.space.gravity = (0, -GRAVITY)
        self.space.iterations = 20
        self.space.damping = 0.999  # very slight air resistance

        self._accumulator = 0.0
        self.event_queue: deque[GameEvent] = deque()

        # Optional debug draw options (set by caller if desired)
        self.debug_options: pymunk.pygame_util.DrawOptions | None = None

    # ------------------------------------------------------------------
    # Body/shape management
    # ------------------------------------------------------------------

    def add(self, *objects: Any) -> None:
        """Add bodies, shapes, or constraints to the space."""
        self.space.add(*objects)

    def remove(self, *objects: Any) -> None:
        """Remove bodies, shapes, or constraints from the space."""
        self.space.remove(*objects)

    # ------------------------------------------------------------------
    # Collision handler registration
    # ------------------------------------------------------------------

    def add_collision_handler(
        self,
        type_a: int,
        type_b: int,
        *,
        begin: Callable | None = None,
        pre_solve: Callable | None = None,
        post_solve: Callable | None = None,
        separate: Callable | None = None,
        data: Any = None,
    ) -> None:
        self.space.on_collision(
            type_a, type_b,
            begin=begin,
            pre_solve=pre_solve,
            post_solve=post_solve,
            separate=separate,
            data=data,
        )

    # ------------------------------------------------------------------
    # Step
    # ------------------------------------------------------------------

    def step(self, dt: float) -> None:
        """Advance physics by dt seconds using a fixed internal timestep."""
        self._accumulator += dt
        while self._accumulator >= PHYSICS_DT:
            self.space.step(PHYSICS_DT)
            self._accumulator -= PHYSICS_DT

    # ------------------------------------------------------------------
    # Debug draw
    # ------------------------------------------------------------------

    def enable_debug_draw(self, surface) -> None:
        self.debug_options = pymunk.pygame_util.DrawOptions(surface)
        # pymunk debug draw flips Y automatically when this flag is set
        self.debug_options.flags = pymunk.pygame_util.DrawOptions.DRAW_SHAPES

    def debug_draw(self) -> None:
        if self.debug_options:
            self.space.debug_draw(self.debug_options)
