"""녹슨 곡괭이꾼 테스트 (pico2d 없이): 기술 고르기·내려찍기(방향 고정·명중/빗나감 모두 박힘)·달려 찍기(벽 앞에서 멈춤·
벽 너머 판정 없음·패링하면 경직하고 박히지 않음)·가로 휘두르기(박히지 않음)·곡괭이 뽑기(맞아도 시간 그대로·기절 뒤 이어서)·
죽으면 판정 없음·테스트용 어그로 끄기·맵 글자."""
import random
import unittest

from game import config
from game.enemies.miner import (IMPACT, RECOVER, RELEASE, REST, RUN, RUNNING, SLAM, STAGGER, STRIKE, STUCK, STUNNED,
                                SWEEP, WALK, WINDUP, Miner)
from game.scenes.field_scene import FieldScene
from game.world.grid import Grid
from game.world.tile_map import TileMap

DT = 1 / 120


def open_room(cols=20, rows=14):
    return lambda c, r: not (0 < c < cols - 1 and 0 < r < rows - 1)


def make(col=8, row=5, is_wall=None, seed=0):
    mn = Miner(col, row, is_wall or open_room(), rng=random.Random(seed))
    mn.state, mn.state_left = REST, 0.0
    return mn


def placer(player_tile, is_wall=None):
    wall = is_wall or open_room()
    return lambda c, r: not wall(c, r) and (c, r) != player_tile


def run(mn, seconds, player_tile, can_place=None, until=None):
    can_place = can_place or placer(player_tile)
    out = []
    for _ in range(int(seconds / DT)):
        mn.update(DT, player_tile, can_place)
        out += mn.attacks
        if until and until(mn):
            break
    return out


class MinerChoiceTest(unittest.TestCase):
    def test_straight_close_picks_slam_or_sweep(self):
        seen = set()
        for seed in range(12):
            mn = make(seed=seed)
            run(mn, DT * 2, (8, 4))  # 바로 앞 칸: 두 기술 모두 닿음
            seen.add(mn.pattern)
            self.assertEqual(mn.facing, (0, -1))
        self.assertEqual(seen, {SLAM, SWEEP})

    def test_diagonal_close_only_sweep(self):
        for seed in range(6):
            mn = make(seed=seed)
            run(mn, DT * 2, (9, 4))  # 앞 칸의 옆: 내려찍기 줄에는 없음
            self.assertEqual(mn.pattern, SWEEP)

    def test_mid_range_runs(self):
        mn = make()
        run(mn, DT * 2, (8, 1))  # 4칸 아래
        self.assertEqual(mn.pattern, RUN)
        self.assertEqual(mn.state, WINDUP)

    def test_far_walks(self):
        mn = make()
        run(mn, DT * 2, (16, 12))
        self.assertEqual(mn.state, WALK)


class MinerSlamTest(unittest.TestCase):
    def _slam(self, player_tile, move_to=None):
        mn = make(seed=1)
        mn.facing = (0, -1)
        mn._start(SLAM)
        attacks = run(mn, config.MINER_SLAM["track"] + 0.05, player_tile)
        if move_to:
            player_tile = move_to
        attacks += run(mn, 1.0, player_tile, until=lambda m: m.state == STUCK)
        return mn, attacks

    def test_slam_embeds_on_hit_and_miss(self):
        mn, attacks = self._slam((8, 4))
        self.assertEqual(len(attacks), 1)
        self.assertFalse(attacks[0].parryable)
        self.assertEqual(attacks[0].tiles, frozenset({(8, 5), (8, 4), (8, 3)}))  # 몸 칸 + 앞 2칸
        self.assertEqual(mn.state, STUCK)
        mn2, attacks2 = self._slam((8, 4), move_to=(12, 9))  # 빗나감
        self.assertEqual(len(attacks2), 1)
        self.assertEqual(mn2.state, STUCK)

    def test_slam_tracks_then_locks(self):
        mn = make()
        mn.facing = (0, -1)
        mn._start(SLAM)
        run(mn, 0.3, (10, 5))  # 아직 따라 돎: 오른쪽으로
        self.assertEqual(mn.facing, (1, 0))
        run(mn, config.MINER_SLAM["track"], (10, 5))
        run(mn, 0.1, (8, 3))  # 고정된 뒤에는 돌지 않음
        self.assertEqual(mn.facing, (1, 0))

    def test_slam_stops_at_wall(self):
        wall = lambda c, r: (c, r) == (8, 3) or open_room()(c, r)
        mn = make(is_wall=wall)
        self.assertEqual(mn.line_area((0, -1), 2), frozenset({(8, 5), (8, 4)}))  # 몸 칸 + 벽 앞


class MinerStuckTest(unittest.TestCase):
    def _stuck(self):
        mn = make()
        mn.facing = (0, -1)
        mn._hit(SLAM, 30)
        mn.update(DT, (8, 1), placer((8, 1)))
        self.assertEqual(mn.state, STUCK)
        return mn

    def test_pull_time_and_no_attacks(self):
        mn = self._stuck()
        hitstop = config.MINER_IMPACT["hitstop"]  # 찍는 순간 잠깐 멈춘 뒤 뽑기 시작
        attacks = run(mn, config.MINER_STUCK["pull"] + hitstop - 0.05, (8, 4))  # 바로 앞에 있어도 공격 없음
        self.assertEqual(attacks, [])
        self.assertEqual(mn.state, STUCK)
        run(mn, 0.1, (8, 4))
        self.assertEqual(mn.state, RELEASE)

    def test_hits_do_not_change_pull_time(self):
        mn = self._stuck()
        run(mn, 1.0, (8, 4))
        left = mn.stuck_left
        for direction in ((0, 1), (1, 0), (0, -1)):  # 앞·옆·뒤 모두 맞음
            self.assertTrue(mn.take_hit(5, direction))
        self.assertEqual(mn.stuck_left, left)
        self.assertEqual(mn.state, STUCK)

    def test_stun_keeps_pick_embedded(self):
        mn = self._stuck()
        run(mn, 1.0, (8, 4))
        left = mn.stuck_left
        for _ in range(4):
            mn.on_perfect_dodged()
        self.assertEqual(mn.state, STUNNED)
        self.assertTrue(mn.embedded)
        run(mn, config.POSTURE_STUN_TIME + 0.05, (8, 4))
        self.assertEqual(mn.state, STUCK)  # 기절이 끝나면 박힌 곡괭이를 마저 뽑음
        self.assertAlmostEqual(mn.stuck_left, left, delta=0.05)

    def test_death_clears(self):
        mn = self._stuck()
        mn.take_hit(9999, (0, 1))
        self.assertFalse(mn.alive)
        self.assertFalse(mn.embedded)
        self.assertEqual(mn.target_tiles, frozenset())
        self.assertEqual(run(mn, 1.0, (8, 4)), [])


class MinerRunTest(unittest.TestCase):
    def test_run_then_strike_and_embed(self):
        mn = make()
        mn.facing = (0, -1)
        mn._start(RUN)
        attacks = run(mn, 3.0, (8, 1), until=lambda m: m.state == STUCK)
        self.assertEqual(len(attacks), 1)
        self.assertTrue(attacks[0].parryable)
        self.assertIn((8, 1), attacks[0].tiles)
        self.assertEqual(mn.state, STUCK)
        self.assertLessEqual(5 - mn.row, config.MINER_RUN["tiles"])

    def test_run_stops_before_wall(self):
        wall = lambda c, r: (c, r) == (8, 2) or open_room()(c, r)
        mn = make(is_wall=wall)
        mn.facing = (0, -1)
        mn._start(RUN)
        attacks = run(mn, 3.0, (8, 1), can_place=placer((8, 1), wall), until=lambda m: m.attacks)
        self.assertEqual(mn.row, 3)  # 벽 바로 앞 칸에서 멈춤
        self.assertTrue(all(not wall(*t) for a in attacks for t in a.tiles))
        self.assertNotIn((8, 1), attacks[0].tiles)  # 벽 너머는 판정 없음

    def test_parried_run_staggers_without_embed(self):
        mn = make()
        mn.facing = (0, -1)
        mn._start(RUN)
        run(mn, 3.0, (8, 2), until=lambda m: m.attacks)
        self.assertEqual(mn.state, IMPACT)
        mn.on_parried()
        self.assertEqual(mn.state, STAGGER)
        run(mn, 0.1, (8, 2))
        self.assertFalse(mn.embedded)
        self.assertEqual(mn.effects, [])


class MinerSweepTest(unittest.TestCase):
    def test_sweep_area_and_recover(self):
        mn = make()
        mn.facing = (0, -1)
        mn._start(SWEEP)
        self.assertEqual(mn.target_tiles, frozenset({(7, 5), (8, 5), (9, 5), (7, 4), (8, 4), (9, 4)}))  # 몸이 선 줄 + 앞, 가로 3
        attacks = run(mn, config.MINER_SWEEP["windup"] + 0.02, (9, 4))
        self.assertEqual(len(attacks), 1)
        self.assertEqual(mn.state, RECOVER)
        self.assertFalse(mn.embedded)

    def test_parried_sweep_staggers(self):
        mn = make()
        mn.facing = (0, -1)
        mn._start(SWEEP)
        run(mn, config.MINER_SWEEP["windup"] + 0.02, (9, 4))
        mn.on_parried()
        self.assertEqual(mn.state, STAGGER)


class MinerSceneTest(unittest.TestCase):
    def test_map_letter_and_aggro_disabled_for_old_monsters(self):
        lines = ["##########",
                 "#P.G..M..#",
                 "#........#",
                 "##########"]
        scene = FieldScene(Grid(10, 4, 64), TileMap.from_text("\n".join(lines)))
        self.assertEqual(len(scene.miners), 1)
        golem = scene.golems[0]
        # 어그로를 끈 종류는 깨어나지 않음. 지금 설정은 모두 켬 (2026-11-30 1스테이지) → 이 테스트에서만 골렘을 끔
        from unittest import mock
        with mock.patch.object(config, "AGGRO_DISABLED_KINDS", ("golem",)):
            scene.aggro.update((1, 2), scene.aggro_monsters)
            self.assertTrue(golem.dormant)  # 2칸 거리지만 어그로가 꺼져 깨어나지 않음
            self.assertIs(scene.aggro.target, scene.miners[0])
            self.assertNotIn(golem, scene.aggro_monsters)


if __name__ == "__main__":
    unittest.main()
