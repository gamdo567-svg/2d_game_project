"""함정 3차 테스트 (2026-12-04 사용자 결정: 내려찍는 천장 블록 X · 돌아다니는 톱날 Z · 무너지는 바닥 V)."""
import unittest

from game import config
from game.combat.traps3 import CRACKING, DOWN, HOLE, INTACT, WARN, Crusher, CrumbleFloor, SawBlade, saw_track
from game.input.input_state import Action, InputState
from game.player.facing import Facing
from game.scenes.field_scene import FieldScene
from game.world.tile_map import TileMap

DT = 1 / 60


def open_room(cols=12, rows=6):
    return lambda c, r: not (0 < c < cols - 1 and 0 < r < rows - 1)


class CrusherTest(unittest.TestCase):
    def test_hits_only_right_after_slam(self):
        c = Crusher(3, 3)
        spec = config.TRAP_CRUSHER
        hits, slams = [], 0
        for k in range(round(c.period * 2 / DT)):
            c.update(DT)
            slams += c.slammed
            a = c.attack()
            if a:
                hits.append(k * DT)
                c.has_hit = True
        self.assertEqual(slams, 2)
        self.assertEqual(len(hits), 2)  # 한 번 내려올 때 한 번
        self.assertIsNone(Crusher(3, 3).attack())  # 올라가 있을 때는 안전
        c2 = Crusher(3, 3)
        c2.update(spec["rest"] + spec["warn"] / 2)
        self.assertEqual(c2.phase[0], WARN)
        self.assertGreater(c2.warn_level, 0.0)
        self.assertEqual(c2.height, 1.0)
        c2.update(spec["warn"] / 2 + spec["drop"] + 0.01)
        self.assertEqual(c2.phase[0], DOWN)
        self.assertEqual(c2.height, 0.0)


class SawTest(unittest.TestCase):
    def test_track_is_longer_floor_line(self):
        horizontal, lo, hi = saw_track(4, 2, open_room())
        self.assertTrue(horizontal)
        self.assertEqual((lo, hi), (1, 10))

    def test_moves_bounces_and_hits_once_per_pass(self):
        saw = SawBlade(1, 2, open_room())
        seen = set()
        for _ in range(round(8 / DT)):
            saw.update(DT)
            seen.add(saw.blade_tile)
            self.assertTrue(1 <= saw.pos <= 10)
        self.assertEqual({t[0] for t in seen}, set(range(1, 11)))  # 홈 끝에서 끝까지
        a = saw.attack()
        self.assertIsNotNone(a)
        saw.on_hit()
        self.assertIsNone(saw.attack())  # 같은 칸을 지나는 동안 다시 안 맞음
        self.assertEqual(a.side_push, (0, 1))


class CrumbleTest(unittest.TestCase):
    def test_cracks_when_stepped_then_hole_then_mends(self):
        f = CrumbleFloor(2, 2)
        spec = config.TRAP_CRUMBLE
        f.update(DT, (0, 0))
        self.assertEqual(f.state, INTACT)
        f.update(DT, (2, 2))
        self.assertEqual(f.state, CRACKING)
        self.assertTrue(f.cracked)
        self.assertIsNone(f.attack())  # 금이 가는 동안은 안전 (빨리 건너면 됨)
        f.update(spec["crack"] + 0.01, None)
        self.assertEqual(f.state, HOLE)
        self.assertTrue(f.collapsed)
        self.assertIsNotNone(f.attack())
        f.update(spec["hole"] + 0.01, None)
        f.update(spec["mend"] + 0.01, None)
        self.assertEqual(f.state, INTACT)


class SceneCrumbleFallTest(unittest.TestCase):
    def test_fall_returns_to_last_safe_tile(self):
        lines = ["########",
                 "#......#",
                 "#.VVV..#",
                 "#......#",
                 "########"]
        scene = FieldScene(tile_map=TileMap.from_text("\n".join(lines) + "\n"), respawn=False)
        player = scene.player
        player.enter_room(scene.grid, 1, 2, Facing.RIGHT, scene.can_enter)
        inp = InputState()
        inp.press(Action.MOVE_RIGHT)
        for _ in range(round(0.3 / DT)):  # (2, 2) 위로 한 칸
            inp.begin_frame()
            scene.update(DT, inp)
        inp.release(Action.MOVE_RIGHT)
        for _ in range(round(1.0 / DT)):  # 그 자리에 서 있음 → 무너져 떨어짐
            inp.begin_frame()
            scene.update(DT, inp)
            if player.hp < player.max_hp:
                break
        self.assertLess(player.hp, player.max_hp)
        self.assertTrue(player.falling)  # 바로 사라지지 않고 구멍으로 빨려 들어감 (같은 날 사용자)
        self.assertEqual((player.col, player.row), player.fall_tile)  # 무너진 칸에서 빨려 들어감
        self.assertIn(player.fall_tile, {(2, 2), (3, 2), (4, 2)})
        for _ in range(round((config.TRAP_CRUMBLE_FALL["time"] + 0.1) / DT)):
            inp.begin_frame()
            scene.update(DT, inp)
        self.assertFalse(player.falling)
        self.assertEqual((player.col, player.row), (1, 2))  # 들어오기 전 칸에 다시 나타남
        self.assertGreater(player.revive_guard_left, 0.0)  # 잠깐 무적

    def test_new_trap_letters_load(self):
        tm = TileMap.from_text("#####\n#XZV#\n#####\n")
        self.assertEqual((tm.crushers, tm.saws, tm.crumbles), ([(1, 1)], [(2, 1)], [(3, 1)]))
        self.assertFalse(tm.is_wall(1, 1))
        scene = FieldScene(tile_map=tm, respawn=False)
        self.assertEqual((len(scene.crushers), len(scene.saws), len(scene.crumbles)), (1, 1, 1))
        self.assertIn("saw_loop", scene.loops)


if __name__ == "__main__":
    unittest.main()


class PairTimingTest(unittest.TestCase):
    """둘씩 붙은 도끼·화살 (2026-12-04 사용자: 타이밍을 더 어긋나게 해 사이로 피하게)."""

    def test_adjacent_pairs_half_period_apart(self):
        from game.scenes.field_scene import pair_offset
        for kind, period, split in (("axe", config.TRAP_AXE["period"], 0.25), ("arrow", config.TRAP_ARROW["period"], 0.5)):
            wave = config.TRAP_WAVE[kind]
            # 미로 생성기가 놓는 짝: 같은 칸 안 가로 둘 (1+3i, 2+3i) / 세로 둘 / 벽 줄 위 둘
            # 미로 한 칸 = MAZE_CELL(4): 칸 바닥 5~7 열·5~7 줄, 벽 줄 8
            for (c, r), (c2, r2) in (((5, 7), (6, 7)), ((6, 6), (7, 6)), ((9, 5), (9, 6)), ((8, 1), (8, 2)), ((1, 8), (2, 8))):
                gap = (pair_offset(wave, period, c2, r2, split) - pair_offset(wave, period, c, r, split)) % period
                self.assertAlmostEqual(min(gap, period - gap), period * split, msg=(kind, c, r))

    def test_axe_pair_never_both_in_middle(self):
        lines = ["#####", "#...#", "#...#", "#...#", "#AA.#", "#...#", "#...#", "#...#", "#####"]
        scene = FieldScene(tile_map=TileMap.from_text("\n".join(lines) + "\n"), respawn=False)
        a, b = scene.axes
        both = 0
        for _ in range(round(config.TRAP_AXE["period"] / DT)):
            a.update(DT)
            b.update(DT)
            both += abs(a.swing) < 1 and abs(b.swing) < 1
        self.assertEqual(both, 0)  # 두 날이 한꺼번에 가운데 줄을 막지 않음 → 사이로 지나갈 틈
