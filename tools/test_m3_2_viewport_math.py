#!/usr/bin/env python3
"""Host-side invariants for the planned M3.2 wide-viewport transform.

This is a mathematical contract, not a claim that engine integration is
complete. The engine patch must use these exact transforms for both GL
projection and WidgetManager mouse remapping.
"""
from dataclasses import dataclass
import unittest

BASE_WIDTH = 1280
BASE_HEIGHT = 720
LEGACY_ENGINE_WIDTH = 800
LEGACY_ENGINE_HEIGHT = 600


def engine_world_width(pixel_width: int, pixel_height: int) -> int:
    """Map a landscape drawable to the pinned engine's 800x600 coordinates."""
    if pixel_width <= 0 or pixel_height <= 0:
        raise ValueError("pixel dimensions must be positive")
    scaled = (LEGACY_ENGINE_HEIGHT * pixel_width + pixel_height // 2) // pixel_height
    return max(LEGACY_ENGINE_WIDTH, scaled)


@dataclass(frozen=True)
class Viewport:
    x: int
    y: int
    width: int
    height: int
    world_left: float
    world_top: float
    world_width: float
    world_height: float


def calculate_viewport(pixel_width: int, pixel_height: int) -> Viewport:
    if pixel_width <= 0 or pixel_height <= 0:
        raise ValueError("pixel dimensions must be positive")

    # Keep a 16:9 minimum presentation area. Narrower windows are letterboxed;
    # wider windows reveal more world horizontally without stretching sprites.
    if pixel_width * 9 < pixel_height * 16:
        vp_width = pixel_width
        vp_height = pixel_width * 9 // 16
        vp_x = 0
        vp_y = (pixel_height - vp_height) // 2
    else:
        vp_x, vp_y = 0, 0
        vp_width, vp_height = pixel_width, pixel_height

    world_height = float(BASE_HEIGHT)
    world_width = max(float(BASE_WIDTH), world_height * vp_width / vp_height)
    world_left = (BASE_WIDTH - world_width) / 2.0
    return Viewport(vp_x, vp_y, vp_width, vp_height,
                    world_left, 0.0, world_width, world_height)


def screen_to_world(x: float, y: float, vp: Viewport) -> tuple[float, float]:
    return (
        vp.world_left + (x - vp.x) * vp.world_width / vp.width,
        vp.world_top + (y - vp.y) * vp.world_height / vp.height,
    )


class ViewportMathTests(unittest.TestCase):
    def test_engine_world_width_tracks_landscape_aspect(self):
        self.assertEqual(engine_world_width(1920, 1080), 1067)
        self.assertEqual(engine_world_width(2400, 1080), 1333)
        self.assertEqual(engine_world_width(2520, 1080), 1400)

    def test_engine_keeps_legacy_width_on_classic_and_narrower_screens(self):
        self.assertEqual(engine_world_width(800, 600), 800)
        self.assertEqual(engine_world_width(1280, 1024), 800)

    def test_engine_world_width_rejects_invalid_drawable(self):
        for size in ((0, 1080), (1920, 0), (-1, 2)):
            with self.assertRaises(ValueError):
                engine_world_width(*size)

    def test_16_9_is_exact_base_area(self):
        vp = calculate_viewport(1920, 1080)
        self.assertEqual((vp.world_left, vp.world_width, vp.world_height),
                         (0.0, 1280.0, 720.0))

    def test_20_9_reveals_1600_world_units(self):
        vp = calculate_viewport(2400, 1080)
        self.assertAlmostEqual(vp.world_width, 1600.0)
        self.assertAlmostEqual(vp.world_left, -160.0)

    def test_21_9_reveals_1680_world_units(self):
        vp = calculate_viewport(2520, 1080)
        self.assertAlmostEqual(vp.world_width, 1680.0)
        self.assertAlmostEqual(vp.world_left, -200.0)

    def test_narrow_window_letterboxes_without_changing_world(self):
        vp = calculate_viewport(1600, 1000)
        self.assertEqual((vp.width, vp.height, vp.y), (1600, 900, 50))
        self.assertAlmostEqual(vp.world_width, 1280.0)

    def test_center_safe_area_maps_to_center_of_wide_screen(self):
        vp = calculate_viewport(2520, 1080)
        left_px = vp.x + (0.0 - vp.world_left) * vp.width / vp.world_width
        right_px = vp.x + (1280.0 - vp.world_left) * vp.width / vp.world_width
        self.assertAlmostEqual((left_px + right_px) / 2.0, 1260.0)

    def test_touch_transform_matches_projection(self):
        for size in ((1920, 1080), (2400, 1080), (2520, 1080), (1600, 1000)):
            vp = calculate_viewport(*size)
            for point in ((vp.x, vp.y),
                          (vp.x + vp.width / 2, vp.y + vp.height / 2),
                          (vp.x + vp.width, vp.y + vp.height)):
                wx, wy = screen_to_world(*point, vp)
                sx = vp.x + (wx - vp.world_left) * vp.width / vp.world_width
                sy = vp.y + (wy - vp.world_top) * vp.height / vp.world_height
                self.assertAlmostEqual(sx, point[0])
                self.assertAlmostEqual(sy, point[1])

    def test_invalid_dimensions_rejected(self):
        for size in ((0, 1080), (1920, 0), (-1, 2)):
            with self.assertRaises(ValueError):
                calculate_viewport(*size)


if __name__ == "__main__":
    unittest.main(verbosity=2)
