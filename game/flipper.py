"""Flipper — dynamic body driven by SimpleMotor + RotaryLimitJoint.

Left flipper:  Left Arrow
Right flipper: Right Arrow
"""

from __future__ import annotations

import math

import pymunk

from settings import CT, FLIPPER_COLOR, to_screen

# Gravity naturally returns both flippers to rest:
#   Left  flipper: gravity torque is CW  → drives toward lo (rest = -30°)
#   Right flipper: gravity torque is CCW → drives toward hi (rest = 210°)
# So on release we just kill the motor and let gravity do the work.
# Angular damping on the body absorbs the bounce when it hits the limit.

class Flipper:
    """A single flipper (left or right)."""

    MOTOR_RATE        = 25.0  # rad/s — snap speed when pressing
    RETURN_MAX_FORCE  = 1e8   # N·m  — same as press; direction is correct so no oscillation risk

    def __init__(
        self,
        world,
        pivot: tuple[float, float],
        length: float,
        *,
        side: str,
        rest_angle: float,
        up_angle: float,
    ) -> None:
        self.side = side
        self.rest_angle = rest_angle
        self.up_angle = up_angle

        # --- Anchor (static pivot) ---
        self._anchor = pymunk.Body(body_type=pymunk.Body.STATIC)
        self._anchor.position = pivot

        # --- Flipper body (dynamic, high moment so ball can't push it around) ---
        self.body = pymunk.Body(mass=2, moment=80000)
        self.body.position = pivot
        self.body.angle = rest_angle

        # Shape: fat segment from pivot to tip
        self.shape = pymunk.Segment(self.body, (0, 0), (length, 0.0), 5.0)
        self.shape.elasticity = 0.4
        self.shape.friction = 0.7
        self.shape.collision_type = CT.FLIPPER

        # PinJoint: no translation from pivot
        self._pin = pymunk.PinJoint(self._anchor, self.body, (0, 0), (0, 0))

        # RotaryLimitJoint: clamp between rest and up
        lo = min(rest_angle, up_angle)
        hi = max(rest_angle, up_angle)
        self._limit = pymunk.RotaryLimitJoint(self._anchor, self.body, lo, hi)

        # Motor: high force only while pressing; idle on release so gravity returns flipper
        self._motor = pymunk.SimpleMotor(self._anchor, self.body, 0)
        self._motor.max_force = 0  # starts idle

        world.add(self._anchor, self.body, self.shape, self._pin, self._limit, self._motor)
        self._world = world
        self._length = length

    # ------------------------------------------------------------------

    def press(self) -> None:
        # pymunk 7: positive rate = CW, negative rate = CCW
        self._motor.max_force = 1e8
        if self.side == "left":
            self._motor.rate = -self.MOTOR_RATE   # CCW → up
        else:
            self._motor.rate = self.MOTOR_RATE    # CW  → up

    def release(self) -> None:
        self._motor.max_force = self.RETURN_MAX_FORCE
        if self.side == "left":
            self._motor.rate = self.MOTOR_RATE    # CW  → rest
        else:
            self._motor.rate = -self.MOTOR_RATE   # CCW → rest

    # ------------------------------------------------------------------

    def draw(self, surface) -> None:
        import pygame
        pivot_s = to_screen(self.body.position)
        angle = self.body.angle
        tip_x = self.body.position.x + math.cos(angle) * self._length
        tip_y = self.body.position.y + math.sin(angle) * self._length
        tip_s = to_screen((tip_x, tip_y))
        pygame.draw.line(surface, FLIPPER_COLOR, pivot_s, tip_s, 12)
        pygame.draw.circle(surface, FLIPPER_COLOR, pivot_s, 6)

    def remove(self) -> None:
        self._world.remove(
            self._anchor, self.body, self.shape, self._pin, self._limit, self._motor
        )
