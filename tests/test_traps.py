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

    def test_jump_and_dodge_avoid_spike(self):
        grid = Grid(10, 10, 64)
        trap = SpikeTrap(5, 5)
        trap.time = config.TRAP_SPIKE["rest"] + config.TRAP_SPIKE["warn"] + 0.01
        attack = trap.attack()
        self.assertTrue(attack.jumpable and attack.dodgeable and not attack.parryable)
        jumper = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.JUMP)
        for _ in range(int(0.3 / DT)):
            jumper.update(DT, inp)
            inp.begin_frame()
        self.assertEqual(jumper.receive_attack(attack), AVOIDED)
        dodger = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.DODGE)
        dodger.update(DT, inp)
        self.assertTrue(dodger.is_invincible)
        moved = EnemyAttack(frozenset({(dodger.col, dodger.row)}), 15, dodgeable=True, jumpable=True)
        self.assertEqual(dodger.receive_attack(moved), AVOIDED)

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
    def test_swings_three_tiles(self):
        axe = AxeTrap(5, 5)
        cols = set()
        for _ in range(int(config.TRAP_AXE["period"] / DT)):
            axe.update(DT)
            cols.add(axe.blade_tile[0])
        self.assertEqual(cols, {4, 5, 6})
        self.assertEqual(axe.tiles, frozenset({(4, 5), (5, 5), (6, 5)}))

    def test_only_dodge_avoids(self):
        axe = AxeTrap(5, 5)
        attack = axe.attack()
        self.assertTrue(attack.dodgeable and not attack.jumpable and not attack.parryable)
        grid = Grid(10, 10, 64)
        jumper = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.JUMP)
        for _ in range(int(0.3 / DT)):
            jumper.update(DT, inp)
            inp.begin_frame()
        self.assertEqual(jumper.receive_attack(attack), HIT)

    def test_hit_pushes_player_along_swing(self):
        lines = ["#########", "#.......#", "#...A...#", "#.......#", "#########"]
        scene = room(lines)
        axe = scene.axes[0]
        scene.player = Player(scene.grid, 5, 2, can_enter=scene.can_enter)  # 축 오른쪽 칸
        inp = InputState()
        for _ in range(int(1.0 / DT)):
            scene.update(DT, inp)
            if scene.player.hp < scene.player.max_hp:
                break
        self.assertEqual(scene.player.max_hp - scene.player.hp, config.TRAP_AXE["damage"])
        for _ in range(int(0.3 / DT)):
            scene.update(DT, inp)
        self.assertEqual(scene.player.col, 6)  # 날이 오른쪽으로 가며 밀어냄
        self.assertEqual(axe.row, scene.player.row)

    def test_hit_once_per_pass(self):
        axe = AxeTrap(5, 5)
        hits = 0
        for _ in range(int(config.TRAP_AXE["period"] / DT)):
            axe.update(DT, (6, 5))
            attack = axe.attack()
            if attack and (6, 5) in attack.tiles:
                axe.on_hit()
                hits += 1
        self.assertEqual(hits, 1)  # 한 번 왕복에 오른쪽 칸을 지나는 동안 한 번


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
