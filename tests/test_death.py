"""주인공 사망 테스트 (2026-12-04 사용자 결정): 체력 0 → 쓰러짐 → YOU DIED 판 → 지금 방 입구에서 부활,
아무것도 잃지 않음, 그 방 몬스터는 처음 상태로, 어그로가 풀림, 부활 직후 잠깐 무적, 사망 소리."""
import struct
import unittest

from game import config
from game.combat.enemy_attack import AVOIDED, EnemyAttack, HIT, MISSED
from game.input.input_state import Action, InputState
from game.player.death import BANNER, DONE, FADE_IN, FADE_OUT, FALL, DeathSequence
from game.player.facing import Facing
from game.player.inventory import Potion
from game.player.player import death_sheet_path
from game.player.state_machine import DEAD, IDLE
from game.scenes.field_scene import FieldScene
from game.scenes.stage import Stage
from tests.test_player import make_player
from tests.test_stage import ROOM_A, ROOM_B, idle, write_maps

DT = 1 / 60
D = config.PLAYER_DEATH


def kill(player):
    here = frozenset({(player.col, player.row)})
    return player.receive_attack(EnemyAttack(here, player.hp + 10, dodgeable=False))


def run_scene(scene, seconds, press=None):
    inp = InputState()
    for _ in range(round(seconds / DT)):
        inp.begin_frame()
        if press is not None:
            inp.press(press)
            inp.release(press)
        scene.update(DT, inp)


class DeathSequenceTest(unittest.TestCase):
    def test_phases_in_order_and_revive_once(self):
        seq = DeathSequence()
        phases, revives = [], 0
        for _ in range(round(20 / DT)):
            seq.update(DT)
            revives += seq.revive_now
            if not phases or phases[-1] != seq.phase:
                phases.append(seq.phase)
        self.assertEqual(phases, [FALL, BANNER, FADE_OUT, FADE_IN, DONE])
        self.assertEqual(revives, 1)

    def test_banner_skip_only_after_delay(self):
        seq = DeathSequence()
        seq.update(D["fall_time"] + D["lie_time"] + DT)
        self.assertEqual(seq.phase, BANNER)
        seq.update(DT, skip_pressed=True)  # 판이 막 떴을 때는 넘기지 못함
        self.assertEqual(seq.phase, BANNER)
        seq.update(D["banner_skip_after"])
        seq.update(DT, skip_pressed=True)
        self.assertEqual(seq.phase, FADE_OUT)

    def test_shade_goes_black_before_revive(self):
        seq = DeathSequence()
        while not seq.revive_now:
            before = seq.shade
            seq.update(DT)
        self.assertAlmostEqual(before, 1.0, delta=0.05)


class PlayerDeathTest(unittest.TestCase):
    def setUp(self):
        self.player = make_player()

    def test_hp_zero_dies_instead_of_refill(self):
        self.assertEqual(kill(self.player), HIT)
        self.assertEqual(self.player.hp, 0)
        self.assertEqual(self.player.state, DEAD)
        self.assertTrue(self.player.is_dead)
        # 쓰러진 뒤에는 맞지 않고 움직이지 않음
        self.assertEqual(kill(self.player), MISSED)
        inp = InputState()
        inp.press(Action.MOVE_RIGHT)
        col = self.player.col
        self.player.update(0.5, inp)
        self.assertEqual(self.player.col, col)

    def test_burn_can_kill(self):
        self.player.hp = 1
        self.player.burn.ignite()
        for _ in range(round(2 / DT)):
            self.player.update(DT, InputState())
        self.assertTrue(self.player.is_dead)

    def test_revive_keeps_items_and_guards(self):
        inv = self.player.inventory
        items = dict(inv.bag)
        self.player.enchant.active = config.SWORD_ELEMENTS[0]
        kill(self.player)
        self.player.revive(self.player.grid, 2, 2, Facing.UP)
        self.assertEqual(self.player.state, IDLE)
        self.assertEqual(self.player.hp, self.player.max_hp)
        self.assertEqual((self.player.col, self.player.row, self.player.facing), (2, 2, Facing.UP))
        self.assertIsNone(self.player.enchant.active)  # 검 속성은 풀림
        self.assertEqual(inv.bag, items)  # 아무것도 잃지 않음
        here = frozenset({(2, 2)})
        self.assertEqual(self.player.receive_attack(EnemyAttack(here, 10, dodgeable=False, jumpable=False)), AVOIDED)
        self.player.update(D["revive_guard"] + 0.1, InputState())
        self.assertEqual(self.player.receive_attack(EnemyAttack(here, 10, dodgeable=False)), HIT)

    def test_death_sheets(self):
        for view in ("front", "side", "back"):
            with open(death_sheet_path(view), "rb") as f:
                w, h = struct.unpack(">II", f.read(24)[16:24])
            self.assertEqual(h, config.PLAYER_DEATH_FRAME)
            self.assertEqual(w % config.PLAYER_DEATH_FRAME, 0)
            self.assertGreaterEqual(w // config.PLAYER_DEATH_FRAME, 4)


class SceneDeathTest(unittest.TestCase):
    def setUp(self):
        self.stage = Stage(write_maps(ROOM_A, ROOM_B))
        self.stage._arrive(1, "back")  # 곡괭이꾼 방, 아래 문 앞 (6, 1)
        self.room = self.stage.room
        self.player = self.stage.player

    def test_death_then_revive_at_room_entry_with_monsters_reset(self):
        room, player = self.room, self.player
        miner = room.miners[0]
        room.aggro.on_hit(miner)
        miner.hp -= 50
        player.enter_room(room.grid, 3, 3, Facing.RIGHT, room.can_enter)
        player.inventory.add(Potion("potion_small"))
        bag = dict(player.inventory.bag)
        kill(player)
        idle(self.stage, DT * 2)
        self.assertIsNotNone(room.death)
        self.assertIsNone(room.aggro.target)  # 어그로가 풀림
        names = [e.name for e in room.sounds.events]
        idle(self.stage, D["fall_time"] + D["lie_time"] + 0.1)
        names += [e.name for e in room.sounds.take()]
        self.assertIn("player_death", names)
        self.assertIn("you_died", names)
        idle(self.stage, D["banner_time"] + D["fade_out_time"] + D["black_hold"] + D["fade_in_time"] + 0.2)
        self.assertIsNone(room.death)
        self.assertEqual(player.state, IDLE)
        self.assertEqual((player.col, player.row), (6, 1))  # 들어온 문 앞
        self.assertEqual(player.hp, player.max_hp)
        self.assertEqual(player.inventory.bag, bag)
        new_miner = room.miners[0]
        self.assertIsNot(new_miner, miner)
        self.assertEqual(new_miner.hp, config.MINER_MAX_HP)  # 처음 상태 (휴면으로 섰다가 가까우면 다시 깨어남)
        self.assertEqual(self.stage.index, 1)

    def test_world_keeps_running_while_dead(self):
        """쓰러져 있는 동안에도 몬스터·함정이 멈추지 않음 (2026-12-04 사용자: 바로 멈춰 어색함). 새로 깨어나는 몬스터는 없음."""
        room = self.room
        miner = room.miners[0]
        room.aggro.on_hit(miner)
        kill(self.player)
        idle(self.stage, DT * 2)
        before = (miner.state, miner.state_left)
        idle(self.stage, 0.5)
        self.assertNotEqual((miner.state, miner.state_left), before)
        self.assertIsNone(room.aggro.target)

    def test_monsters_finish_attack_then_rest(self):
        """쓰러지면 몬스터는 하던 공격만 마치고 새 행동 없이 쉼 (2026-12-04 사용자: 쓰러진 몸을 계속 공격해 어색함)."""
        room = self.room
        miner = room.miners[0]
        room.aggro.on_hit(miner)
        self.player.enter_room(room.grid, 5, 2, Facing.DOWN, room.can_enter)  # 곡괭이꾼 바로 위
        idle(self.stage, 2.0)  # 깨어나 공격을 시작
        kill(self.player)
        rested = False
        inp = InputState()
        for _ in range(round(6.0 / DT)):  # 부활(쓰러짐·머묾·판) 전까지
            inp.begin_frame()
            self.stage.update(DT, inp)
            if miner.state == "rest":
                rested = True  # 하던 공격(박힌 곡괭이 뽑기까지)을 마침
            elif rested:
                self.fail(f"쉬다가 새 행동: {miner.state}")
            if rested:
                self.assertEqual(miner.attacks, [])
        self.assertTrue(miner.calm)
        self.assertTrue(rested)

    def test_g_while_dead_does_not_open_inventory_or_chest(self):
        kill(self.player)
        idle(self.stage, DT * 2)
        run_scene(self.room, DT * 3, press=Action.INVENTORY)
        self.assertFalse(self.room.inventory_panel.open)

    def test_skip_banner_with_attack(self):
        kill(self.player)
        idle(self.stage, D["fall_time"] + D["lie_time"] + D["banner_skip_after"] + 0.1)
        self.assertEqual(self.room.death.phase, BANNER)
        run_scene(self.room, DT * 2, press=Action.ATTACK)
        self.assertEqual(self.room.death.phase, FADE_OUT)

    def test_first_room_revives_at_start(self):
        scene = FieldScene(map_path=write_maps(ROOM_A)[0])
        start = (scene.player.col, scene.player.row)
        scene.player.enter_room(scene.grid, 1, 1, Facing.LEFT, scene.can_enter)
        kill(scene.player)
        run_scene(scene, 15)
        self.assertEqual((scene.player.col, scene.player.row), start)


if __name__ == "__main__":
    unittest.main()
