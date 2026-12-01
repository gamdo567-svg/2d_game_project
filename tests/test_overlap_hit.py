"""주인공이 몬스터와 겹쳐 서 있어도 맞는지 (2026-12-01 사용자: 서로 통과하게 되면서 몬스터가 자기가 선 칸을
못 때림 → 공격 범위에 몸 칸을 넣음). pico2d 없이 몬스터 로직만 돌린다."""
import random
import unittest

from game.enemies.golem import Golem
from game.enemies.miner import Miner
from game.enemies.sentinel import Sentinel
from game.enemies.spider import Spider

DT = 1 / 60


def open_room(cols=20, rows=14):
    return lambda c, r: not (0 < c < cols - 1 and 0 < r < rows - 1)


def first_attack_on(monster, player_tile, seconds=6.0, *extra):
    """몬스터를 돌리며 주인공 칸을 덮는 첫 공격을 돌려준다 (없으면 None)."""
    can_place = lambda c, r: not open_room()(c, r)
    for _ in range(int(seconds / DT)):
        monster.update(DT, player_tile, can_place, *extra)
        for attack in monster.attacks:
            if player_tile in attack.tiles:
                return attack
        monster.attacks.clear()
    return None


class OverlapHitTest(unittest.TestCase):
    def test_golem_hits_player_inside_body(self):
        for tile in ((6, 4), (6, 5)):  # 발 칸과 그 위 칸
            golem = Golem(6, 4, open_room())
            golem.state, golem.state_left = "rest", 0.0
            self.assertIsNotNone(first_attack_on(golem, tile), tile)

    def test_spider_hits_player_inside_body(self):
        spider = Spider(8, 5, open_room(), rng=random.Random(0))
        spider.state, spider.state_left = "rest", 0.0
        self.assertIsNotNone(first_attack_on(spider, (9, 6), 6.0, (0, 0)))

    def test_sentinel_hits_player_inside_body(self):
        sentinel = Sentinel(8, 5, open_room(), rng=random.Random(0))
        sentinel.state, sentinel.state_left = "rest", 0.0
        sentinel.slam_cooldown = 99.0  # 내려찍기 고리는 원래 가운데부터 맞으니 찌르기로 확인
        self.assertIsNotNone(first_attack_on(sentinel, (8, 5)))

    def test_miner_hits_player_inside_body(self):
        miner = Miner(8, 5, open_room(), rng=random.Random(0))
        miner.state, miner.state_left = "rest", 0.0
        self.assertIsNotNone(first_attack_on(miner, (8, 5)))

    def test_areas_include_body(self):
        golem = Golem(6, 4, open_room())
        self.assertTrue(golem.tiles <= golem.front_area(3, 3, (6, 4)))
        spider = Spider(8, 5, open_room())
        self.assertTrue(spider.tiles <= spider.claw_area((9, 6)))
        sentinel = Sentinel(8, 5, open_room())
        self.assertTrue(sentinel.tiles <= sentinel.thrust_area(sentinel.feet_lane()))
        miner = Miner(8, 5, open_room())
        self.assertIn((8, 5), miner.line_area((1, 0), 2))
        self.assertIn((8, 5), miner.sweep_area((1, 0)))

    def test_own_row_uses_attack_width(self):
        """범위 너비 그대로 자기가 선 줄까지 (2026-12-01 사용자: 골렘은 가로 3 이니 자기 위치도 가로 3)."""
        golem = Golem(6, 4, open_room())
        golem.facing = (-1, 0)
        self.assertTrue({(6, 3), (6, 4), (6, 5)} <= golem.front_area(3, 3, (5, 4)))
        golem.facing = (0, -1)
        self.assertTrue({(5, 4), (6, 4), (7, 4)} <= golem.front_area(3, 3, (6, 3)))
        miner = Miner(8, 5, open_room())
        self.assertTrue({(8, 4), (8, 5), (8, 6)} <= miner.sweep_area((1, 0)))
        sentinel = Sentinel(8, 5, open_room())
        sentinel.facing = (1, 0)
        self.assertTrue({(8, 4), (8, 5), (8, 6)} <= sentinel.charge_area())
        spider = Spider(8, 5, open_room())
        spider.facing = (1, 0)
        self.assertTrue(spider.tiles <= spider.claw_area((11, 6)))


if __name__ == "__main__":
    unittest.main()
