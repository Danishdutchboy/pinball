"""pytest configuration — initialise pygame in headless mode before any tests run."""
import os
import pygame
import pytest

def pytest_configure(config):
    # Use a null/offscreen video driver so tests run without a display
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.init()
