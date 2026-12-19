import math
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tools.side_grasp import candidates, yaw
from tools.trajectory import draw_svg, load_run, relative_xy, split_windows, ur5_xyz


class TestPath(unittest.TestCase):
    def test_zero_pose_and_base_rotation(self):
        for q, expected in [(0, (-.81725, -.19145, -.005491)),
                            (90, (.19145, -.81725, -.005491))]:
            for value, reference in zip(ur5_xyz([q, 0, 0, 0, 0, 0]), expected):
                self.assertAlmostEqual(value, reference, places=9)

    def test_valid_angles(self):
        for bad in ([0]*5, [0]*7, [math.nan]+[0]*5):
            with self.assertRaises(ValueError):
                ur5_xyz(bad)

    def test_time_boundaries(self):
        self.assertEqual(split_windows([0, 2, 4, 6, 8], [1, 6, 8]),
                         [(1, 3), (3, 4), (4, 5)])
        for starts in ([], [-2], [4, 1], [1, 2], [1, 1], [3, 99]):
            with self.assertRaises(ValueError):
                split_windows([0, 2, 4, 6], starts)
        with self.assertRaises(ValueError):
            split_windows([1, 1], [1])

    def test_translation(self):
        self.assertEqual(relative_xy([(2, 0, 4), (3, -2, 1)]), [(0, 0), (1000, -2000)])

    def test_example_and_svg(self):
        series = load_run(Path(__file__).resolve().parents[1] / "examples")
        self.assertEqual([s.delay_ms for s in series], [10., 0.])
        self.assertEqual([len(s.measured) for s in series], [3, 2])
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "view.svg"
            draw_svg(series, file)
            root = ET.parse(file).getroot()
            lines = root.findall(".//{http://www.w3.org/2000/svg}polyline")
            self.assertEqual(len(lines), 4)


class TestApproach(unittest.TestCase):
    def plan(self, rotation, z=.22):
        return candidates((.36, .15, z), rotation, side=.04, diagonal_rise=.08,
                          base_lift=.12, min_z=.16)

    def test_frame_changes(self):
        a, b = self.plan(yaw(0)), self.plan(yaw(math.pi/2))
        self.assertAlmostEqual(a["side"][0], .40)
        self.assertAlmostEqual(b["side"][0], .36)
        self.assertAlmostEqual(b["side"][1], .19)
        self.assertEqual(a["above"], b["above"])
        self.assertAlmostEqual(b["diagonal"][2], .30)

    def test_height_limit(self):
        rotated = self.plan(((0, 0, 1), (0, 1, 0), (-1, 0, 0)), z=.17)
        self.assertAlmostEqual(rotated["side"][2], .16)
        self.assertAlmostEqual(rotated["above"][2], .29)
        with self.assertRaises(ValueError):
            self.plan(yaw(0), z=.14)

    def test_reject_reflection_and_bad_shapes(self):
        for r in (((1, 0, 0), (0, 1, 0), (0, 0, -1)), ((1, 0, 0),), yaw(math.nan)):
            with self.assertRaises(ValueError):
                self.plan(r)
