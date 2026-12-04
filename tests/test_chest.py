"""상자 테스트 (2026-12-04 사용자 결정: 옆에 서서 G 로 엶, 나무·철 2종, 무작위 내용물이 가방에 자동으로)."""
import random
import unittest

from game import config
from game.input.input_state import Action, InputState
from game.player.inventory import Inventory, Potion, Rune, Sword
from game.world.chest import IRON, WOOD, Chest, roll_loot
from tests.test_sounds import scene_of

DT = 1 / 60


class LootTest(unittest.TestCase):
    def test_wood_gives_potions(self):
        for seed in range(30):
            items = roll_loot(WOOD, random.Random(seed))
            self.assertTrue(1 <= len(items) <= 3)
            self.assertTrue(all(isinstance(i, Potion) for i in items))

    def test_iron_always_has_rune_or_sword(self):
        for seed in range(30):
            items = roll_loot(IRON, random.Random(seed))
            self.assertTrue(isinstance(items[0], (Rune, Sword)))
            if isinstance(items[0], Sword):
                self.assertIn(items[0].weapon, config.CHEST_SWORDS)

    def test_open_puts_loot_in_bag_and_keeps_leftovers(self):
        inv = Inventory(cols=1, rows=2)  # 포션 하나 칸만
        chest = Chest(0, 0, IRON)
        taken = chest.open(inv, random.Random(1))
        self.assertTrue(chest.opened)
        self.assertTrue(chest.contents)  # 룬·검은 자리가 없어 남음
        self.assertTrue(chest.has_loot)
        inv2 = Inventory()
        chest.open(inv2, random.Random(1))  # 다시 열면 남은 것을 꺼냄
        self.assertFalse(chest.contents)
        self.assertFalse(chest.has_loot)
        self.assertIsInstance(taken, list)


class ChestSceneTest(unittest.TestCase):
    def press(self, scene, action):
        inp = InputState()
        inp.press(action)
        scene.update(DT, inp)
        names = [e.name for e in scene.sounds.take()]
        inp.begin_frame()
        inp.release(action)
        for _ in range(round(1.5 / DT)):
            scene.update(DT, inp)
            inp.begin_frame()
            names += [e.name for e in scene.sounds.take()]
        return names

    def test_g_opens_adjacent_chest(self):
        scene = scene_of(["#####", "#Pw.#", "#####"])
        bag_before = len(scene.player.inventory.bag)
        chest = scene.chests[0]
        names = self.press(scene, Action.INTERACT)
        self.assertTrue(chest.opened)
        self.assertIn("chest_open", names)
        self.assertIn("loot_pickup", names)
        total = sum(getattr(i, "count", 1) for i in scene.player.inventory.bag.values())
        self.assertGreater(total, 0)
        self.assertGreaterEqual(len(scene.player.inventory.bag), min(bag_before, 1))

    def test_chest_blocks_and_far_chest_does_not_open(self):
        scene = scene_of(["######", "#P..x#", "######"])
        self.assertTrue(scene.tile_map.is_wall(4, 1))
        self.press(scene, Action.INTERACT)
        self.assertFalse(scene.chests[0].opened)


if __name__ == "__main__":
    unittest.main()
