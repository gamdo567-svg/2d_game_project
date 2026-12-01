"""함정 테스트 (pico2d 없이): 가시 주기·한 번만 맞음·점프/회피로 피함, 도끼 왕복·회피로만 피함·밀려남, 몬스터는 안 맞음, 맵 글자."""
import unittest

from game import config
from game.combat.enemy_attack import AVOIDED, HIT, EnemyAttack
from game.combat.traps import RETRACT, REST, UP, WARN, AxeTrap, SpikeTrap
from game.input.input_state import Action, InputState
from game.player.player import Player
from game.scenes.field_scene import FieldScene
from game.world.grid import Grid
from game.world.tile_map import TileMap

DT = 1 / 120


def room(lines):
    if not any("P" in ln for ln in lines):
        i = next(i for i, ln in enumerate(lines) if "." in ln)
        lines = list(lines)
        lines[i] = lines[i].replace(".", "P", 1)
    scene = FieldScene(Grid(len(lines[0]), len(lines), 64), TileMap.from_text("\n".join(lines)))
    return scene


class SpikeTest(unittest.TestCase):
    def test_cycle_and_frames(self):
        spec = config.TRAP_SPIKE
        trap = SpikeTrap(3, 3)
        seen = []
        for _ in range(int((spec["rest"] + spec["warn"] + spec["up"] + spec["retract"]) / DT)):
            trap.update(DT)
            if not seen or seen[-1] != trap.phase[0]:
                seen.append(trap.phase[0])
        self.assertEqual(seen[:4], [REST, WARN, UP, RETRACT])
        trap.time = spec["rest"] + spec["warn"] + spec["up"] / 2
        self.assertTrue(trap.dangerous)
        self.assertEqual(trap.frame, 3)

    def test_standing_player_hit_once_per_rise(self):
        lines = ["#######", "#.....#", "#..^..#", "#.....#", "#######"]
        scene = room(lines)
        scene.player = Player(scene.grid, 3, 2, can_enter=scene.can_enter)
        spec = config.TRAP_SPIKE
        period = spec["rest"] + spec["warn"] + spec["up"] + spec["retract"]
        inp = InputState()
        hps = []
        for _ in range(int(period / DT)):
            scene.update(DT, inp)
            hps.append(scene.player.hp)
        self.assertEqual(scene.player.max_hp - scene.player.hp, spec["damage"])  # 한 번만

    def test_dodging_through_raised_spike_hits(self):
        """회피로 0.25초에 2칸을 지나가도 중간 칸의 솟은 가시를 밟음 (2026-12-01 사용자: 회피 무적일 때 피해짐 —
        논리적 칸이 회피 시작과 동시에 도착 칸이 되어 중간 칸을 건너뛰던 문제, 함정은 보이는 자리로 판정)."""
        from game.scenes.field_scene import FieldScene
        from game.world.tile_map import TileMap
        lines = ["##########",
                 "#..P^....#",
                 "##########"]
        scene = FieldScene(Grid(10, 3, 64), TileMap.from_text("\n".join(lines)))
        scene.spikes[0].time = config.TRAP_SPIKE["rest"] + config.TRAP_SPIKE["warn"] + 0.05  # 솟아 있음
        hp = scene.player.hp
        inp = InputState()
        inp.press(Action.MOVE_RIGHT)
        inp.press(Action.DODGE)
        for _ in range(20):
            scene.update(DT, inp)
            inp.begin_frame()
        self.assertEqual(scene.player.col, 5)  # 가시 칸을 지나 도착
        self.assertEqual(hp - scene.player.hp, config.TRAP_SPIKE["damage"])

    def test_jump_and_dodge_do_not_avoid_spike(self):
        """2026-12-01 사용자 결정: 테슬라를 뺀 함정은 점프·회피·패링으로 못 피함 (비켜서야 함)."""
        grid = Grid(10, 10, 64)
        trap = SpikeTrap(5, 5)
        trap.time = config.TRAP_SPIKE["rest"] + config.TRAP_SPIKE["warn"] + 0.01
        attack = trap.attack()
        self.assertFalse(attack.jumpable or attack.dodgeable or attack.parryable)
        jumper = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.JUMP)
        for _ in range(int(0.3 / DT)):
            jumper.update(DT, inp)
            inp.begin_frame()
        self.assertEqual(jumper.receive_attack(attack), HIT)
        dodger = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.DODGE)
        dodger.update(DT, inp)
        self.assertTrue(dodger.is_invincible)
        attack = EnemyAttack(frozenset({(dodger.col, dodger.row)}), attack.damage, dodgeable=False, jumpable=False)
        self.assertEqual(dodger.receive_attack(attack), HIT)

    def test_no_perfect_dodge_from_trap(self):
        grid = Grid(10, 10, 64)
        player = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.DODGE)
        player.update(DT, inp)
        trap = SpikeTrap(5, 5)  # 회피를 시작한 칸
        trap.time = config.TRAP_SPIKE["rest"] + config.TRAP_SPIKE["warn"] + 0.01
        attack = trap.attack()
        player.receive_attack(attack)
        self.assertFalse(player.last_perfect_dodge)

    def test_neighbours_out_of_phase(self):
        scene = room(["######", "#.^^.#", "######"])
        a, b = scene.spikes
        self.assertNotAlmostEqual(a.time, b.time)


class AxeTest(unittest.TestCase):
    def test_swings_seven_tiles_vertically(self):
        """위아래로 세로 7칸 (2026-11-29 사용자: 좌우가 아니라 위아래, 범위 2배)."""
        axe = AxeTrap(5, 5)
        tiles = set()
        for _ in range(int(config.TRAP_AXE["period"] / DT)):
            axe.update(DT)
            tiles.add(axe.blade_tile)
        self.assertEqual(tiles, {(5, r) for r in range(2, 9)})
        self.assertEqual(axe.tiles, frozenset(tiles))

    def test_perspective_near_is_bigger(self):
        axe = AxeTrap(5, 5)
        period = config.TRAP_AXE["period"]
        axe.time = period / 4  # 위 끝 (안쪽, 멀리)
        far, far_h = axe.depth_scale, axe.blade_height
        axe.time = period * 3 / 4  # 아래 끝 (보는 사람 쪽, 가까이)
        near = axe.depth_scale
        axe.time = 0.0  # 가운데: 바닥을 스침
        self.assertGreater(near, 1.0)
        self.assertLess(far, 1.0)
        self.assertLess(axe.blade_height, far_h)

    def test_nothing_avoids_axe(self):
        """2026-12-01 사용자 결정: 도끼도 회피·점프·패링으로 못 피함."""
        axe = AxeTrap(5, 5)
        attack = axe.attack()
        self.assertFalse(attack.dodgeable or attack.jumpable or attack.parryable)
        grid = Grid(10, 10, 64)
        dodger = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.DODGE)
        dodger.update(DT, inp)
        self.assertTrue(dodger.is_invincible)
        self.assertEqual(dodger.receive_attack(EnemyAttack(frozenset({(dodger.col, dodger.row)}), 20,
                                                            **{k: getattr(attack, k) for k in ("parryable", "dodgeable",
                                                                                              "jumpable")})), HIT)

    def test_hit_pushes_player_along_swing(self):
        lines = ["#######"] + ["#.....#"] * 3 + ["#..A..#"] + ["#.....#"] * 3 + ["#######"]
        scene = room(lines)
        axe = scene.axes[0]
        scene.player = Player(scene.grid, 3, 5, can_enter=scene.can_enter)  # 축 바로 위 칸
        inp = InputState()
        for _ in range(int(1.0 / DT)):
            scene.update(DT, inp)
            if scene.player.hp < scene.player.max_hp:
                break
        self.assertEqual(scene.player.max_hp - scene.player.hp, config.TRAP_AXE["damage"])
        for _ in range(int(0.3 / DT)):
            scene.update(DT, inp)
        self.assertEqual(scene.player.col, 4)  # 날이 지나는 세로줄 밖(오른쪽)으로
        self.assertEqual(scene.player.row, 5)
        self.assertEqual(scene.player.max_hp - scene.player.hp, config.TRAP_AXE["damage"])  # 또 맞지 않음

    def test_hit_once_per_pass(self):
        axe = AxeTrap(5, 5)
        hits = 0
        for _ in range(int(config.TRAP_AXE["period"] / DT)):
            axe.update(DT, (5, 8))
            attack = axe.attack()
            if attack and (5, 8) in attack.tiles:
                axe.on_hit()
                hits += 1
        self.assertEqual(hits, 1)  # 한 번 왕복에 위 끝 칸을 지나는 동안 한 번


class MonsterSafeTest(unittest.TestCase):
    def test_monsters_not_hit(self):
        lines = ["#########", "#.......#", "#..^G...#", "#.......#", "#########"]
        scene = room(lines)
        golem = scene.golems[0]
        golem.col, golem.row = scene.spikes[0].tile
        hp = golem.hp
        inp = InputState()
        for _ in range(int(4.0 / DT)):
            scene.update(DT, inp)
        self.assertEqual(golem.hp, hp)


class MapTest(unittest.TestCase):
    def test_letters(self):
        m = TileMap.from_text("#####\n#^A.#\n#####")
        self.assertEqual(m.spikes, [(1, 1)])
        self.assertEqual(m.axes, [(2, 1)])
        self.assertFalse(m.is_wall(1, 1))


if __name__ == "__main__":
    unittest.main()
