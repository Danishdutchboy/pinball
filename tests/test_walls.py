"""Tests for TableWalls geometry."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pymunk
from game.physics_world import PhysicsWorld
from game.walls import TableWalls
from settings import SCREEN_WIDTH, SCREEN_HEIGHT


def _make_walls():
    world = PhysicsWorld()
    walls = TableWalls(world)
    return walls


def _segment_endpoints(walls):
    """Return all segment (a, b) pairs as rounded int tuples for easy comparison."""
    return {
        (round(s.a.x), round(s.a.y), round(s.b.x), round(s.b.y))
        for s in walls._segments
    }


class TestTableWallsBoundaries:
    def test_top_wall_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        R, T = TableWalls.RAIL, TableWalls.TOP
        W = SCREEN_WIDTH
        assert (R, T, W - R, T) in eps, "Top wall missing"

    def test_left_rail_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        R, T, B = TableWalls.RAIL, TableWalls.TOP, TableWalls.BOTTOM
        assert (R, B, R, T) in eps, "Left rail missing"

    def test_right_rail_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        R, T, B = TableWalls.RAIL, TableWalls.TOP, TableWalls.BOTTOM
        W = SCREEN_WIDTH
        assert (W - R, B, W - R, T) in eps, "Right rail missing"

    def test_bottom_left_gutter_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        assert (TableWalls.RAIL, TableWalls.BOTTOM,
                TableWalls.LEFT_FLIPPER_END, TableWalls.BOTTOM) in eps

    def test_bottom_right_gutter_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        W, R = SCREEN_WIDTH, TableWalls.RAIL
        assert (TableWalls.RIGHT_FLIPPER_END, TableWalls.BOTTOM,
                W - R, TableWalls.BOTTOM) in eps

    def test_drain_gap_width(self):
        """Drain gap between the two bottom-gutter segments."""
        gap = TableWalls.RIGHT_FLIPPER_END - TableWalls.LEFT_FLIPPER_END
        assert gap > 0, "Drain gap must be positive"
        assert gap < SCREEN_WIDTH, "Drain gap cannot be wider than the table"


class TestSlingshots:
    def test_left_slingshot_removed(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        R = TableWalls.RAIL
        assert (R, 250, R + 80, 350) not in eps, "Left slingshot guide should be removed"

    def test_right_slingshot_removed(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        W, R = SCREEN_WIDTH, TableWalls.RAIL
        assert (W - R, 250, W - R - 80, 350) not in eps, "Right slingshot guide should be removed"


class TestLaneGuides:
    def test_left_lane_guide_removed(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        LFE = TableWalls.LEFT_FLIPPER_END
        assert (LFE, 100, LFE, 350) not in eps, "Left lane guide should be removed"

    def test_right_lane_guide_removed(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        RFE = TableWalls.RIGHT_FLIPPER_END
        assert (RFE, 100, RFE, 350) not in eps, "Right lane guide should be removed"


class TestUserWalls:
    def test_left_inner_slope_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        assert (210, 110, 100, 150) in eps, "Left inner slope (210,110)→(100,150) missing"

    def test_right_inner_slope_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        assert (390, 110, 500, 150) in eps, "Right inner slope (390,110)→(500,150) missing"

    def test_right_side_vertical_present(self):
        """Wall from (500, floor) to (500, 350) requested by user."""
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        B = TableWalls.BOTTOM
        assert (500, B, 500, 350) in eps, "Right-side vertical wall (x=500) missing"

    def test_right_side_vertical_x_position(self):
        """Wall must be at x=500, inside the right outer rail."""
        assert 500 < SCREEN_WIDTH - TableWalls.RAIL, "x=500 must be inside right rail"
        assert 500 > TableWalls.RIGHT_FLIPPER_END, "x=500 must be right of the right lane guide"

    def test_right_inner_vertical_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        assert (535, 375, 535, 500) in eps, "Right inner vertical (535,375)→(535,500) missing"

    def test_diagonal_to_right_rail_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        W, R = SCREEN_WIDTH, TableWalls.RAIL
        assert (500, 350, W - R, 400) in eps, "Diagonal (500,350)→(right rail,400) missing"

    def test_left_side_vertical_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        B = TableWalls.BOTTOM
        assert (100, B, 100, 350) in eps, "Left-side vertical (x=100) missing"

    def test_diagonal_to_left_rail_present(self):
        walls = _make_walls()
        eps = _segment_endpoints(walls)
        R = TableWalls.RAIL
        assert (R, 400, 100, 350) in eps, "Diagonal (left rail,400)→(100,350) missing"


class TestPhysicsIntegration:
    def test_walls_added_to_space(self):
        world = PhysicsWorld()
        walls = TableWalls(world)
        # Static body + shapes should all be in the pymunk space
        assert walls._body in world.space.bodies

    def test_wall_collision_type(self):
        from settings import CT
        walls = _make_walls()
        for seg in walls._segments:
            assert seg.collision_type == CT.WALL, \
                f"Segment {seg.a}->{seg.b} has wrong collision type"

    def test_wall_elasticity_in_range(self):
        walls = _make_walls()
        for seg in walls._segments:
            assert 0.0 <= seg.elasticity <= 1.0

    def test_physics_step_does_not_crash(self):
        """Stepping the physics world with walls present should not raise."""
        world = PhysicsWorld()
        TableWalls(world)
        for _ in range(60):
            world.step(1 / 60)
