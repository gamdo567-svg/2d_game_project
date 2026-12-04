"""효과음 이벤트 테스트 (pico2d 없이, 2026-12-01): 몬스터 상태 변화·공격이 맞는 소리를 내는지, 장면이 함정·주인공 소리를 모으는지,
쓰는 소리 파일이 모두 있는지."""
import json
import re
import unittest
from pathlib import Path

from game import config
from game.audio.sounds import ENTER_SOUNDS, IMPACT_SOUNDS, SoundQueue, monster_sounds
from game.input.input_state import Action, InputState
from game.scenes.field_scene import FieldScene
from game.world.grid import Grid
from game.world.tile_map import TileMap

DT = 1 / 60
ROOT = Path(__file__).resolve().parents[1]


def scene_of(lines):
    return FieldScene(Grid(len(lines[0]), len(lines), 64), TileMap.from_text("\n".join(lines)))


def run(scene, seconds, actions=()):
    inp = InputState()
    names = []
    for i in range(int(seconds / DT)):
        inp.begin_frame()
        for a in actions:
            if i % 30 == 0:
                inp.press(a)
            elif i % 30 == 5:
                inp.release(a)
        scene.update(DT, inp)
        names += [e.name for e in scene.sounds.take()]
    return names


class MonsterSoundsTest(unittest.TestCase):
    def test_wake_death_and_impacts(self):
        self.assertIn("golem_wake", monster_sounds("golem", ("dormant", None), ("waking", None), False, False, False))
        self.assertIn("spider_death", monster_sounds("spider", ("walk", None), ("dead", None), False, False, False))
        self.assertEqual(monster_sounds("golem", ("windup", "slam"), ("windup", "slam"), True, False, False), ["golem_slam"])
        self.assertIn("golem_laser_charge", monster_sounds("golem", ("rest", None), ("windup", "laser"), False, False, False))
        self.assertIn("sentinel_slam", monster_sounds("sentinel", ("slamming", "slam"), ("slamming", "slam"), False, True, False))
        self.assertIn("miner_slam", monster_sounds("miner", ("strike", "slam"), ("impact", "slam"), True, False, False))
        self.assertNotIn("miner_slam", monster_sounds("miner", ("strike", "sweep"), ("impact", "sweep"), True, False, False))
        self.assertEqual(monster_sounds("golem", ("walk", None), ("walk", None), False, False, False), [])


class SceneSoundsTest(unittest.TestCase):
    def test_queue(self):
        q = SoundQueue()
        q.emit("parry")
        q.emit("arrow_fire", 3, 4)
        events = q.take()
        self.assertEqual([e.name for e in events], ["parry", "arrow_fire"])
        self.assertEqual((events[1].col, events[1].row), (3, 4))
        self.assertEqual(q.take(), [])

    def test_traps_and_swings(self):
        scene = scene_of(["##L#######",
                          "#.....^..#",
                          "#P.......#",
                          "##########"])
        names = run(scene, 4.0, [Action.ATTACK])
        for name in ("arrow_fire", "spike_up", "sword_swing1", "sword_swing2"):
            self.assertIn(name, names)


class EnchantSoundTest(unittest.TestCase):
    def test_rise_then_burst_for_each_element(self):
        """E 를 누르면 차오르는 소리, 다 차오르는 순간 터지는 소리 (2026-12-01 사용자: E 로 입힐 때 소리가 없음 —
        입혀지는 신호를 주인공이 같은 update 안에서 지워 장면이 못 보던 문제)."""
        from tests.test_player import equip_magic
        for element in config.SWORD_ELEMENTS:
            scene = scene_of(["#####", "#P..#", "#####"])
            equip_magic(scene.player, element)
            inp = InputState()
            inp.press(Action.ENCHANT)
            names = []
            for _ in range(int(1.0 / DT)):
                scene.update(DT, inp)
                inp.begin_frame()
                inp.release(Action.ENCHANT)
                names += [e.name for e in scene.sounds.take()]
            self.assertEqual(scene.player.enchant.active, element)
            self.assertEqual(names.count(f"enchant_{element}"), 1, names)
            self.assertEqual(names.count(f"enchant_burst_{element}"), 1, names)
            self.assertLess(names.index(f"enchant_{element}"), names.index(f"enchant_burst_{element}"))


class LoopTest(unittest.TestCase):
    def test_burning_loop_while_something_burns(self):
        scene = scene_of(["######",
                          "#P.D.#",
                          "######"])
        self.assertEqual(scene.loops, {})
        scene.dummies[0].ignite()
        self.assertIn("burning_loop", scene.loops)


class SoundFilesTest(unittest.TestCase):
    def test_every_used_sound_has_a_file(self):
        used = set(IMPACT_SOUNDS.values()) | set(ENTER_SOUNDS.values())
        for kind in ("golem", "spider", "sentinel", "miner"):
            used |= {f"{kind}_wake", f"{kind}_death"}
        sources = (ROOT / "game" / "scenes" / "field_scene.py").read_text(encoding="utf-8")
        sources += (ROOT / "game" / "scenes" / "stage.py").read_text(encoding="utf-8")
        used |= set(re.findall(r'emit\("([a-z_0-9]+)"', sources))
        used |= {f"enchant_burst_{e}" for e in config.SWORD_ELEMENTS}
        used |= {f"enchant_{e}" for e in config.SWORD_ELEMENTS} | {"sword_swing1", "sword_swing2", "sword_thrust",
                                                                     "flame_warn", "flame_burst", "burning_loop",
                                                                     "saw_loop"}
        used |= {f"hit_{t}{h}" for t in ("flesh", "stone", "straw") for h in ("", "_heavy")}
        # 출처: PixelLab 프롬프트, 칼 소리 레시피(build_sword_sfx.py), 사용자가 구해 온 소리(import_user_sfx.py)
        prompts = json.loads((ROOT / "assets" / "sounds" / "sfx_prompts.json").read_text(encoding="utf-8"))
        sources = (ROOT / "assets" / "sounds" / "build_sword_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "import_user_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_miner_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_enchant_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_hurt_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_plasma_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_potion_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_chest_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_death_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_shadow_sfx.py").read_text(encoding="utf-8")
        sources += (ROOT / "assets" / "sounds" / "build_traps3_sfx.py").read_text(encoding="utf-8")
        for name in used:
            self.assertTrue((config.SOUND_DIR / f"{name}.wav").exists(), name)
            self.assertTrue(name in prompts or f'"{name}"' in sources, name)


class BgmTest(unittest.TestCase):
    def test_labyrinth_bgm_file(self):
        """지하 미궁 배경음 (2026-12-01): 반복 구간만 잘라 둔 WAV."""
        import wave
        with wave.open(str(config.BGM_PATH)) as w:
            self.assertGreater(w.getnframes() / w.getframerate(), 60.0)
        self.assertTrue(0.0 < config.BGM_VOLUME <= 1.0)


if __name__ == "__main__":
    unittest.main()
