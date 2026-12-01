"""균열 거미 테스트 (pico2d 없이): 앞발 2연타·도약 고정·거미줄·묶임·후퇴·다리 걸음·맵 글자."""
import math
import random
import unittest

from game import config
from game.combat.web import Snare, WebField
from game.enemies.spider import (AIR, CLAW, DORMANT, LEAP, RECOVER, REST, RETREATING, STUNNED, WEB_LINE, WEB_WIDE,
                                 WINDUP, Spider)
from game.enemies.spider_legs import LegPose, SpiderLegs
from game.input.input_state import Action, InputState
from game.player.player import Player
from game.world.grid import Grid
from game.world.tile_map import TileMap

DT = 1 / 120


def open_room(cols=20, rows=14):
    return lambda c, r: not (0 < c < cols - 1 and 0 < r < rows - 1)


def make(col=8, row=5, is_wall=None):
    sp = Spider(col, row, is_wall or open_room(), rng=random.Random(0))
    sp.state, sp.state_left = REST, 0.0
    return sp


def placer(sp, player_tile, is_wall=None):
    wall = is_wall or open_room()

    def can_place(c, r):
        return all(not wall(x, r) and (x, r) != player_tile for x in range(c, c + sp.width))
    return can_place


def run(sp, seconds, player_tile, motion=(0, 0), can_place=None, until=None):
    can_place = can_place or placer(sp, player_tile)
    out = []
    for _ in range(int(seconds / DT)):
        sp.update(DT, player_tile, can_place, motion)
        out += sp.attacks
        if until and until(sp):
            break
    return out


class ClawTest(unittest.TestCase):
    def test_body_is_three_by_three(self):
        sp = make()
        self.assertEqual(len(sp.tiles), 9)  # 2026-11-21 사용자: 3×3

    def test_area_three_wide_two_deep(self):
        """2026-11-21 사용자: 위·아래를 볼 때 3×2, 옆을 볼 때 2×3."""
        sp = make()
        sp.facing = (0, 1)  # 위를 봄, 몸 (8~10, 5~7)
        area = sp.claw_area((9, 8))
        self.assertTrue(sp.tiles <= area)  # 몸 칸도 (2026-12-01)
        area -= sp.tiles
        self.assertEqual({c for c, _ in area}, {8, 9, 10})
        self.assertEqual({r for _, r in area}, {8, 9})
        sp.facing = (1, 0)  # 오른쪽
        area = sp.claw_area((11, 6)) - sp.tiles
        self.assertEqual({c for c, _ in area}, {11, 12})
        self.assertEqual({r for _, r in area}, {5, 6, 7})

    def test_two_separate_parryable_hits(self):
        sp = make()
        attacks = run(sp, 2.0, (9, 8))
        claws = [a for a in attacks if a.parryable]
        self.assertGreaterEqual(len(claws), 2)  # 한 대마다 따로 (각각 패링)
        self.assertTrue(all(a.damage == config.SPIDER_CLAW["damage"] for a in claws[:2]))
        self.assertTrue(all((9, 8) in a.tiles for a in claws[:2]))

    def test_claw_leg_never_stretches(self):
        """앞발 공격 동안 다리 마디 길이가 늘어나지 않는다 (사용자: 고무처럼 늘어남)."""
        from game.enemies.spider_legs import LEG_LENGTHS
        for facing_tile in ((9, 8), (9, 4), (11, 6), (7, 6)):
            sp = make()
            for _ in range(int(1.2 / DT)):
                sp.update(DT, facing_tile, placer(sp, facing_tile))
                for leg in sp.legs.legs[:1] + sp.legs.legs[4:5]:
                    root, knee, foot = sp.legs.joints(leg)
                    thigh, shin = LEG_LENGTHS[leg.pair]
                    self.assertAlmostEqual(math.dist(root, knee), thigh, delta=0.6)
                    self.assertAlmostEqual(math.dist(knee, foot), shin, delta=0.6)

    def test_each_parry_fills_posture(self):
        sp = make()
        sp.on_parried()
        sp.on_parried()
        self.assertAlmostEqual(sp.posture.value, 2 * config.POSTURE_PARRIED_GAIN)


class LeapTest(unittest.TestCase):
    def test_target_locks_before_landing(self):
        sp = make(8, 3)
        sp._start_leap((8, 8))
        run(sp, config.SPIDER_LEAP["crouch"] + 0.01, (8, 8), until=lambda s: s.state == AIR)
        self.assertEqual(sp.state, AIR)
        self.assertEqual(sp.tiles, frozenset())  # 공중에서는 맞지 않음
        air = config.SPIDER_LEAP["air"]
        run(sp, air - config.SPIDER_LEAP["lock_before"] + 0.02, (9, 8))
        self.assertTrue(sp.leap_locked)
        self.assertEqual(sp.leap_target, (9, 8))
        attacks = run(sp, 1.0, (12, 8), until=lambda s: s.state == RECOVER)  # 고정 뒤 도망가도 따라오지 않음
        self.assertEqual(sp.leap_target, (9, 8))
        leap = [a for a in attacks if not a.parryable]
        self.assertEqual(len(leap), 1)
        self.assertTrue(leap[0].dodgeable)
        self.assertIn((9, 8), leap[0].tiles)
        self.assertNotIn((12, 8), leap[0].tiles)
        self.assertNotIn((12, 8), sp.tiles)

    def test_lands_centred_on_target_and_hits_body_area(self):
        sp = make(8, 1)
        sp._start_leap((9, 8))
        wall = open_room()
        can_land = lambda c, r: all(not wall(x, y) for x in range(c, c + 3) for y in range(r, r + 3))  # noqa: E731
        attacks = []
        for _ in range(int(2.0 / DT)):
            sp.update(DT, (9, 8), placer(sp, (9, 8)), (0, 0), can_land)
            attacks += sp.attacks
            if sp.state == RECOVER:
                break
        self.assertEqual(sp.center, (9.5, 8.5))  # 몸 가운데가 목표 칸
        leap = [a for a in attacks if not a.parryable][0]
        self.assertEqual(leap.tiles, sp.tiles)  # 히트박스 = 몸 3×3
        self.assertEqual(leap.knockback, config.SPIDER_LEAP["knockback"])


class WebTest(unittest.TestCase):
    def test_wide_web_leads_moving_player(self):
        sp = make()
        area = sp.wide_web_area((10, 10), (1, 0))
        self.assertEqual(len(area), 16)
        self.assertIn((12, 10), area)  # 2칸 앞이 가운데 쪽

    def test_wide_web_centres_standing_player(self):
        sp = make()
        self.assertIn((10, 10), sp.wide_web_area((10, 10), (0, 0)))

    def test_far_moving_player_gets_wide_web(self):
        sp = make(3, 2)
        run(sp, 0.05, (16, 11), motion=(1, 0))
        self.assertEqual(sp.pattern, WEB_WIDE)

    def test_line_needs_straight_view(self):
        sp = make(3, 5)
        self.assertIsNotNone(sp.line_target((11, 5)))
        self.assertIsNotNone(sp.line_target((11, 7)))  # 몸 높이(3줄) 안
        self.assertIsNone(sp.line_target((11, 8)))
        self.assertIsNone(sp.line_target((15, 5)))  # 사거리 밖
        walls = lambda c, r: open_room()(c, r) or (c, r) == (8, 5)  # noqa: E731
        sp2 = make(3, 5, walls)
        self.assertIsNone(sp2.line_target((10, 5)))  # 벽 너머

    def test_far_standing_aligned_player_gets_line_web(self):
        sp = make(3, 5)
        run(sp, 0.05, (11, 5))
        self.assertEqual(sp.pattern, WEB_LINE)

    def test_shot_roots_player_and_leaves_trail(self):
        webs = WebField()
        webs.shoot((5, 5), (1, 0), 8)
        hit = any(webs.update(DT, open_room(), (9, 5), True) for _ in range(120))
        self.assertTrue(hit)
        self.assertTrue(webs.covers((7, 5)))  # 날아간 자리에 줄이 남음
        self.assertFalse(webs.covers((10, 5)))

    def test_shot_passes_dodging_player_and_stops_at_wall(self):
        webs = WebField()
        webs.shoot((5, 5), (1, 0), 8)
        walls = lambda c, r: (c, r) == (8, 5)  # noqa: E731
        self.assertFalse(any(webs.update(DT, walls, (6, 5), False) for _ in range(120)))
        self.assertFalse(webs.covers((8, 5)))
        self.assertTrue(webs.covers((7, 5)))

    def test_patch_limit_and_expiry(self):
        webs = WebField()
        for k in range(config.SPIDER_WEB_MAX["wide"] + 1):
            webs.add_patch(frozenset({(k, 0)}), "wide")
        self.assertFalse(webs.covers((0, 0)))  # 가장 오래된 것이 사라짐
        webs.update(config.SPIDER_WEB_TIME + 0.1, open_room(), (0, 0), True)
        self.assertEqual(webs.patches, [])


class SnareTest(unittest.TestCase):
    def setUp(self):
        self.grid = Grid(20, 14, 64)
        self.player = Player(self.grid, 5, 5)
        self.inp = InputState()

    def step(self, seconds):
        for _ in range(int(seconds / DT)):
            self.player.update(DT, self.inp)
            self.inp.begin_frame()

    def test_slowed_walks_half_speed(self):
        self.player.snare.slowed = True
        self.inp.press(Action.MOVE_RIGHT)
        self.step(0.99)  # 반 속도면 1초에 2칸: 0.99초에는 둘째 칸으로 가는 중 (논리 칸 = 도착 칸)
        self.assertEqual(self.player.col, 5 + int(config.PLAYER_MOVE_SPEED * config.SPIDER_WEB_SLOW))

    def test_rooted_cannot_walk_but_dodge_frees(self):
        self.player.snare.root()
        self.inp.press(Action.MOVE_RIGHT)
        self.step(0.5)
        self.assertEqual(self.player.col, 5)
        self.inp.press(Action.DODGE)
        self.step(DT * 2)
        self.assertFalse(self.player.snare.rooted)

    def test_root_wears_off(self):
        s = Snare()
        s.root()
        s.update(config.SPIDER_WEB_ROOT_TIME + 0.01)
        self.assertFalse(s.rooted)


class RetreatTest(unittest.TestCase):
    def test_retreats_after_stun_ends_then_reenters_by_leap(self):
        sp = make(8, 5)
        sp.posture.value = 0.9
        sp.on_parried()
        self.assertEqual(sp.state, STUNNED)
        run(sp, config.POSTURE_STUN_TIME - 0.5, (8, 6))
        self.assertEqual(sp.state, STUNNED)  # 기절 중에는 그대로 (공격 기회 보장)
        run(sp, 1.0, (8, 6), until=lambda s: s.state == RETREATING)
        self.assertEqual(sp.state, RETREATING)
        run(sp, 3.0, (8, 6), until=lambda s: s.pattern == LEAP)
        self.assertEqual(sp.pattern, LEAP)  # 멀어진 뒤 도약으로 다시 들어옴
        self.assertTrue(sp.reentry)

    def test_heavy_loss_triggers_retreat_once_per_cooldown(self):
        sp = make(8, 5)
        sp.take_hit(int(config.SPIDER_MAX_HP * config.SPIDER_RETREAT["loss"]), (0, 1))
        run(sp, 0.05, (8, 6))
        self.assertEqual(sp.state, RETREATING)
        sp._rest(0.0)
        sp.take_hit(int(config.SPIDER_MAX_HP * config.SPIDER_RETREAT["loss"]), (0, 1))
        run(sp, 0.05, (8, 6))
        self.assertNotEqual(sp.state, RETREATING)  # 대기 시간 동안은 다시 후퇴하지 않음

    def test_cornered_leaps_instead(self):
        sp = make(1, 1)
        sp.retreat_pending = True
        boxed = lambda c, r: not (1 <= c <= 3 and 1 <= r <= 2)  # noqa: E731 - 거의 갇힌 방
        sp.is_wall = boxed
        run(sp, 0.05, (1, 2), can_place=placer(sp, (1, 2), boxed))
        self.assertEqual(sp.pattern, LEAP)


class StateTest(unittest.TestCase):
    def test_dormant_until_woken_and_dies(self):
        sp = Spider(5, 5, open_room(), dormant=True)
        self.assertEqual(sp.state, DORMANT)
        sp.wake()
        run(sp, config.SPIDER_WAKE_TIME + 0.1, (5, 9))
        self.assertNotEqual(sp.state, DORMANT)
        sp.take_hit(config.SPIDER_MAX_HP, (0, 1))
        self.assertFalse(sp.alive)
        self.assertEqual(sp.tiles, frozenset())


class LegTest(unittest.TestCase):
    def test_planted_feet_do_not_slide(self):
        legs = SpiderLegs()
        legs.update(0.0, (100.0, 100.0), (1, 0), LegPose())
        before = [leg.foot for leg in legs.legs]
        legs.update(DT, (102.0, 100.0), (1, 0), LegPose(), (60.0, 0.0))  # 조금 움직임: 발은 그대로
        self.assertEqual([leg.foot for leg in legs.legs], before)

    def test_walking_alternates_groups(self):
        legs = SpiderLegs()
        x = 100.0
        legs.update(0.0, (x, 100.0), (1, 0), LegPose())
        for _ in range(240):
            x += 96 * DT
            legs.update(DT, (x, 100.0), (1, 0), LegPose(), (96.0, 0.0))
            groups = {leg.group for leg in legs.legs if leg.stepping}
            self.assertLessEqual(len(groups), 1)  # 한 무리씩만 옮김
        for leg in legs.legs:  # 몸을 따라왔음
            self.assertLess(math.dist(leg.foot, legs.target(leg)), 30)

    def test_knee_is_above_root_and_foot(self):
        legs = SpiderLegs()
        legs.update(0.0, (100.0, 100.0), (0, -1), LegPose())
        for leg in legs.legs:
            root, knee, foot = legs.joints(leg)
            self.assertGreater(knee[2], foot[2])
            self.assertGreaterEqual(knee[2], root[2] - 0.5)

    def test_pixels_split_front_and_back(self):
        legs = SpiderLegs()
        legs.update(0.0, (100.0, 100.0), (1, 0), LegPose())
        self.assertTrue(legs.pixels(True))
        self.assertTrue(legs.pixels(False))


class MapTest(unittest.TestCase):
    def test_spider_letter(self):
        m = TileMap.from_text("#####\n#.S.#\n#####")
        self.assertEqual(m.spiders, [(2, 1)])


if __name__ == "__main__":
    unittest.main()


class KnockbackTest(unittest.TestCase):
    def test_leap_hit_pushes_player_out_of_body(self):
        from game.scenes.field_scene import FieldScene
        text = "\n".join(["#" * 14] + ["#" + "." * 12 + "#"] * 10 + ["#" * 14])
        scene = FieldScene(Grid(14, 12, 64), TileMap.from_text(text.replace(".", "P", 1)))
        scene.player = Player(scene.grid, 6, 5, can_enter=scene.can_enter)
        sp = Spider(5, 1, scene.tile_map.is_wall, rng=random.Random(0))
        sp.state, sp.state_left = REST, 0.0
        scene.spiders = [sp]
        sp._start_leap((6, 5))
        inp = InputState()
        for _ in range(int(2.0 / DT)):
            scene.update(DT, inp)
            if sp.state == RECOVER:
                break
        for _ in range(int(0.3 / DT)):
            scene.update(DT, inp)
        tile = (scene.player.col, scene.player.row)
        self.assertNotIn(tile, sp.tiles)  # 몸 밖으로
        self.assertLess(scene.player.hp, scene.player.max_hp)
        gap = max(abs(tile[0] - 6), abs(tile[1] - 5))
        self.assertGreaterEqual(gap, 2 + config.SPIDER_LEAP["knockback"] - 1)  # 몸 가장자리에서 더 밀려남


class ClawVariantTest(unittest.TestCase):
    """2026-11-21 사용자: 앞발로 두 번(지금 박자) / 둘째 다리로 한 번 때리고 엇박으로 쉬었다 다음."""

    def hit_times(self, variant):
        sp = make()
        sp._start_claw((9, 8))
        sp.claw_variant = variant
        sp.state_left = config.SPIDER_CLAW_VARIANTS[variant]["windup"]
        times, t = [], 0.0
        raised = set()
        for _ in range(int(2.0 / DT)):
            sp.update(DT, (9, 8), placer(sp, (9, 8)))
            t += DT
            raised |= set(sp.legs.pose.raised)
            if any(a.parryable for a in sp.attacks):
                times.append(t)
            if len(times) == 2:
                break
        return times, raised

    def test_front_keeps_timing(self):
        times, raised = self.hit_times("front")
        spec = config.SPIDER_CLAW_VARIANTS["front"]
        self.assertAlmostEqual(times[1] - times[0], spec["windup2"], delta=0.02)
        self.assertTrue(raised <= {0, 4})  # 앞발

    def test_mid_hits_off_beat(self):
        times, raised = self.hit_times("mid")
        spec = config.SPIDER_CLAW_VARIANTS["mid"]
        self.assertAlmostEqual(times[1] - times[0], spec["windup2"], delta=0.02)
        self.assertGreater(times[1] - times[0], config.SPIDER_CLAW_VARIANTS["front"]["windup2"] + 0.3)  # 엇박
        self.assertTrue(raised <= {1, 5})  # 둘째 다리

    def test_mid_rests_before_second_raise(self):
        sp = make()
        sp._start_claw((9, 8))
        sp.claw_variant = "mid"
        sp.phase, sp.state_left = 2, config.SPIDER_CLAW_VARIANTS["mid"]["windup2"]
        sp.update(DT, (9, 8), placer(sp, (9, 8)))
        self.assertEqual(sp.claw_raise_progress, 0.0)  # 쉬는 동안 다리를 들지 않음


class DeathTest(unittest.TestCase):
    """2026-11-21 사용자 A안: 휘청 → 뒤집힘 → 떨다 멈춤 → 부서져 사라짐 → 다시 나타남."""

    def test_death_sequence(self):
        from game.enemies.spider import DEATH_CRUMBLE, DEATH_FLIP
        sp = make()
        sp.take_hit(config.SPIDER_MAX_HP, (1, 0))
        self.assertFalse(sp.alive)
        self.assertEqual(sp.tiles, frozenset())
        crumbles = 0
        flipped_at = None
        t = 0.0
        while t < config.SPIDER_RESPAWN_TIME + 0.2:
            sp.update(DT, (2, 2), placer(sp, (2, 2)))
            t += DT
            crumbles += sum(1 for e in sp.effects if e.spec is config.SPIDER_CRUMBLE_EFFECT)
            if flipped_at is None and sp.flipped:
                flipped_at = t
            if sp.alive:
                break
        self.assertLess(flipped_at, DEATH_FLIP)  # 뒤집힘
        self.assertEqual(crumbles, 1)  # 부서지는 이펙트는 한 번
        self.assertTrue(sp.alive)  # 다시 나타남
        self.assertEqual((sp.col, sp.row), sp.spawn)

    def test_dead_legs_keep_length_and_turn_over_with_body(self):
        """2026-11-21 사용자: 다리 길이가 길어짐·얼굴이 바뀜 → 서 있던 다리 모양 그대로 몸과 같이 화면 안에서 돌아 넘어감."""
        from game.enemies.spider_legs import LEG_LENGTHS
        sp = make()
        sp.take_hit(config.SPIDER_MAX_HP, (1, 0))
        for _ in range(int(1.2 / DT)):
            sp.update(DT, (2, 2), placer(sp, (2, 2)))
        self.assertAlmostEqual(abs(sp.spin_angle), math.pi, places=3)
        pivot = sp.legs.center[1] + sp.legs.pose.height
        up = 0
        for leg in sp.legs.legs:
            root, knee, foot = sp.legs.joints(leg)
            thigh, shin = LEG_LENGTHS[leg.pair]
            self.assertAlmostEqual(math.dist(root, knee), thigh, delta=0.6)
            self.assertAlmostEqual(math.dist(knee, foot), shin, delta=0.6)
            up += sp.legs.screen(foot)[1] > pivot
        self.assertGreaterEqual(up, 4)  # 넘어가 다리가 하늘로


class SideDeathTest(unittest.TestCase):
    """2026-11-21 사용자: 측면은 굴릴 때 얼굴·다리 자리가 달라짐, 다리와 몸이 사라지는 때가 다름."""

    def test_side_view_spins_sprite_and_legs_together(self):
        from game.enemies.spider import DEATH_CRUMBLE, DEATH_FLIP
        sp = make()
        sp.facing = (1, 0)
        sp.take_hit(config.SPIDER_MAX_HP, (-1, 0))  # 앞에서 맞음 → 뒤로 넘어감 (반시계)
        for _ in range(int(DEATH_FLIP / DT) + 2):
            sp.update(DT, (2, 2), placer(sp, (2, 2)))
        self.assertAlmostEqual(sp.spin_angle, math.pi, places=3)
        self.assertAlmostEqual(sp.legs.pose.spin, sp.spin_angle)
        cx, cy = sp.legs.center
        top = cy + sp.legs.pose.height
        up = sum(sp.legs.screen(sp.legs.joints(leg)[2])[1] > top for leg in sp.legs.legs)
        self.assertGreaterEqual(up, 4)  # 가까운 쪽 다리는 하늘로 (먼 쪽은 몸 뒤로 처져 몸에 가려짐)
        for _ in range(int((DEATH_CRUMBLE + 0.2 - DEATH_FLIP) / DT)):
            sp.update(DT, (2, 2), placer(sp, (2, 2)))
        self.assertAlmostEqual(sp.legs.pose.fade, sp.death_fade)  # 다리와 몸이 같은 시간표로 사라짐
        self.assertGreater(sp.death_fade, 0.0)

    def test_no_white_flash_on_death(self):
        sp = make()
        sp.take_hit(config.SPIDER_MAX_HP, (0, 1))
        self.assertEqual(sp.flash_left, 0.0)


class ShockXrayTest(unittest.TestCase):
    """2026-11-21 사용자: 감전당할 때 거미 내부도."""

    def test_xray_images_exist_for_each_view(self):
        import os
        for view in ("south", "north", "east"):
            for tone in ("light", "dark"):
                self.assertTrue(os.path.exists(config.SPIDER_IMAGE_DIR / f"xray_{view}_{tone}.png"))
            for part in ("rim", "charge"):  # 전기 테두리·파랗게 달아오른 몸 (골렘과 같음)
                self.assertTrue(os.path.exists(config.SPIDER_IMAGE_DIR / f"shock_{view}_{part}.png"))

    def test_shock_shakes_body(self):
        sp = make()
        for _ in range(10):
            sp.add_charge()
        sp.discharge()
        seen = set()
        for _ in range(int(0.8 / DT)):
            sp.update(DT, (2, 2), placer(sp, (2, 2)))
            seen.add(sp.charge.shock_jitter)
        self.assertGreater(len(seen), 2)  # 감전 동안 몸이 파르르 떨림

    def test_shocked_legs_show_bone_line(self):
        legs = SpiderLegs()
        legs.update(0.0, (100.0, 100.0), (0, -1), LegPose())
        colors = {k: (10, 8, 14) for k in config.COLOR_SPIDER_LEG}
        colors["xray"], colors["xray_glow"] = config.SPIDER_XRAY_LIGHT
        runs = legs.pixels(False, colors) + legs.pixels(True, colors)
        self.assertIn(config.SPIDER_XRAY_LIGHT[0], {c for *_, c in runs})
        self.assertIn(config.SPIDER_XRAY_LIGHT[1], {c for *_, c in runs})
