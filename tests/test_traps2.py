"""함정 2차 테스트 (pico2d 없이): 화살 발사 벽(패링하면 부서짐·회피하면 지나감)·불길 분출구(맞으면 불이 붙음·한 번만)·
굴러오는 바위(압력판으로 시작·한 번 맞고 옆으로 튕김·벽에서 부서지고 다시 생김)·전기 기둥(점프로만 넘음)·맵 글자."""
import unittest

from game import config
from game.combat.enemy_attack import AVOIDED, HIT, PARRIED
from game.combat.traps import (ACTIVE, IDLE, RUMBLE, ArrowTrap, BoulderTrap, FlameVent, TeslaPair, open_direction,
                               pair_teslas)
from game.input.input_state import Action, InputState
from game.player.player import Player
from game.scenes.field_scene import FieldScene
from game.world.grid import Grid
from game.world.tile_map import TileMap

DT = 1 / 120


def walls_from(lines):
    m = TileMap.from_text("\n".join(lines))
    return m, m.is_wall


def scene_of(lines, player):
    """글자 맵 + 주인공 자리 (그 칸에 P 를 넣음; 압력판 위면 장면을 만든 뒤 옮김)."""
    lines = list(lines)
    col, row = player
    i = len(lines) - 1 - row
    on_plate = lines[i][col] == "O"
    if not on_plate:
        lines[i] = lines[i][:col] + "P" + lines[i][col + 1:]
    else:  # 압력판 칸은 그대로 두고 옆 빈 칸에서 시작한 뒤 옮김
        j = next(k for k, ch in enumerate(lines[i]) if ch == "." and k != col)
        lines[i] = lines[i][:j] + "P" + lines[i][j + 1:]
    scene = FieldScene(Grid(len(lines[0]), len(lines), 64), TileMap.from_text("\n".join(lines)))
    if on_plate:
        scene.player = Player(scene.grid, col, row, can_enter=scene.can_enter)
    return scene


def step(scene, seconds, actions=()):
    inp = InputState()
    for _ in range(int(seconds / DT)):
        inp.begin_frame()
        for a in actions:
            inp.press(a)
        scene.update(DT, inp)


ROOM = ["##########",
        "#........#",
        "#........#",
        "#........#",
        "##########"]


class OpenDirectionTest(unittest.TestCase):
    def test_picks_longest_open_side(self):
        _, wall = walls_from(["#####L####",
                              "#........#",
                              "#........#",
                              "##########"])
        self.assertEqual(open_direction(5, 3, wall), (0, -1))

    def test_pairs(self):
        m, wall = walls_from(["##########",
                              "#.T...T..#",
                              "#..T.....#",
                              "##########"])
        self.assertEqual(pair_teslas(m.teslas, wall), [((2, 2), (6, 2))])

    def test_vertical_pair(self):
        m, wall = walls_from(["#########",
                              "#.==T==.#",
                              "#.......#",
                              "#.......#",
                              "#.==T==.#",
                              "#########"])
        (a, b), = pair_teslas(m.teslas, wall)
        pair = TeslaPair(a, b, frozenset(m.rails), wall)
        self.assertFalse(pair.horizontal)
        self.assertEqual((pair.lo, pair.hi), (2, 6))
        self.assertEqual(pair.line_tiles(4), [(4, 2), (4, 3)])


class ArrowTest(unittest.TestCase):
    def test_fires_after_warning_and_breaks_on_wall(self):
        _, wall = walls_from(["##L#######",
                              "#........#",
                              "#........#",
                              "##########"])
        trap = ArrowTrap(2, 3, wall)
        self.assertEqual(trap.d, (0, -1))
        spec = config.TRAP_ARROW
        t = 0.0
        while not trap.arrows and t < spec["period"] + 0.1:
            trap.update(DT)
            t += DT
        self.assertTrue(trap.arrows)
        self.assertAlmostEqual(t, spec["period"], delta=0.02)
        for _ in range(60):
            trap.update(DT)
        self.assertFalse(trap.arrows)  # 벽에 닿아 부서짐

    def test_parry_breaks_dodge_passes(self):
        _, wall = walls_from(ROOM)
        trap = ArrowTrap(0, 2, wall)
        trap.arrows = []
        trap.cycle.time = trap.cycle.period - 1e-3  # 곧 예고
        from game.combat.traps import Arrow
        a = Arrow(3.5, 2.5, (1, 0))
        trap.arrows.append(a)
        trap.on_result(a, AVOIDED)
        self.assertIn(a, trap.arrows)
        trap.on_result(a, PARRIED)
        self.assertNotIn(a, trap.arrows)

    def test_scene_parry_does_not_block(self):
        """2026-12-01 사용자 결정: 화살도 패링으로 못 막음 (맞고 화살은 부서짐)."""
        lines = ["##########",
                 "L........#",
                 "#........#",
                 "##########"]
        scene = scene_of(lines, player=(3, 2))
        trap = scene.arrow_traps[0]
        trap.cycle.time = trap.cycle.period - 0.01  # 곧 발사
        hp = scene.player.hp
        step(scene, 0.05)
        self.assertTrue(trap.arrows)
        while trap.arrows and trap.arrows[0].x < 2.2:  # 화살이 한 칸 앞에 올 때 패링
            step(scene, DT)
        step(scene, DT, [Action.PARRY])
        step(scene, 0.3)
        self.assertEqual(scene.player.hp, hp - config.TRAP_ARROW["damage"])  # 패링해도 맞음
        self.assertFalse(trap.arrows)


class FlameTest(unittest.TestCase):
    def test_ignites_once_per_burst(self):
        lines = ["####F#####",
                 "#........#",
                 "#........#",
                 "#........#",
                 "##########"]
        scene = scene_of(lines, player=(4, 3))
        vent = scene.flame_vents[0]
        self.assertEqual(vent.tiles, [(4, 3), (4, 2), (4, 1)])
        vent.cycle.time = config.TRAP_FLAME["rest"] + config.TRAP_FLAME["warn"] - 0.01
        hp = scene.player.hp
        step(scene, 0.5)
        self.assertEqual(scene.player.hp, hp - config.TRAP_FLAME["damage"] - 0)  # 한 번만 (불 피해는 1초 뒤부터)
        self.assertTrue(scene.player.burn.burning)


class BoulderTest(unittest.TestCase):
    """굴러오는 바위 (2026-12-01): 압력판 없이 interval 초마다 덜컹인 뒤 굴러 나오고, 길이 길면 여러 개가 동시에 굴러감."""
    LINES = ["####K#####",
             "#........#",
             "#........#",
             "#........#",
             "#........#",
             "#........#",
             "##########"]

    def test_rolls_every_interval_and_hits_once_with_side_push(self):
        scene = scene_of(self.LINES, player=(4, 3))
        boulder = scene.boulder_traps[0]
        spec = config.TRAP_BOULDER
        step(scene, spec["interval"] - 0.05)
        self.assertEqual(boulder.state, IDLE)
        self.assertFalse(boulder.rocks)
        step(scene, 0.1)
        self.assertEqual(boulder.state, RUMBLE)  # 저절로 덜컹임
        hp = scene.player.hp
        step(scene, spec["rumble"] + 0.6)
        self.assertEqual(scene.player.hp, hp - spec["damage"])
        self.assertNotIn(scene.player.col, boulder.lanes())  # 길 밖으로 튕겨 남

    def test_stream_of_rocks_crash_at_wall(self):
        lines = ["####K#####"] + ["#........#"] * 20 + ["##########"]
        _, wall = walls_from(lines)
        b = BoulderTrap(4, 21, wall)
        spec = config.TRAP_BOULDER
        crashed, most = 0, 0
        for _ in range(int((spec["interval"] * 3 + 4.0) / DT)):
            b.update(DT)
            crashed += len(b.crashed)
            most = max(most, len(b.rocks))
        self.assertGreaterEqual(most, 2)  # 20칸 길: 앞 바위가 부서지기 전에 다음 바위가 나옴
        self.assertGreaterEqual(crashed, 2)


class TeslaTest(unittest.TestCase):
    """테슬라 코일 한 쌍 (2026-11-30): 레일을 따라 왕복하며 번개 줄이 쓸고 지나감, 점프로만 넘음, 지나갈 때마다 한 번."""
    LINES = ["#########",
             "#=.....=#",
             "#=.....=#",
             "#T.....T#",
             "#.......#",
             "#########"]

    def test_pair_and_range(self):
        scene = scene_of(self.LINES, player=(4, 1))
        pair = scene.tesla_pairs[0]
        self.assertTrue(pair.horizontal)
        self.assertEqual((pair.lo, pair.hi), (2, 4))
        self.assertEqual(list(pair.span), [2, 3, 4, 5, 6])
        self.assertTrue(scene.tile_map.is_wall(1, 3) and scene.tile_map.is_wall(1, 4))  # 레일은 지나갈 수 없음

    def test_sweeps_back_and_forth(self):
        scene = scene_of(self.LINES, player=(4, 1))
        pair = scene.tesla_pairs[0]
        spec = config.TRAP_TESLA
        seen = set()
        for _ in range(int((2 * (pair.hi - pair.lo) / spec["speed"] + 2 * spec["pause"] + 0.05) / DT)):  # 끝까지 갔다 돌아온 직후
            pair.update(DT)
            seen.add(round(pair.pos))
            self.assertTrue(pair.lo <= pair.pos <= pair.hi)
        self.assertEqual(seen, {2, 3, 4})
        self.assertAlmostEqual(pair.pos, 2.0, delta=0.5)  # 끝까지 갔다 돌아옴

    def test_hits_once_per_pass_and_jump_avoids(self):
        scene = scene_of(self.LINES, player=(4, 3))
        pair = scene.tesla_pairs[0]
        hp = scene.player.hp
        step(scene, 0.4)  # 처음 줄(3)에 서 있음 → 한 번만
        self.assertEqual(scene.player.hp, hp - config.TRAP_TESLA["damage"])
        # 점프로 넘으면 안 맞음: 줄 4 에서 기다렸다 번개가 오기 직전에 점프
        scene2 = scene_of(self.LINES, player=(4, 4))
        pair2 = scene2.tesla_pairs[0]
        hp2 = scene2.player.hp
        lead = 0.13 * config.TRAP_TESLA["speed"]  # 웅크렸다 떠오르는 시간(약 0.1초)만큼 미리 누름
        while pair2.pos < 4 - config.TRAP_TESLA["half"] - lead:
            step(scene2, DT)
        step(scene2, DT, [Action.JUMP])
        step(scene2, 0.5)
        self.assertEqual(scene2.player.hp, hp2)


class MapTest(unittest.TestCase):
    def test_letters(self):
        m = TileMap.from_text("\n".join(["#L#F#K####",
                                         "#..O.T.T.#",
                                         "##########"]))
        self.assertTrue(m.is_wall(1, 2) and m.is_wall(3, 2) and m.is_wall(5, 2) and m.is_wall(5, 1))
        self.assertFalse(m.is_wall(3, 1))
        self.assertEqual(m.plates, [(3, 1)])


if __name__ == "__main__":
    unittest.main()
