"""공간 음향 테스트 (2026-12-04 사용자: 벽 뒤에 있는 소리는 3D 공간음향 느낌으로 약간 작게)."""
import unittest

from game import config
from game.audio.spatial import occlusion, pan, walls_between


def wall_at_x(x):
    return lambda c, r: c == x


class SpatialTest(unittest.TestCase):
    def test_walls_make_quieter(self):
        open_space = lambda c, r: False  # noqa: E731
        self.assertEqual(occlusion((10.5, 2.5), (2.5, 2.5), open_space), 1.0)
        one = occlusion((10.5, 2.5), (2.5, 2.5), wall_at_x(6))
        two = occlusion((10.5, 2.5), (2.5, 2.5), lambda c, r: c in (5, 7))
        self.assertAlmostEqual(one, config.SOUND_SPATIAL["per_wall"])
        self.assertLess(two, one)
        many = occlusion((20.5, 2.5), (2.5, 2.5), lambda c, r: c % 2 == 0 and 3 < c < 19)
        self.assertEqual(many, config.SOUND_SPATIAL["floor"])

    def test_wall_mounted_source_not_counted(self):
        # 벽에 박힌 함정(소리가 벽 칸에서 남)은 그 벽을 세지 않음
        self.assertEqual(walls_between((6.5, 2.5), (2.5, 2.5), wall_at_x(6)), 0)

    def test_pan_left_right(self):
        left, right = pan((10.0, 0.0), (0.0, 0.0))
        self.assertLess(left, right)
        left, right = pan((-10.0, 0.0), (0.0, 0.0))
        self.assertGreater(left, right)
        self.assertEqual(pan((0.0, 5.0), (0.0, 0.0)), (255, 255))


if __name__ == "__main__":
    unittest.main()
