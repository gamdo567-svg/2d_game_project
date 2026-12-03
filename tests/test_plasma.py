"""플라즈마 테스트 (2026-12-04 사용자 결정: 불 + 전기. 때리면 찌릿찌릿 도트, 게이지는 도트가 채움, 납도하면 큰 번개 한 방)."""
import unittest

from game import config
from game.combat.charge import Charge
from game.input.input_state import Action, InputState
from tests.test_player import equip_magic, make_player
from tests.test_sounds import scene_of

DT = 1 / 60


def run(charge, seconds):
    total = 0
    for _ in range(round(seconds / DT)):
        total += charge.update(DT)
    return total


class PlasmaChargeTest(unittest.TestCase):
    def test_dot_damages_and_fills_gauge(self):
        charge = Charge()
        charge.ignite_plasma()
        self.assertEqual(charge.value, 0.0)  # 때릴 때는 게이지가 차지 않음
        self.assertTrue(charge.plasma_look)
        damage = run(charge, 1.05)
        self.assertEqual(damage, config.PLASMA_DPS)
        self.assertAlmostEqual(charge.value, config.PLASMA_CHARGE_PER_TICK)
        self.assertEqual(charge.text_color, config.COLOR_PLASMA_TEXT)

    def test_hits_extend_up_to_max(self):
        charge = Charge()
        for _ in range(20):
            charge.ignite_plasma()
        self.assertEqual(charge.plasma_time, config.PLASMA_MAX_SECONDS)

    def test_strike_clears_dot_and_hits_once(self):
        charge = Charge()
        for _ in range(5):
            charge.ignite_plasma()
        run(charge, 5.05)  # 5 틱: 게이지 0.5
        self.assertAlmostEqual(charge.value, 0.5)
        charge.ignite_plasma()
        self.assertTrue(charge.plasma_strike())
        self.assertEqual(charge.plasma_time, 0.0)  # 찌릿찌릿이 바로 사라짐
        self.assertEqual(charge.value, 0.0)
        damage = charge.update(DT)
        self.assertTrue(charge.just_struck)
        self.assertEqual(damage, round(config.PLASMA_STRIKE_FULL * 0.5))
        self.assertTrue(charge.shocked and charge.plasma_shock)  # 잠깐 굳음
        self.assertEqual(run(charge, 1.0), 0)  # 그 뒤로 더 깎이지 않음

    def test_no_plasma_no_strike(self):
        charge = Charge()
        for _ in range(10):
            charge.add()  # 전기 게이지만
        self.assertFalse(charge.plasma_strike())


class PlasmaZapSoundTest(unittest.TestCase):
    def test_each_dot_tick_zaps(self):
        scene = scene_of(["#####", "#PD.#", "#####"])
        scene.dummies[0].charge.ignite_plasma()
        names = []
        inp = InputState()
        for _ in range(round(2.05 / DT)):
            scene.update(DT, inp)
            inp.begin_frame()
            names += [e.name for e in scene.sounds.take()]
        self.assertEqual(names.count("plasma_zap"), 2)  # 1초마다 한 번


class PlasmaPlayerTest(unittest.TestCase):
    def test_fire_and_lightning_make_plasma_and_sheathing_requests_strike(self):
        player = equip_magic(make_player(), "fire", "lightning")
        self.assertEqual(player.enchant.selected, "plasma")
        player.enchant.active = "plasma"
        inp = InputState()
        inp.press(Action.ENCHANT)
        player.update(DT, inp)
        self.assertTrue(player.plasma_strike_requested)
        self.assertFalse(player.discharge_requested)


class PlasmaSceneTest(unittest.TestCase):
    def test_bolt_strikes_crackling_dummy(self):
        scene = scene_of(["#####", "#PD.#", "#####"])
        dummy = scene.dummies[0]
        for _ in range(5):
            dummy.charge.ignite_plasma()
        inp = InputState()
        for _ in range(round(3.05 / DT)):
            scene.update(DT, inp)
            inp.begin_frame()
        before = dummy.hp
        gauge = dummy.charge.value
        scene.player.enchant.active = "plasma"
        equip_magic(scene.player, "fire", "lightning")
        inp.press(Action.ENCHANT)
        scene.update(DT, inp)
        inp.begin_frame()
        inp.release(Action.ENCHANT)
        scene.update(DT, inp)
        self.assertEqual(len(scene.plasma_bolts), 1)
        self.assertTrue(scene.plasma_sparks and scene.plasma_scorches)  # 불티·그을린 바닥 (같은 날: 더 임팩트 있게)
        self.assertEqual(before - dummy.hp, round(config.PLASMA_STRIKE_FULL * gauge))
        self.assertEqual(dummy.charge.plasma_time, 0.0)


if __name__ == "__main__":
    unittest.main()
