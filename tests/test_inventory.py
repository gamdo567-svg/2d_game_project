"""인벤토리 테스트 (pico2d 없이): 룬 옮기기·바꾸기, 룬 칸 고르기와 E 입히기, 룬을 빼면 검 속성도 풀림,
Tab 으로 열고 닫기, 열린 동안 클릭은 공격이 아님, 마우스로 끌어 옮기기 (2026-12-03 사용자 요청)."""
import unittest

from game import config
from game.input.input_state import Action, InputState
from game.player.inventory import BAG, RUNE, Inventory, Rune
from game.player.player import Player
from game.player.state_machine import ATTACK, ENCHANT
from game.ui.inventory_panel import InventoryPanel
from game.world.grid import Grid

DT = 1 / 60


def center(panel, loc):
    left, bottom, right, top = panel.slot_rect(loc)
    return (left + right) / 2, (bottom + top) / 2


class InventoryTest(unittest.TestCase):
    def test_starts_with_three_runes_equipped(self):
        inv = Inventory.starting()
        self.assertEqual(inv.equipped_elements(), list(config.INVENTORY_START_RUNES))
        self.assertEqual(len(inv.bag), config.INVENTORY_BAG_COLS * config.INVENTORY_BAG_ROWS)
        self.assertTrue(all(s is None for s in inv.bag))

    def test_move_and_swap(self):
        inv = Inventory.starting()
        self.assertTrue(inv.move((RUNE, 0), (BAG, 3)))  # 빈칸으로 옮김
        self.assertIsNone(inv.get((RUNE, 0)))
        self.assertEqual(inv.get((BAG, 3)), Rune("fire"))
        self.assertTrue(inv.move((BAG, 3), (RUNE, 1)))  # 룬끼리 바꿈
        self.assertEqual(inv.get((RUNE, 1)), Rune("fire"))
        self.assertEqual(inv.get((BAG, 3)), Rune("lightning"))
        self.assertFalse(inv.move((BAG, 0), (RUNE, 0)))  # 빈칸에서는 못 옮김
        self.assertFalse(inv.move((RUNE, 0), (BAG, 999)))

    def test_add_goes_to_first_empty_bag_slot(self):
        inv = Inventory()
        self.assertEqual(inv.add(Rune("dark")), (BAG, 0))
        self.assertEqual(inv.add(Rune("fire")), (BAG, 1))


class RuneSlotTest(unittest.TestCase):
    def setUp(self):
        self.player = Player(Grid(10, 10, 64), 5, 5)
        self.inp = InputState()

    def tap(self, action):
        self.inp.press(action)
        self.player.update(DT, self.inp)
        self.inp.begin_frame()
        self.inp.release(action)
        self.player.update(DT, self.inp)
        self.inp.begin_frame()

    def test_keys_pick_rune_slots(self):
        self.tap(Action.ELEMENT_2)
        self.assertEqual(self.player.rune_slot, 1)
        self.assertEqual(self.player.enchant.selected, "lightning")

    def test_empty_slot_cannot_enchant(self):
        self.player.inventory.move((RUNE, 2), (BAG, 0))
        self.player.sync_runes()
        self.tap(Action.ELEMENT_3)
        self.assertIsNone(self.player.enchant.selected)
        self.tap(Action.ENCHANT)
        self.assertNotEqual(self.player.state, ENCHANT)

    def test_unequip_active_rune_clears_sword(self):
        self.player.enchant.active = "fire"
        self.player.inventory.move((RUNE, 0), (BAG, 0))
        self.player.sync_runes()
        self.assertIsNone(self.player.enchant.active)
        self.assertIsNone(self.player.enchant.selected)  # 고른 칸(1)이 비었음


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.player = Player(Grid(10, 10, 64), 5, 5)
        self.panel = InventoryPanel()
        self.inp = InputState()

    def step(self):
        self.panel.update(self.inp, self.player)
        self.player.update(DT, self.inp)
        self.inp.begin_frame()

    def test_tab_toggles_and_blocks_attack(self):
        self.inp.press(Action.INVENTORY)
        self.step()
        self.assertTrue(self.panel.open)
        self.inp.release(Action.INVENTORY)
        self.inp.press(Action.ATTACK)  # 열린 동안 왼쪽 클릭은 공격이 아님
        self.step()
        self.assertNotEqual(self.player.state, ATTACK)
        self.inp.release(Action.ATTACK)
        self.inp.press(Action.INVENTORY)
        self.step()
        self.assertFalse(self.panel.open)
        self.inp.release(Action.INVENTORY)
        self.inp.press(Action.ATTACK)  # 닫으면 다시 공격
        self.step()
        self.assertEqual(self.player.state, ATTACK)

    def test_drag_rune_to_bag_and_click_slot(self):
        self.panel.open = True
        self.inp.move_mouse(*center(self.panel, (RUNE, 1)))
        self.inp.press_mouse()
        self.step()
        self.assertEqual(self.panel.drag, (RUNE, 1))
        self.inp.move_mouse(*center(self.panel, (BAG, 5)))
        self.inp.release_mouse()
        self.step()
        self.assertEqual(self.player.inventory.get((BAG, 5)), Rune("lightning"))
        self.assertIsNone(self.player.inventory.get((RUNE, 1)))
        # 룬 칸 클릭: 그 칸 고르기
        self.inp.move_mouse(*center(self.panel, (RUNE, 2)))
        self.inp.press_mouse()
        self.step()
        self.inp.release_mouse()
        self.step()
        self.assertEqual(self.player.rune_slot, 2)
        self.assertEqual(self.player.enchant.selected, "dark")

    def test_slots_inside_window(self):
        wl, wb, wr, wt = self.panel.window_rect()
        for loc in self.panel.locations(self.player.inventory):
            left, bottom, right, top = self.panel.slot_rect(loc)
            self.assertTrue(wl < left and right < wr and wb < bottom and top < wt, loc)


if __name__ == "__main__":
    unittest.main()
