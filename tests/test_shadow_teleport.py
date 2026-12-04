"""분신 텔포 테스트 (2026-12-04 사용자 결정): 어둠 분신을 오른쪽 클릭하면 분신이 사라지고 그 자리로 순간이동,
원래 자리에 그림자 잔상, 서 있거나 걷거나 공격 후딜에만, 쿨타임 없음, 분신이 보던 방향, 순간 무적, 텔포 소리."""
import unittest

from game import config
from game.combat.enemy_attack import AVOIDED, EnemyAttack, HIT
from game.input.input_state import Action, InputState
from game.player.facing import Facing
from game.player.state_machine import ATTACK, IDLE, JUMP
from game.scenes.field_scene import FieldScene
from tests.test_player import make_player
from tests.test_stage import ROOM_A, write_maps

DT = 1 / 60


class PlayerTeleportTest(unittest.TestCase):
    def setUp(self):
        self.player = make_player(5, 5)
        self.player.clones.spawn(9, 5, Facing.UP)
        self.player.enchant.active = config.SHADOW_ELEMENT  # 어둠이 풀리면 분신이 흩어지므로

    def test_teleport_moves_to_clone_and_removes_it(self):
        self.assertTrue(self.player.teleport_to_clone(9, 5))
        self.assertEqual((self.player.col, self.player.row), (9, 5))
        self.assertEqual(self.player.facing, Facing.UP)  # 분신이 보던 방향
        self.assertEqual(self.player.clones.clones, [])
        self.assertEqual(len(self.player.teleport_ghosts), 1)  # 떠난 자리 잔상
        ghost = self.player.teleport_ghosts[0]
        self.assertEqual((ghost.col, ghost.row), (5, 5))
        self.player.update(config.SHADOW_TELEPORT["ghost_time"] + 0.05, InputState())
        self.assertEqual(self.player.teleport_ghosts, [])

    def test_no_clone_no_teleport(self):
        self.assertFalse(self.player.teleport_to_clone(7, 5))
        self.assertEqual((self.player.col, self.player.row), (5, 5))

    def test_no_cooldown(self):
        self.player.clones.spawn(5, 8, Facing.LEFT)
        self.assertTrue(self.player.teleport_to_clone(9, 5))
        self.assertTrue(self.player.teleport_to_clone(5, 8))
        self.assertEqual((self.player.col, self.player.row, self.player.facing), (5, 8, Facing.LEFT))

    def test_brief_invincibility(self):
        self.player.teleport_to_clone(9, 5)
        here = frozenset({(9, 5)})
        self.assertEqual(self.player.receive_attack(EnemyAttack(here, 10)), AVOIDED)  # 회피로 피하는 공격
        self.player.update(config.SHADOW_TELEPORT["guard"] + 0.05, InputState())
        self.assertEqual(self.player.receive_attack(EnemyAttack(here, 10)), HIT)

    def test_not_while_jumping_or_before_hit(self):
        inp = InputState()
        inp.press(Action.JUMP)
        self.player.update(DT, inp)
        self.assertEqual(self.player.state, JUMP)
        self.assertFalse(self.player.teleport_to_clone(9, 5))
        player = make_player(5, 5)
        player.clones.spawn(9, 5, Facing.UP)
        player.enchant.active = config.SHADOW_ELEMENT
        inp = InputState()
        inp.press(Action.ATTACK)
        player.update(DT, inp)
        self.assertEqual(player.state, ATTACK)
        self.assertFalse(player.teleport_to_clone(9, 5))  # 선딜(판정 전)에는 못 함
        inp.release(Action.ATTACK)
        for _ in range(round(0.4 / DT)):  # 1타 판정 뒤 (후딜)
            inp.begin_frame()
            player.update(DT, inp)
        self.assertEqual(player.state, ATTACK)
        self.assertTrue(player.teleport_to_clone(9, 5))
        self.assertEqual(player.state, IDLE)


class SceneClickTeleportTest(unittest.TestCase):
    def test_right_click_on_clone_teleports_with_sound(self):
        scene = FieldScene(map_path=write_maps(ROOM_A)[0])
        player = scene.player
        player.enter_room(scene.grid, 2, 2, Facing.DOWN, scene.can_enter)
        player.enchant.active = config.SHADOW_ELEMENT
        player.clones.spawn(6, 2, Facing.RIGHT)
        left, bottom, right, _ = scene.grid.tile_to_pixel_rect(6, 2)
        inp = InputState()
        inp.move_mouse((left + right) / 2, bottom + scene.grid.tile_size * 1.2)  # 분신 머리 쪽
        inp.press_mouse_right()
        scene.update(DT, inp)
        self.assertEqual((player.col, player.row), (6, 2))
        self.assertIn("shadow_teleport", [e.name for e in scene.sounds.events])

    def test_right_click_elsewhere_does_nothing(self):
        scene = FieldScene(map_path=write_maps(ROOM_A)[0])
        player = scene.player
        player.enter_room(scene.grid, 2, 2, Facing.DOWN, scene.can_enter)
        player.enchant.active = config.SHADOW_ELEMENT
        player.clones.spawn(6, 2, Facing.RIGHT)
        left, bottom, _, _ = scene.grid.tile_to_pixel_rect(4, 1)
        inp = InputState()
        inp.move_mouse(left + 5, bottom + 5)
        inp.press_mouse_right()
        scene.update(DT, inp)
        self.assertEqual((player.col, player.row), (2, 2))
        self.assertEqual(len(player.clones.clones), 1)


if __name__ == "__main__":
    unittest.main()
