"""Simple state machine used for game flow control."""

from __future__ import annotations

from enum import Enum, auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame


class GameState(Enum):
    BALL_LAUNCH = auto()
    PLAYING     = auto()
    BALL_LOST   = auto()
    GAME_OVER   = auto()


class State:
    """Base class for a game state. Override the methods you need."""

    def __init__(self, ctx) -> None:
        self.ctx = ctx  # reference to the Game object

    def enter(self) -> None:
        pass

    def exit(self) -> None:
        pass

    def handle_event(self, event) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface) -> None:
        pass


class StateMachine:
    def __init__(self, ctx) -> None:
        self.ctx = ctx
        self._states: dict[GameState, State] = {}
        self._current: State | None = None
        self._current_key: GameState | None = None

    def register(self, key: GameState, state: State) -> None:
        self._states[key] = state

    def transition(self, key: GameState) -> None:
        if self._current:
            self._current.exit()
        self._current_key = key
        self._current = self._states[key]
        self._current.enter()

    @property
    def current_key(self) -> GameState | None:
        return self._current_key

    def handle_event(self, event) -> None:
        if self._current:
            self._current.handle_event(event)

    def update(self, dt: float) -> None:
        if self._current:
            self._current.update(dt)

    def draw(self, surface) -> None:
        if self._current:
            self._current.draw(surface)
