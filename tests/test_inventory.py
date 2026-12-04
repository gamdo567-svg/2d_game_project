"""인벤토리 테스트 (pico2d 없이): 칸 차지(룬 2×2, 검 1×4), 겹치지 않게 놓기, 장비 칸과 바꾸기, 검 바꿔 끼우기와 피해 배율,
룬 칸 고르기와 E 입히기, 룬을 빼면 검 속성도 풀림, Tab 으로 열고 닫기, 마우스로 끌어 옮기기 (2026-12-03 사용자 요청)."""
import unittest

from game import config
from game.input.input_state import Action, InputState
from game.player.inventory import BAG, RUNE, WEAPON, Inventory, Rune, Sword
from game.player.player import Player
from game.player.state_machine import ATTACK, ENCHANT
from game.ui.inventory_panel import InventoryPanel
from game.world.grid import Grid

DT = 1 / 60


class InventoryTest(unittest.TestCase):
    def test_starting_items(self):
        inv = Inventory.starting()
        self.assertEqual(inv.equipped_elements(), list(config.INVENTORY_START_RUNES))
        self.assertEqual(inv.weapon, Sword(config.PLAYER_WEAPON))
        self.assertEqual((inv.cols, inv.rows), (10, 6))
        bag = list(inv.bag.values())
        self.assertEqual(sorted(i.weapon for i in bag if isinstance(i, Sword)), sorted(config.INVENTORY_START_SWORDS))
        self.assertEqual(sorted(i.kind for i in bag if isinstance(i, Rune)), sorted(config.INVENTORY_START_BAG_RUNES))

    def test_item_sizes(self):
        self.assertEqual(Rune("fire").size, (2, 2))
        self.assertEqual(Sword("old_sword").size, (1, 4))
        self.assertEqual(len(Inventory.cells((3, 1), Sword("old_sword"))), 4)

    def test_items_cannot_overlap_or_leave_bag(self):
        inv = Inventory()
        self.assertEqual(inv.add(Rune("fire")), (BAG, (0, 0)))  # (0,0)~(1,1)
        self.assertEqual(inv.add(Rune("dark")), (BAG, (2, 0)))
        self.assertEqual(inv.add(Sword("steel_sword")), (BAG, (4, 0)))
        self.assertFalse(inv.fits(Rune("fire"), (1, 1)))  # 겹침
        self.assertFalse(inv.fits(Sword("rift_sword"), (9, 3)))  # 아래로 삐져나감 (3+4 > 6)
        self.assertTrue(inv.fits(Sword("rift_sword"), (9, 2)))
        self.assertFalse(inv.move((BAG, (0, 0)), (BAG, (1, 0))))  # 다른 룬과 겹침
        self.assertTrue(inv.move((BAG, (0, 0)), (BAG, (0, 1))))  # 자기 자리와 겹치는 것은 됨
        self.assertEqual(inv.item_at((1, 2)), ((0, 1), Rune("fire")))

    def test_bag_fills_up(self):
        inv = Inventory()
        for _ in range(15):  # 10×6 칸에 2×2 룬은 15개
            self.assertIsNotNone(inv.add(Rune("fire")))
        self.assertIsNone(inv.add(Rune("fire")))
        self.assertIsNone(inv.add(Sword("old_sword")))

    def test_rune_slot_swaps_with_bag_rune(self):
        inv = Inventory.starting()
        anchor = next(a for a, i in inv.bag.items() if i == Rune("vitality"))
        self.assertTrue(inv.move((RUNE, 0), (BAG, anchor)))  # 장비 칸 → 가방 룬 위: 서로 바뀜
        self.assertEqual(inv.runes[0], Rune("vitality"))
        self.assertEqual(inv.bag[anchor], Rune("fire"))
        self.assertFalse(inv.move((BAG, anchor), (WEAPON, 0)))  # 룬은 검 칸에 못 들어감
        self.assertTrue(inv.move((RUNE, 1), (BAG, (5, 4))))  # 빈자리로 빼기
        self.assertIsNone(inv.runes[1])

    def test_weapon_slot_swaps_but_never_empties(self):
        inv = Inventory.starting()
        steel = next(a for a, i in inv.bag.items() if i == Sword("steel_sword"))
        self.assertFalse(inv.move((WEAPON, 0), (BAG, (9, 0))))  # 검 칸은 비울 수 없음
        self.assertTrue(inv.move((BAG, steel), (WEAPON, 0)))
        self.assertEqual(inv.weapon, Sword("steel_sword"))
        self.assertEqual(inv.bag[steel], Sword("old_sword"))  # 빼낸 자리로
        self.assertFalse(inv.move((BAG, steel), (RUNE, 0)))  # 검은 룬 칸에 못 들어감


class PlayerInventoryTest(unittest.TestCase):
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

    def test_e_uses_equipped_magic(self):
        # 처음: 불 + 어둠 = 다크플레임 (2026-12-04 마법 섞기)
        self.assertEqual(self.player.enchant.selected, "dark_flame")
        self.player.inventory.move((RUNE, 1), (BAG, (8, 4)))  # 어둠을 뺌 → 불
        self.player.sync_runes()
        self.assertEqual(self.player.enchant.selected, "fire")

    def test_uncombinable_magic_runes_blocked(self):
        inv = self.player.inventory
        lightning = next(a for a, i in inv.bag.items() if i == Rune("lightning"))
        self.assertFalse(inv.move((BAG, lightning), (RUNE, 2)))  # 불·어둠·전기 셋은 짝이 없음
        inv.runes = [Rune("fire"), Rune("fire"), None]
        self.assertFalse(inv.magic_allowed())  # 같은 마법 룬 두 개도 안 됨
        inv.runes = [Rune("fire"), Rune("dark"), None]
        self.assertTrue(inv.move((BAG, lightning), (RUNE, 1)))  # 어둠과 바꾸면 불 + 전기 = 플라즈마
        self.player.sync_runes()
        self.assertEqual(self.player.enchant.selected, "plasma")
        self.assertTrue(inv.move((RUNE, 0), (BAG, (8, 4))))
        inv.runes[0] = Rune("dark")
        self.player.sync_runes()
        self.assertEqual(self.player.enchant.selected, "dark_lightning")

    def test_no_magic_rune_cannot_enchant(self):
        inv = self.player.inventory
        inv.move((RUNE, 0), (BAG, (8, 4)))
        inv.move((RUNE, 1), (BAG, (6, 4)))
        self.player.sync_runes()
        self.assertIsNone(self.player.enchant.selected)
        self.tap(Action.ENCHANT)
        self.assertNotEqual(self.player.state, ENCHANT)

    def test_unequip_active_rune_clears_sword(self):
        self.player.enchant.active = "fire"
        self.player.inventory.move((RUNE, 0), (BAG, (8, 4)))
        self.player.sync_runes()
        self.assertIsNone(self.player.enchant.active)
        self.assertEqual(self.player.enchant.selected, "dark")

    def test_unequip_part_clears_mixed_magic(self):
        self.player.enchant.active = "dark_flame"
        self.player.inventory.move((RUNE, 1), (BAG, (8, 4)))
        self.player.sync_runes()
        self.assertIsNone(self.player.enchant.active)

    def test_sword_changes_image_and_damage(self):
        self.assertEqual(self.player.weapon, "old_sword")
        base = self.player._strike_damage(2)
        rift = next(a for a, i in self.player.inventory.bag.items() if i == Sword("rift_sword"))
        self.player.inventory.move((BAG, rift), (WEAPON, 0))
        self.assertEqual(self.player.weapon, "rift_sword")
        self.assertEqual(self.player._strike_damage(2), round(base * config.SWORD_TYPES["rift_sword"]["damage"]))


class StatRuneTest(unittest.TestCase):
    """능력 룬 (2026-12-04 사용자 결정): 룬 칸에 끼운 동안 늘 효과, 겹치지 않음, E 로 입히지 않음."""

    def setUp(self):
        self.player = Player(Grid(10, 10, 64), 5, 5)
        self.inv = self.player.inventory

    def equip(self, kind, slot):
        anchor = next(a for a, i in self.inv.bag.items() if i == Rune(kind))
        self.assertTrue(self.inv.move((BAG, anchor), (RUNE, slot)))
        self.player.sync_runes()

    def test_vitality_raises_max_hp_keeping_ratio(self):
        self.player.hp = 50
        self.equip("vitality", 0)
        self.assertEqual(self.player.max_hp, 150)
        self.assertEqual(self.player.hp, 75)
        self.assertTrue(self.inv.move((RUNE, 0), (BAG, (8, 4))))
        self.player.sync_runes()
        self.assertEqual((self.player.hp, self.player.max_hp), (50, 100))

    def test_might_scales_strike_damage(self):
        base = self.player._strike_damage(0)
        self.equip("might", 1)
        self.assertEqual(self.player._strike_damage(0), round(base * 1.5))

    def test_guard_scales_posture_given(self):
        self.assertEqual(self.player.posture_damage_scale, 1.0)
        self.equip("guard", 2)
        self.assertEqual(self.player.posture_damage_scale, 1.5)
        from game.enemies.golem import Golem
        golem = Golem(0, 0, lambda c, r: False)
        golem.on_parried(self.player.posture_damage_scale)
        self.assertAlmostEqual(golem.posture.value, config.POSTURE_PARRIED_GAIN * 1.5)

    def test_stat_rune_does_not_change_magic(self):
        self.equip("might", 2)
        self.assertEqual(self.player.enchant.selected, "dark_flame")
        self.assertEqual(self.inv.equipped_elements(), ["fire", "dark"])

    def test_same_rune_does_not_stack(self):
        self.inv.runes = [Rune("might"), Rune("might"), None]
        self.assertEqual(self.inv.stat_scale("might"), 1.5)


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.player = Player(Grid(10, 10, 64), 5, 5)
        self.panel = InventoryPanel()
        self.inp = InputState()

    def step(self):
        self.panel.update(self.inp, self.player)
        self.player.update(DT, self.inp)
        self.inp.begin_frame()

    def drag(self, start, end):
        self.inp.move_mouse(*start)
        self.inp.press_mouse()
        self.step()
        self.inp.move_mouse(*end)
        self.step()
        self.inp.release_mouse()
        self.step()

    def cell_center(self, cell, size=(1, 1)):
        left, bottom, right, top = self.panel.item_rect(cell, size)
        return (left + right) / 2, (bottom + top) / 2

    def slot_center(self, loc):
        left, bottom, right, top = self.panel.slot_rect(loc)
        return (left + right) / 2, (bottom + top) / 2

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

    def test_drag_rune_to_bag_centers_on_mouse(self):
        self.panel.open = True
        # 룬 칸에서 꺼내면 룬 가운데를 잡음 → 2×2 룬의 가운데를 (6,3)~(7,4) 가운데에 놓으면 기준 칸 (6,3)
        left, bottom, right, top = self.panel.item_rect((6, 3), (2, 2))
        self.drag(self.slot_center((RUNE, 1)), ((left + right) / 2, (bottom + top) / 2))
        self.assertEqual(self.player.inventory.get((BAG, (6, 3))), Rune("dark"))
        self.assertIsNone(self.player.inventory.get((RUNE, 1)))

    def test_drag_bag_item_keeps_grab_point(self):
        self.panel.open = True
        inv = self.player.inventory
        anchor = next(a for a, i in inv.bag.items() if i == Sword("steel_sword"))
        # 검의 세 번째 칸을 잡고 아래 빈 줄로 (가방 위쪽은 처음 아이템들이 차지)
        grab = (anchor[0], anchor[1] + 2)
        self.drag(self.cell_center(grab), self.cell_center((grab[0] + 8, grab[1] + 2)))
        self.assertEqual(inv.get((BAG, (anchor[0] + 8, anchor[1] + 2))), Sword("steel_sword"))

    def test_drag_sword_onto_weapon_slot_swaps(self):
        self.panel.open = True
        inv = self.player.inventory
        anchor = next(a for a, i in inv.bag.items() if i == Sword("rift_sword"))
        self.drag(self.cell_center(anchor), self.slot_center((WEAPON, 0)))
        self.assertEqual(self.player.weapon, "rift_sword")
        self.assertEqual(inv.get((BAG, anchor)), Sword("old_sword"))

    def test_grid_line_counts_as_cell(self):
        # 2×2 룬의 가운데는 칸 줄 위: 그래도 그 룬을 가리켜야 함
        inv = self.player.inventory
        anchor = next(a for a, i in inv.bag.items() if i == Rune("vitality"))
        left, bottom, right, top = self.panel.item_rect(anchor, (2, 2))
        loc = self.panel.location_at(inv, (left + right) / 2, (bottom + top) / 2)
        self.assertEqual(inv.item_at(loc[1]), (anchor, Rune("vitality")))

    def test_text_images_exist_for_every_item(self):
        # 글자는 미리 찍은 그림 (build_inventory_text.py). 설명을 바꾸면 그 스크립트를 다시 돌려야 함
        from game.ui.inventory_panel import item_lines, text_key
        d = config.INVENTORY_IMAGE_DIR / "text"
        items = [Rune(k) for k in config.RUNE_KINDS] + [Sword(w) for w in config.SWORD_TYPES]
        for k in config.RUNE_KINDS:
            self.assertTrue((config.INVENTORY_IMAGE_DIR / f"rune_{k}.png").exists(), k)
            self.assertTrue((config.INVENTORY_IMAGE_DIR / f"rune_{k}_small.png").exists(), k)
        for item in items:
            key = text_key(item)
            self.assertTrue((d / f"name_{key}.png").exists(), key)
            for k in range(len(item_lines(item))):
                self.assertTrue((d / f"desc_{key}_{k}.png").exists(), (key, k))
        self.assertTrue((d / "title.png").exists())
        for magic in config.SWORD_ELEMENT_NAMES:
            self.assertTrue((d / f"magic_{magic}.png").exists(), magic)

    def test_slots_inside_window(self):
        wl, wb, wr, wt = self.panel.window_rect()
        self.assertTrue(0 <= wb and wt <= config.SCREEN_HEIGHT and 0 <= wl and wr <= config.SCREEN_WIDTH)
        for loc in self.panel.locations(self.player.inventory):
            left, bottom, right, top = self.panel.slot_rect(loc)
            self.assertTrue(wl < left and right < wr and wb < bottom and top < wt, loc)


if __name__ == "__main__":
    unittest.main()
