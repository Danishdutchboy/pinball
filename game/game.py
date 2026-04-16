"""Top-level Game class — owns the physics world, table objects, and state machine."""

from __future__ import annotations

import math

import pygame

from settings import (
    BALL_RADIUS,SCREEN_WIDTH, SCREEN_HEIGHT, TABLE_BG,
    CT, to_screen, to_physics,
)
from game.physics_world import (PhysicsWorld, BallDrainEvent, BumperHitEvent,
                                TargetHitEvent, DropTargetHitEvent,
                                BonusLaneEvent, SlingshotEvent)
from game.state_machine import StateMachine, GameState, State
from game.ball import Ball
from game.flipper import Flipper
from game.bumper import Bumper
from game.target import StandupTarget, DropTarget, BonusLane, Slingshot
from game.walls import TableWalls
from game.drain import Drain


# ---------------------------------------------------------------------------
# Geometry constants (physics / Y-up coordinates)
# ---------------------------------------------------------------------------
BALL_START_X = 553                  # between lane guides, slightly left — hits left flipper
BALL_START_Y = 300+BALL_RADIUS     # near top (physics Y-up)

LEFT_FLIPPER_PIVOT  = (210, 100)   # Y-up coords
RIGHT_FLIPPER_PIVOT = (390, 100)


# ---------------------------------------------------------------------------
# State implementations
# ---------------------------------------------------------------------------

class BallLaunchState(State):
    """Ball is sitting in the plunger lane; press Space to launch."""

    def enter(self) -> None:
        self.ctx.spawn_ball()

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            # Give the ball an upward impulse to launch it
            b = self.ctx.ball
            if b:
                b.body.velocity = (0, 1000)
            self.ctx.sm.transition(GameState.PLAYING)

    def draw(self, surface) -> None:
        self.ctx.draw_table(surface)
        font = self.ctx.font_medium
        msg = font.render("Press SPACE to launch", True, (200, 200, 255))
        surface.blit(msg, msg.get_rect(center=(SCREEN_WIDTH // 2, 50)))


class PlayingState(State):
    """Main in-play state."""

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                self.ctx.left_flipper.press()
            elif event.key == pygame.K_RIGHT:
                self.ctx.right_flipper.press()
            elif event.key == pygame.K_SPACE:
                # Emergency respawn if ball gets stuck
                if self.ctx.ball:
                    self.ctx.ball.remove()
                    self.ctx.ball = None
                self.ctx.sm.transition(GameState.BALL_LAUNCH)
        elif event.type == pygame.KEYUP:
            if event.key == pygame.K_LEFT:
                self.ctx.left_flipper.release()
            elif event.key == pygame.K_RIGHT:
                self.ctx.right_flipper.release()

    def update(self, dt: float) -> None:
        self.ctx.world.step(dt)
        import math as _math
        g = self.ctx
        # Tick all animated objects
        for obj in (*g.bumpers, *g.standup_targets, *g.drop_targets,
                    *g.bonus_lanes, *g.slingshots):
            obj.update(dt)
        # Process physics events
        while g.world.event_queue:
            event = g.world.event_queue.popleft()
            if isinstance(event, BallDrainEvent):
                g.on_ball_drain(event)

            elif isinstance(event, BumperHitEvent):
                g.score += event.points
                dx = event.ball_body.position.x - event.bumper_center[0]
                dy = event.ball_body.position.y - event.bumper_center[1]
                dist = _math.hypot(dx, dy) or 1
                event.ball_body.apply_impulse_at_world_point(
                    (dx / dist * 350, dy / dist * 350), event.ball_body.position)
                b = next((b for b in g.bumpers if b.id == event.bumper_id), None)
                if b: b.hit()

            elif isinstance(event, TargetHitEvent):
                g.score += event.points
                t = next((t for t in g.standup_targets if t.id == event.target_id), None)
                if t: t.hit()

            elif isinstance(event, DropTargetHitEvent):
                g.score += event.points
                t = next((t for t in g.drop_targets if t.id == event.target_id), None)
                if t: t.hit()

            elif isinstance(event, BonusLaneEvent):
                g.score += event.points
                l = next((l for l in g.bonus_lanes if l.id == event.lane_id), None)
                if l: l.hit()

            elif isinstance(event, SlingshotEvent):
                g.score += event.points
                event.ball_body.apply_impulse_at_world_point(
                    (event.normal[0] * event.points * 5,
                     event.normal[1] * event.points * 5),
                    event.ball_body.position)
                s = next((s for s in g.slingshots if s.id == event.sling_id), None)
                if s: s.hit()

    def draw(self, surface) -> None:
        self.ctx.draw_table(surface)


class BallLostState(State):
    """Brief pause after the ball drains before respawning."""

    PAUSE = 1.5  # seconds

    def enter(self) -> None:
        self._timer = 0.0
        self.ctx.lives -= 1

    def update(self, dt: float) -> None:
        self._timer += dt
        if self._timer >= self.PAUSE:
            if self.ctx.lives <= 0:
                self.ctx.sm.transition(GameState.GAME_OVER)
            else:
                self.ctx.sm.transition(GameState.BALL_LAUNCH)

    def draw(self, surface) -> None:
        self.ctx.draw_table(surface)
        font = self.ctx.font_medium
        msg = font.render(
            f"Ball lost!  Lives: {self.ctx.lives}", True, (255, 80, 80)
        )
        surface.blit(msg, msg.get_rect(center=(SCREEN_WIDTH // 2, 50)))


class GameOverState(State):
    def enter(self) -> None:
        self._timer = 0.0

    def update(self, dt: float) -> None:
        self._timer += dt

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            self.ctx.reset()
            self.ctx.sm.transition(GameState.BALL_LAUNCH)

    def draw(self, surface) -> None:
        self.ctx.draw_table(surface)
        font_big = self.ctx.font_big
        font_med = self.ctx.font_medium
        msg1 = font_big.render("GAME OVER", True, (255, 60, 60))
        msg2 = font_med.render("Press any key to play again", True, (200, 200, 200))
        surface.blit(msg1, msg1.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30)))
        surface.blit(msg2, msg2.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20)))


# ---------------------------------------------------------------------------
# Game
# ---------------------------------------------------------------------------

class Game:
    TOTAL_LIVES = 3

    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen

        # Fonts
        pygame.font.init()
        self.font_medium = pygame.font.SysFont("Arial", 22)
        self.font_big    = pygame.font.SysFont("Arial", 48, bold=True)
        self.font_small  = pygame.font.SysFont("Arial", 16)

        # Lives / score
        self.lives = self.TOTAL_LIVES
        self.score = 0

        # Physics
        self.world = PhysicsWorld()

        # Table geometry
        self.walls = TableWalls(self.world)
        self.drain = Drain(
            self.world,
            x_start=TableWalls.LEFT_FLIPPER_END,
            x_end=TableWalls.RIGHT_FLIPPER_END,
            y=TableWalls.BOTTOM - 5,
        )
        self._build_flippers()
        self._build_bumpers()
        self._build_targets()

        # Ball (created per-launch)
        self.ball: Ball | None = None

        # State machine
        self.sm = StateMachine(self)
        self.sm.register(GameState.BALL_LAUNCH, BallLaunchState(self))
        self.sm.register(GameState.PLAYING,     PlayingState(self))
        self.sm.register(GameState.BALL_LOST,   BallLostState(self))
        self.sm.register(GameState.GAME_OVER,   GameOverState(self))
        self.sm.transition(GameState.BALL_LAUNCH)

    # ------------------------------------------------------------------
    # Flipper construction
    # ------------------------------------------------------------------

    def _build_flippers(self) -> None:
        L = LEFT_FLIPPER_PIVOT
        R = RIGHT_FLIPPER_PIVOT

        self.left_flipper = Flipper(
            self.world,
            pivot=L,
            length=85,
            side="left",
            rest_angle=math.radians(-30),
            up_angle=math.radians(30),
        )
        self.right_flipper = Flipper(
            self.world,
            pivot=R,
            length=85,
            side="right",
            rest_angle=math.radians(210),
            up_angle=math.radians(150),
        )

    # ------------------------------------------------------------------
    # Bumper construction
    # ------------------------------------------------------------------

    def _build_bumpers(self) -> None:
        # Scattered across the upper field (150 pts each)
        positions = [
            (130, 830),   # top-left
            (450, 800),   # top-right
            (240, 710),   # mid-left
            (350, 660),   # mid-right, higher
            (175, 590),   # lower-left outlier
        ]
        self.bumpers = [
            Bumper(self.world, pos, f"b{i}", points=150)
            for i, pos in enumerate(positions)
        ]
        self._bumper_map = {b.shape: b for b in self.bumpers}

        self.world.add_collision_handler(
            CT.BALL, CT.BUMPER,
            begin=self._on_bumper_hit,
            data={"game": self, "queue": self.world.event_queue},
        )

    def _build_targets(self) -> None:
        # --- 5 standup targets across the mid-field (250 pts) ---
        xs = [100, 175, 255, 335, 415]
        self.standup_targets = [
            StandupTarget(self.world, (x, 530), f"st{i}", angle_deg=90, points=250)
            for i, x in enumerate(xs)
        ]
        self._standup_map = {t.shape: t for t in self.standup_targets}

        self.world.add_collision_handler(
            CT.BALL, CT.STANDUP_TARGET,
            begin=self._on_standup_hit,
            data={"targets": self._standup_map, "queue": self.world.event_queue},
        )

        # --- 3 drop targets near the top (500 pts, reset 5 s) ---
        self.drop_targets = [
            DropTarget(self.world, (190, 870), "dt0", points=500),
            DropTarget(self.world, (300, 870), "dt1", points=500),
            DropTarget(self.world, (410, 870), "dt2", points=500),
        ]
        self._drop_map = {t.shape: t for t in self.drop_targets}

        self.world.add_collision_handler(
            CT.BALL, CT.DROP_TARGET,
            begin=self._on_drop_hit,
            data={"targets": self._drop_map, "queue": self.world.event_queue},
        )

        # --- 3 bonus lane sensors just below the top wall (200 pts) ---
        lane_y = TableWalls.TOP - 30
        self.bonus_lanes = [
            BonusLane(self.world,  50, 155, lane_y, "ln0", points=200),
            BonusLane(self.world, 195, 340, lane_y, "ln1", points=200),
            BonusLane(self.world, 380, 480, lane_y, "ln2", points=200),
        ]
        self._lane_map = {l.shape: l for l in self.bonus_lanes}

        self.world.add_collision_handler(
            CT.BALL, CT.RAMP_ENTRY,
            begin=self._on_lane_hit,
            data={"lanes": self._lane_map, "queue": self.world.event_queue},
        )

        # --- Slingshot kickers on the inner guide diagonals (50 pts) ---
        self.slingshots = [
            Slingshot(self.world, (30, 400),  (100, 350), "sl0", points=50),
            Slingshot(self.world, (500, 350), (535, 375), "sl1", points=50),
        ]
        self._sling_map = {s.shape: s for s in self.slingshots}

        self.world.add_collision_handler(
            CT.BALL, CT.RAMP_EXIT,
            begin=self._on_sling_hit,
            data={"slings": self._sling_map, "queue": self.world.event_queue},
        )

    @staticmethod
    def _on_standup_hit(arbiter, space, data) -> None:
        ball_shape, tgt_shape = arbiter.shapes
        t = data["targets"].get(tgt_shape)
        if t:
            data["queue"].append(TargetHitEvent(target_id=t.id, points=t.points))

    @staticmethod
    def _on_drop_hit(arbiter, space, data) -> None:
        ball_shape, tgt_shape = arbiter.shapes
        t = data["targets"].get(tgt_shape)
        if t and t.active:
            data["queue"].append(DropTargetHitEvent(target_id=t.id, points=t.points))

    @staticmethod
    def _on_lane_hit(arbiter, space, data) -> None:
        ball_shape, lane_shape = arbiter.shapes
        l = data["lanes"].get(lane_shape)
        if l:
            data["queue"].append(BonusLaneEvent(lane_id=l.id, points=l.points))

    @staticmethod
    def _on_sling_hit(arbiter, space, data) -> None:
        ball_shape, sling_shape = arbiter.shapes
        s = data["slings"].get(sling_shape)
        if s:
            data["queue"].append(SlingshotEvent(
                sling_id=s.id,
                ball_body=ball_shape.body,
                normal=s.normal,
                points=s.points,
            ))

    @staticmethod
    def _on_bumper_hit(arbiter, space, data) -> None:
        ball_shape, bumper_shape = arbiter.shapes
        game   = data["game"]
        bumper = game._bumper_map.get(bumper_shape)
        if bumper:
            data["queue"].append(BumperHitEvent(
                bumper_id=bumper.id,
                ball_body=ball_shape.body,
                bumper_center=bumper.center,
                points=bumper.points,
            ))

    # ------------------------------------------------------------------
    # Ball lifecycle
    # ------------------------------------------------------------------

    def spawn_ball(self) -> None:
        if self.ball:
            self.ball.remove()
        self.ball = Ball(self.world, position=(BALL_START_X, BALL_START_Y))

    def on_ball_drain(self, event: BallDrainEvent) -> None:
        if self.ball and event.ball_body is self.ball.body:
            self.ball.remove()
            self.ball = None
            self.sm.transition(GameState.BALL_LOST)

    # ------------------------------------------------------------------
    # Reset
    # ------------------------------------------------------------------

    def reset(self) -> None:
        self.lives = self.TOTAL_LIVES
        self.score = 0

    # ------------------------------------------------------------------
    # Main update / draw
    # ------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        self.sm.handle_event(event)

    def update(self, dt: float) -> None:
        self.sm.update(dt)

    def draw(self) -> None:
        self.sm.draw(self.screen)

    def draw_table(self, surface: pygame.Surface) -> None:
        """Draw the table background, then all game objects."""
        surface.fill(TABLE_BG)
        self.walls.draw(surface)
        for obj in (*self.slingshots, *self.bonus_lanes,
                    *self.standup_targets, *self.drop_targets,
                    *self.bumpers):
            obj.draw(surface)
        if self.ball:
            self.ball.draw(surface)
        self.left_flipper.draw(surface)
        self.right_flipper.draw(surface)
        self._draw_rulers(surface)
        self._draw_hud(surface)

    # ------------------------------------------------------------------
    # Coordinate rulers (temporary reference aid)
    # ------------------------------------------------------------------

    def _draw_rulers(self, surface: pygame.Surface) -> None:
        import pygame
        TICK_COLOR  = (80, 120, 180)
        LABEL_COLOR = (120, 160, 220)
        font = self.font_small
        STEP = 50   # label every 50 physics px

        # --- X ruler along the bottom ---
        ruler_y = SCREEN_HEIGHT - 32   # screen y of the ruler line
        pygame.draw.line(surface, TICK_COLOR, (0, ruler_y), (SCREEN_WIDTH, ruler_y), 1)
        for px in range(0, SCREEN_WIDTH + 1, STEP):
            screen_x = px          # X is the same in physics and screen
            # major tick every 100, minor every 50
            tick_h = 6 if px % 100 == 0 else 3
            pygame.draw.line(surface, TICK_COLOR,
                             (screen_x, ruler_y), (screen_x, ruler_y + tick_h), 1)
            if px % 100 == 0:
                lbl = font.render(str(px), True, LABEL_COLOR)
                surface.blit(lbl, (screen_x - lbl.get_width() // 2, ruler_y + 8))

        # --- Y ruler along the left edge ---
        ruler_x = 18   # screen x of the ruler line
        pygame.draw.line(surface, TICK_COLOR, (ruler_x, 0), (ruler_x, SCREEN_HEIGHT), 1)
        for py in range(0, SCREEN_HEIGHT + 1, STEP):
            # physics y=py → screen y = SCREEN_HEIGHT - py
            screen_y = SCREEN_HEIGHT - py
            tick_w = 6 if py % 100 == 0 else 3
            pygame.draw.line(surface, TICK_COLOR,
                             (ruler_x, screen_y), (ruler_x + tick_w, screen_y), 1)
            if py % 100 == 0:
                lbl = font.render(str(py), True, LABEL_COLOR)
                # draw rotated 90° so it reads bottom-to-top
                rotated = pygame.transform.rotate(lbl, 90)
                surface.blit(rotated, (0, screen_y - rotated.get_height() // 2))

    def _draw_hud(self, surface: pygame.Surface) -> None:
        score_surf = self.font_medium.render(f"Score: {self.score}", True, (255, 255, 255))
        lives_surf = self.font_medium.render(f"Lives: {self.lives}", True, (255, 255, 255))
        surface.blit(score_surf, (30, 10))
        surface.blit(lives_surf, (30, 36))
