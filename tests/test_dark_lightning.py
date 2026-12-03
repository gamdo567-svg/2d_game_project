"""검은 번개 테스트 (2026-12-04 사용자 결정: 전기 + 어둠, 방전 피해는 전기의 절반, 그 피해의 절반만큼 주인공 체력 회복)."""
import unittest

from game import config
from game.combat.charge import Charge
from game.input.input_state import Action, InputState
from tests.test_player import equip_magic, make_player
from tests.test_sounds import scene_of

DT = 1 / 60


def run_out(charge, seconds=3.0):
    total = 0
    for _ in range(round(seconds / DT)):
        total += charge.update(DT)
    return total


class DrainChargeTest(unittest.TestCase):
    def full(self, dark):
        charge = Charge()
        for _ in range(10):
            charge.add(dark)
        self.assertTrue(charge.discharge())
        return charge

    def test_half_damage_and_half_of_that_healed(self):
        charge = self.full(dark=True)
        self.assertTrue(charge.dark_look)
        damage = run_out(charge)
        self.assertEqual(damage, round(config.SHOCK_DAMAGE_FULL * config.DRAIN_SHOCK_SCALE))
        self.assertEqual(charge.take_drain(), int(damage * config.DRAIN_HEAL_RATIO))
        self.assertEqual(charge.text_color, config.COLOR_DRAIN_SHOCK_TEXT)

    def test_plain_lightning_does_not_drain(self):
        charge = self.full(dark=False)
        self.assertEqual(run_out(charge), config.SHOCK_DAMAGE_FULL)
        self.assertEqual(charge.take_drain(), 0)
        self.assertFalse(charge.dark_look)


class DrainSceneTest(unittest.TestCase):
    def test_discharge_heals_player(self):
        scene = scene_of(["#####", "#PD.#", "#####"])
        scene.player.hp = 40
        dummy = scene.dummies[0]
        for _ in range(10):
            dummy.add_charge(dark=True)
        dummy.discharge()
        inp = InputState()
        for _ in range(round(2.5 / DT)):
            scene.update(DT, inp)
            inp.begin_frame()
        healed = int(round(config.SHOCK_DAMAGE_FULL * config.DRAIN_SHOCK_SCALE) * config.DRAIN_HEAL_RATIO)
        self.assertEqual(scene.player.hp, 40 + healed)
        self.assertEqual(dummy.max_hp - dummy.hp, round(config.SHOCK_DAMAGE_FULL * config.DRAIN_SHOCK_SCALE))


class DrainSwordTest(unittest.TestCase):
    def test_lightning_and_dark_make_dark_lightning(self):
        player = equip_magic(make_player(), "lightning", "dark")
        self.assertEqual(player.enchant.selected, "dark_lightning")
        base = player._strike_damage(0)
        player.enchant.active = "dark_lightning"
        self.assertEqual(player._strike_damage(0), max(1, round(base * config.CHARGE_STRIKE_DAMAGE_SCALE)))

    def test_turning_off_requests_discharge(self):
        player = equip_magic(make_player(), "lightning", "dark")
        player.enchant.active = "dark_lightning"
        inp = InputState()
        inp.press(Action.ENCHANT)
        player.update(DT, inp)
        self.assertTrue(player.discharge_requested)
        self.assertIsNone(player.enchant.active)


if __name__ == "__main__":
    unittest.main()
