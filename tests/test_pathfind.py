"""몬스터 길찾기 테스트 (2026-12-04 사용자: 벽 너머 주인공을 쫓아오지 못하고 벽에 부딪혀 있음)."""
import unittest

from game.enemies.pathfind import next_step, reaches
from game.input.input_state import InputState
from game.player.facing import Facing
from game.scenes.field_scene import FieldScene
from game.world.tile_map import TileMap

DT = 1 / 60

# 몬스터(M)와 주인공(P) 사이에 벽, 위로 돌아가야 함
U_ROOM = ["##########",
          "#........#",
          "#.##.###.#",
          "#.#....#.#",
          "#.#.M..#.#",
          "#.#....#.#",
          "#.######.#",
          "#........#",
          "#...P....#",
          "##########"]  # 상자 안 몬스터는 위 틈으로 나와 옆으로 빙 돌아 내려와야 함


def walls(lines):
    rows = len(lines)
    return lambda c, r: 0 <= r < rows and 0 <= c < len(lines[0]) and lines[rows - 1 - r][c] != "#"


class NextStepTest(unittest.TestCase):
    def test_goes_around_wall(self):
        # 2×1 통로: 오른쪽 벽에 막혀 있으면 위로 돌아감
        grid = ["#####",
                "#...#",
                "#.#.#",
                "#.#.#",
                "#####"]
        ok = walls(grid)
        step = next_step((1, 1), (1, 1), (3, 1), ok)
        self.assertEqual(step, (0, 1))  # 곧장 오른쪽은 벽 → 위로

    def test_already_reaching_or_unreachable(self):
        ok = walls(["#####", "#...#", "#####"])
        self.assertIsNone(next_step((1, 1), (1, 1), (2, 1), ok))  # 이미 닿음
        self.assertTrue(reaches((1, 1), (1, 2), (2, 3)))
        boxed = walls(["#####", "#.#.#", "#####"])
        self.assertIsNone(next_step((1, 1), (1, 1), (3, 1), boxed))  # 길 없음

    def test_body_size_respected(self):
        # 폭 1 틈은 3×3 몸이 못 지나가므로 큰 몸은 돌아감 (틈 쪽 걸음이 아님)
        grid = ["#########",
                "#.......#",
                "#.......#",
                "#.......#",
                "####.####",
                "#.......#",
                "#.......#",
                "#.......#",
                "#########"]
        ok = walls(grid)

        def place3(c, r):
            return all(ok(c + dx, r + dy) for dx in range(3) for dy in range(3))
        self.assertIsNone(next_step((1, 5), (3, 3), (4, 1), place3))  # 큰 몸은 길이 없음
        self.assertIsNotNone(next_step((1, 5), (1, 1), (4, 1), ok))  # 작은 몸은 틈으로


class MinerChasesAroundWallTest(unittest.TestCase):
    def test_miner_reaches_player_behind_wall(self):
        scene = FieldScene(tile_map=TileMap.from_text("\n".join(U_ROOM) + "\n"), respawn=False)
        miner = scene.miners[0]
        scene.aggro.on_hit(miner)
        player = scene.player
        player.enter_room(scene.grid, 4, 1, Facing.UP, scene.can_enter)
        inp = InputState()
        closest = 99
        self.assertGreaterEqual(abs(miner.col - player.col) + abs(miner.row - player.row), 3)
        for _ in range(round(20 / DT)):
            inp.begin_frame()
            scene.update(DT, inp)
            player.hp = player.max_hp  # 맞아도 쓰러지지 않게
            closest = min(closest, abs(miner.col - player.col) + abs(miner.row - player.row))
        self.assertLessEqual(closest, 2)  # 벽을 돌아 주인공 옆까지 옴


if __name__ == "__main__":
    unittest.main()
