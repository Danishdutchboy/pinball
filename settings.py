"""Global constants and coordinate-transform helpers."""

import math

# ---------------------------------------------------------------------------
# Screen
# ---------------------------------------------------------------------------
SCREEN_WIDTH  = 600
SCREEN_HEIGHT = 1000
FPS           = 60
TITLE         = "Pinball"

# ---------------------------------------------------------------------------
# Physics
# ---------------------------------------------------------------------------
PHYSICS_DT    = 1.0 / 240.0   # fixed physics timestep (240 Hz)
GRAVITY       = 900.0          # pixels/s² downward
BALL_RADIUS   = 12
BALL_MASS     = 1.0
MAX_BALL_SPEED = 1800.0        # pixels/s cap to prevent tunnelling

# ---------------------------------------------------------------------------
# Collision types  (pymunk uses integer tags on shapes)
# ---------------------------------------------------------------------------
class CT:
    BALL           = 1
    FLIPPER        = 2
    WALL           = 3
    BUMPER         = 4
    STANDUP_TARGET = 5
    DROP_TARGET    = 6
    DRAIN          = 7
    RAMP_ENTRY     = 8
    RAMP_EXIT      = 9
    PLUNGER        = 10

# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------
BLACK      = (  0,   0,   0)
WHITE      = (255, 255, 255)
DARK_GRAY  = ( 30,  30,  30)
SILVER     = (180, 180, 200)
YELLOW     = (255, 220,   0)
ORANGE     = (255, 140,   0)
RED        = (220,  30,  30)
CYAN       = (  0, 220, 220)
GREEN      = ( 40, 200,  60)
BLUE       = ( 40,  80, 220)
PURPLE     = (160,  40, 200)

# Table background / rail colours
TABLE_BG   = ( 10,  10,  30)
WALL_COLOR = ( 80,  80, 120)
FLIPPER_COLOR = SILVER
BALL_COLOR    = SILVER
BUMPER_COLOR  = YELLOW
DRAIN_COLOR   = (100,   0,   0)

# ---------------------------------------------------------------------------
# Coordinate transforms
#   pymunk: Y-up, origin bottom-left
#   pygame: Y-down, origin top-left
# ---------------------------------------------------------------------------
def to_screen(pos) -> tuple[int, int]:
    """Convert a pymunk (x, y) position to pygame screen coordinates."""
    return (int(pos[0]), int(SCREEN_HEIGHT - pos[1]))

def to_physics(pos) -> tuple[float, float]:
    """Convert pygame (x, y) screen coordinates to pymunk physics coordinates."""
    return (float(pos[0]), float(SCREEN_HEIGHT - pos[1]))

def angle_to_screen(radians: float) -> float:
    """Flip a pymunk angle (counter-clockwise) to pygame angle (clockwise)."""
    return -radians

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
import pathlib
ROOT        = pathlib.Path(__file__).parent
ASSETS_DIR  = ROOT / "assets"
SOUNDS_DIR  = ASSETS_DIR / "sounds"
FONTS_DIR   = ASSETS_DIR / "fonts"
IMAGES_DIR  = ASSETS_DIR / "images"
TABLES_DIR  = ROOT / "tables"
DATA_DIR    = ROOT / "data"
HIGH_SCORES_FILE = DATA_DIR / "high_scores.json"
