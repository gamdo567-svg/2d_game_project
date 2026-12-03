"""다크플레임 테스트 (2026-12-04 사용자 결정: 불 + 어둠 = 꺼지지 않는 검은 불, 약하게 시작해 때릴수록 세지고 길어짐, 상한 없음)."""
import unittest

from game import config
from game.combat.burn import Burn
from game.input.input_state import Action, InputState
from tests.test_player import equip_magic, make_player


class DarkFlameBurnTest(unittest.TestCase):
    def burn_for(self, burn, seconds):
        total = 0
        for _ in range(round(seconds * 60)):
            total += burn.update(1 / 60)
        return total

    def test_starts_at_half_fire_damage(self):
        burn = Burn()
        burn.ignite(dark=True)
        self.assertTrue(burn.dark)
        self.assertEqual(burn.dark_dps, config.BURN_DAMAGE_PER_SECOND // 2)
        self.assertEqual(self.burn_for(burn, 2.05), 2 * config.DARK_FLAME_DPS_START)
        self.assertFalse(burn.burning)

    def test_each_hit_stronger_and_longer_without_cap(self):
        burn = Burn()
        for _ in range(20):
            burn.ignite(dark=True)
        self.assertEqual(burn.dark_dps, config.DARK_FLAME_DPS_START + 19 * config.DARK_FLAME_DPS_PER_HIT)
        self.assertAlmostEqual(burn.dark_time, 20 * config.DARK_FLAME_SECONDS_PER_HIT)  # 불의 최대 10초를 넘음
        self.assertGreater(burn.dark_time, config.BURN_MAX_SECONDS)
        self.burn_for(burn, 1.0)
        self.assertTrue(burn.last_dark)
        self.assertEqual(burn.text_color, config.COLOR_DARK_FLAME_TEXT)

    def test_dodge_does_not_put_it_out(self):
        burn = Burn()
        burn.ignite()
        burn.ignite(dark=True)
        burn.extinguish(dodge=True)
        self.assertEqual(burn.time_left, 0.0)  # 보통 불은 꺼짐
        self.assertTrue(burn.dark)  # 다크플레임은 그대로
        burn.extinguish()  # 죽음 등
        self.assertFalse(burn.burning)


class DarkFlameSwordTest(unittest.TestCase):
    def test_fire_and_dark_runes_enchant_dark_flame(self):
        player = equip_magic(make_player(), "fire", "dark")
        inp = InputState()
        inp.press(Action.ENCHANT)
        player.update(1 / 60, inp)
        inp.begin_frame()
        inp.release(Action.ENCHANT)
        for _ in range(round((config.PLAYER_ENCHANT_DURATION + 0.1) * 60)):
            player.update(1 / 60, inp)
            inp.begin_frame()
        self.assertEqual(player.enchant.active, "dark_flame")
        self.assertEqual(player.sword_effect, ("dark_flame", 1.0))
        self.assertEqual(player.clones.clones, [])  # 어둠의 분신 능력은 없음

    def test_fire_sword_upgrades_when_dark_added(self):
        player = equip_magic(make_player(), "fire")
        player.enchant.active = "fire"
        equip_magic(player, "fire", "dark")
        self.assertEqual(player.enchant.active, "fire")  # 재료가 다 있으니 불은 그대로
        self.assertEqual(player.enchant.selected, "dark_flame")  # E 를 누르면 다크플레임으로 섞임


if __name__ == "__main__":
    unittest.main()
