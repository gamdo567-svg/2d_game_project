"""몬스터 어그로 테스트 (2026-11-20 사용자 결정, pico2d 없이)."""
import unittest

from game import config
from game.enemies.aggro import AggroTracker
from game.input.input_state import InputState
from game.enemies.golem import DEAD, DORMANT, WAKING, Golem, aggro_mark_pose


def open_room(c, r):
    return not (0 <= c < 40 and 0 <= r < 20)


def place_ok(c, r):
    return True


class GolemDormantTest(unittest.TestCase):
    def test_dormant_golem_stays_still_and_does_not_attack(self):
        golem = Golem(10, 5, open_room, dormant=True)
        self.assertEqual(golem.state, DORMANT)
        for _ in range(300):  # 주인공이 바로 옆에 있어도 (어그로가 끌리지 않았으면) 가만히
            golem.update(1 / 60, (9, 5), place_ok)
            self.assertEqual(golem.attacks, [])
        self.assertEqual(golem.state, DORMANT)
        self.assertEqual((golem.col, golem.row), (10, 5))

    def test_wake_shows_mark_then_starts_acting(self):
        golem = Golem(10, 5, open_room, dormant=True)
        golem.wake()
        self.assertEqual(golem.state, WAKING)
        self.assertEqual(golem.aggro_mark_age, 0.0)  # 붉은 ! 가 뜸
        golem.update(config.GOLEM_WAKE_TIME / 2, (9, 5), place_ok)
        self.assertEqual(golem.state, WAKING)  # 코어가 켜지는 중엔 공격하지 않음
        golem.update(config.GOLEM_WAKE_TIME, (9, 5), place_ok)
        self.assertNotIn(golem.state, (DORMANT, WAKING))
        golem.update(config.AGGRO_MARK_TIME, (9, 5), place_ok)
        self.assertLess(golem.aggro_mark_age, 0)  # ! 는 잠깐 뒤 사라짐

    def test_respawns_dormant(self):
        golem = Golem(10, 5, open_room, dormant=True)
        golem.wake()
        golem.take_hit(config.GOLEM_MAX_HP, (1, 0))
        self.assertEqual(golem.state, DEAD)
        golem.update(config.GOLEM_RESPAWN_TIME + 0.1, (0, 0), place_ok)
        self.assertEqual(golem.state, DORMANT)

    def test_default_golem_is_awake(self):
        self.assertNotEqual(Golem(10, 5, open_room).state, DORMANT)

    def test_mark_springs_out_squashes_wobbles_and_fades(self):
        rising = aggro_mark_pose(0.08)
        landed = aggro_mark_pose(0.22)
        later = [aggro_mark_pose(0.22 + k / 60) for k in range(30)]
        steady = aggro_mark_pose(0.8)
        fading = aggro_mark_pose(config.AGGRO_MARK_TIME - 0.05)
        self.assertGreater(rising["sy"], rising["sx"])  # 위로 쭉 늘어나며
        self.assertGreater(rising["lift"], 0)  # 솟구침
        self.assertGreater(landed["sx"], 1.2)  # 내려앉으며 납작
        self.assertLess(landed["sy"], 0.8)
        self.assertGreater(max(abs(p["angle"]) for p in later), 3)  # 좌우로 흔들림
        self.assertAlmostEqual(steady["sx"], 1.0, places=1)  # 제 크기로 멈춤
        self.assertLess(abs(steady["angle"]), 0.5)  # 흔들림이 거의 멈춤
        self.assertGreater(aggro_mark_pose(0.02)["flash"], 0.5)  # 처음엔 하얗게 번쩍
        self.assertIsNotNone(aggro_mark_pose(0.2)["burst"])  # 강조선
        self.assertIsNone(steady["burst"])
        self.assertLess(fading["opacity"], 0.5)  # 끝에서 옅어지며
        self.assertGreater(fading["lift"], 0)  # 떠오름

class AggroTrackerTest(unittest.TestCase):
    def setUp(self):
        self.aggro = AggroTracker()
        self.near = Golem(10, 5, open_room, dormant=True)
        self.far = Golem(20, 5, open_room, dormant=True)
        self.golems = [self.near, self.far]

    def test_wakes_only_within_distance(self):
        self.aggro.update((10 - config.AGGRO_WAKE_DISTANCE - 1, 5), self.golems)
        self.assertIsNone(self.aggro.target)
        self.assertTrue(self.near.dormant)
        self.aggro.update((10 - config.AGGRO_WAKE_DISTANCE, 5), self.golems)
        self.assertIs(self.aggro.target, self.near)
        self.assertEqual(self.near.state, WAKING)

    def test_only_one_monster_at_a_time(self):
        self.aggro.update((15, 5), self.golems)  # 둘 다 6칸 안: 더 가까운 하나만
        self.assertIs(self.aggro.target, self.near)
        self.assertTrue(self.far.dormant)
        self.aggro.update((19, 5), self.golems)  # 다른 골렘 바로 옆에 가도 끌리지 않음
        self.assertIs(self.aggro.target, self.near)
        self.assertTrue(self.far.dormant)

    def test_hitting_another_dormant_monster_does_not_pull_it(self):
        self.aggro.update((9, 5), self.golems)
        self.far.take_hit(10, (1, 0))
        self.aggro.on_hit(self.far)
        self.assertTrue(self.far.dormant)  # 피해만 받고 휴면 그대로
        self.assertEqual(self.far.hp, config.GOLEM_MAX_HP - 10)

    def test_hit_wakes_from_any_distance_when_free(self):
        self.aggro.on_hit(self.far)
        self.assertIs(self.aggro.target, self.far)
        self.assertEqual(self.far.state, WAKING)

    def test_releases_when_too_far(self):
        """2026-12-04 사용자: 멀어지면 어그로가 풀리고 몬스터는 제자리로 돌아감."""
        self.aggro.update((9, 5), self.golems)
        self.assertIs(self.aggro.target, self.near)
        self.aggro.update((9 + config.AGGRO_LEASH, 5), self.golems)  # 아직 안
        self.assertIs(self.aggro.target, self.near)
        self.aggro.update((39, 19), self.golems)  # 멀리 도망침
        self.assertIsNone(self.aggro.target)
        self.assertTrue(self.near.homing)

    def test_releases_when_dead(self):
        self.aggro.update((9, 5), self.golems)
        self.near.take_hit(config.GOLEM_MAX_HP, (1, 0))  # 죽이면 놓고, 거리 안의 다른 몬스터가 끌림
        self.aggro.update((17, 5), self.golems)
        self.assertIs(self.aggro.target, self.far)
        self.assertEqual(self.far.state, WAKING)


if __name__ == "__main__":
    unittest.main()


class SceneAggroRulesTest(unittest.TestCase):
    """2026-12-04 사용자: 멀어지면 어그로가 풀리고(몬스터는 제자리로 돌아가 체력을 채우고 휴면),
    어그로가 안 끌린 몬스터는 아예 상호작용이 안 됨 (공격이 닿지 않음)."""

    def make(self):
        from game.scenes.field_scene import FieldScene
        from game.world.tile_map import TileMap
        lines = ["#" * 40] + ["#" + "." * 38 + "#"] * 6 + ["#" * 40]
        lines[3] = "#..M....M" + "." * 30 + "#"
        return FieldScene(tile_map=TileMap.from_text("\n".join(lines) + "\n"), respawn=False)

    def test_strike_does_not_touch_non_target(self):
        from game.combat.strike import Strike
        scene = self.make()
        a, b = scene.miners
        scene.aggro.on_hit(a)
        self.assertFalse(scene.can_touch(b))
        self.assertTrue(scene.can_touch(a))
        hp = b.hp
        scene.player.strikes = [Strike(b.col - 1, b.row, (1, 0), 1, 30, 1)]
        scene.player.update = lambda dt, inp: None  # 이번 프레임 공격만 보게
        scene.update(1 / 60, InputState())
        self.assertEqual(b.hp, hp)  # 피해 없음
        self.assertTrue(b.dormant)
        self.assertIs(scene.aggro.target, a)

    def test_leash_sends_monster_home_with_full_hp(self):
        from game.player.facing import Facing
        scene = self.make()
        a = scene.miners[0]
        home = (a.col, a.row)
        scene.aggro.on_hit(a)
        a.hp -= 50
        player = scene.player
        player.enter_room(scene.grid, 6, 3, Facing.RIGHT, scene.can_enter)
        inp = InputState()
        for _ in range(round(4 / (1 / 60))):  # 깨어나 다가옴
            inp.begin_frame()
            scene.update(1 / 60, inp)
            player.hp = player.max_hp
        player.enter_room(scene.grid, 37, 5, Facing.RIGHT, scene.can_enter)  # 멀리 도망침
        for _ in range(round(25 / (1 / 60))):
            inp.begin_frame()
            scene.update(1 / 60, inp)
            player.hp = player.max_hp
        self.assertIsNone(scene.aggro.target)
        self.assertTrue(a.dormant)
        self.assertEqual((a.col, a.row), home)
        self.assertEqual(a.hp, config.MINER_MAX_HP)  # 체력을 채움
