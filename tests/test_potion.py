"""회복 포션 테스트 (2026-12-04 사용자 결정: +10 즉시 / +50 천천히(10초), 인벤 오른쪽 클릭, 1×2 칸에 5개까지, 마시는 동작 0.5초)."""
import unittest

from game import config
from game.input.input_state import InputState
from game.player.inventory import BAG, Inventory, Potion
from game.player.state_machine import DRINK, HURT, IDLE
from game.ui.inventory_panel import InventoryPanel
from tests.test_player import make_player

DT = 1 / 60


def run(player, seconds):
    inp = InputState()
    for _ in range(round(seconds / DT)):
        player.update(DT, inp)
        inp.begin_frame()


def potions(inv, kind):
    return sum(i.count for i in inv.bag.values() if isinstance(i, Potion) and i.kind == kind)


class PotionStackTest(unittest.TestCase):
    def test_stacks_up_to_five_in_one_1x2_slot(self):
        inv = Inventory()
        for _ in range(7):
            inv.add(Potion("potion_small"))
        stacks = sorted(i.count for i in inv.bag.values())
        self.assertEqual(stacks, [2, 5])
        self.assertEqual(Potion("potion_small").size, (1, 2))

    def test_drop_on_same_potion_merges(self):
        inv = Inventory()
        a = inv.add(Potion("potion_large", 3))[1]
        b = (5, 0)
        inv.bag[b] = Potion("potion_large", 4)
        self.assertTrue(inv.move((BAG, b), (BAG, a)))
        self.assertEqual(inv.bag[a].count, 5)
        self.assertEqual(inv.bag[b].count, 2)  # 넘친 만큼 남음

    def test_take_potion_empties_slot(self):
        inv = Inventory()
        inv.add(Potion("potion_small"))
        self.assertTrue(inv.take_potion("potion_small"))
        self.assertEqual(inv.bag, {})
        self.assertFalse(inv.take_potion("potion_small"))


class DrinkTest(unittest.TestCase):
    def setUp(self):
        self.player = make_player()
        self.player.hp = 30

    def test_small_heals_instantly_after_drinking(self):
        before = potions(self.player.inventory, "potion_small")
        self.assertTrue(self.player.start_drink("potion_small"))
        self.assertEqual(self.player.state, DRINK)
        run(self.player, config.POTION_DRINK_TIME * 0.5)
        self.assertEqual(self.player.hp, 30)  # 마시는 중
        run(self.player, config.POTION_DRINK_TIME * 0.6)
        self.assertEqual(self.player.hp, 40)
        self.assertEqual(self.player.state, IDLE)
        self.assertEqual(potions(self.player.inventory, "potion_small"), before - 1)

    def test_large_heals_slowly_over_ten_seconds(self):
        self.player.start_drink("potion_large")
        run(self.player, config.POTION_DRINK_TIME + 0.05)
        run(self.player, 5.0)
        self.assertTrue(50 <= self.player.hp <= 58)  # 약 절반
        run(self.player, 5.5)
        self.assertEqual(self.player.hp, 80)

    def test_hurt_interrupts_and_keeps_potion(self):
        before = potions(self.player.inventory, "potion_small")
        self.player.start_drink("potion_small")
        run(self.player, 0.2)
        self.player.fsm.trigger("hurt")
        self.assertEqual(self.player.state, HURT)
        run(self.player, 1.0)
        self.assertEqual(self.player.hp, 30)
        self.assertEqual(potions(self.player.inventory, "potion_small"), before)

    def test_right_click_in_inventory_drinks(self):
        panel = InventoryPanel()
        panel.open = True
        inv = self.player.inventory
        anchor = next(a for a, i in inv.bag.items() if isinstance(i, Potion) and i.kind == "potion_small")
        left, bottom, right, top = panel.item_rect(anchor, (1, 2))
        inp = InputState()
        inp.move_mouse((left + right) / 2, (bottom + top) / 2)
        inp.press_mouse_right()
        panel.update(inp, self.player)
        self.assertEqual(self.player.state, DRINK)
        self.assertFalse(panel.open)  # 쓰는 순간 인벤이 닫혀 마시는 동작이 보임 (같은 날 사용자)


class BarrierTest(unittest.TestCase):
    """방벽 포션 (2026-12-04 사용자 결정): 어떤 공격이든 한 번 막는 둥근 방벽."""

    def setUp(self):
        from game.combat.enemy_attack import EnemyAttack
        self.player = make_player()
        self.attack = lambda dmg=20, **kw: EnemyAttack(frozenset({(5, 5)}), dmg, **kw)

    def drink_barrier(self):
        self.assertTrue(self.player.start_drink("potion_barrier"))
        run(self.player, config.POTION_DRINK_TIME + 0.05)
        self.assertTrue(self.player.barrier)

    def test_blocks_one_attack_then_breaks(self):
        from game.combat.enemy_attack import BLOCKED, HIT
        self.drink_barrier()
        self.assertEqual(self.player.receive_attack(self.attack(30)), BLOCKED)
        self.assertEqual(self.player.hp, 100)
        self.assertFalse(self.player.barrier)
        self.assertTrue(self.player.barrier_shards)
        run(self.player, config.BARRIER_GRACE + 0.05)
        self.assertEqual(self.player.receive_attack(self.attack(30)), HIT)  # 다음 공격은 맞음
        self.assertEqual(self.player.hp, 70)

    def test_grace_blocks_rest_of_same_attack(self):
        from game.combat.enemy_attack import BLOCKED
        self.drink_barrier()
        self.player.receive_attack(self.attack())
        self.assertEqual(self.player.receive_attack(self.attack()), BLOCKED)  # 같은 순간 다른 칸·프레임

    def test_parry_does_not_use_barrier(self):
        from game.combat.enemy_attack import PARRIED
        self.drink_barrier()
        self.player.fsm.trigger("parry")
        self.assertEqual(self.player.receive_attack(self.attack(parryable=True)), PARRIED)
        self.assertTrue(self.player.barrier)

    def test_does_not_stack(self):
        self.drink_barrier()
        self.drink_barrier()
        self.player.receive_attack(self.attack())
        self.assertFalse(self.player.barrier)


if __name__ == "__main__":
    unittest.main()
