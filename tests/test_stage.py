"""스테이지 테스트 (pico2d 없이, 2026-11-30): 방마다 다른 크기, 문으로 다음·이전 방, 방 상태 기억, 몬스터가 다시 나타나지 않음,
방마다 몬스터를 다 잡아야 출구가 열리고 마지막 방 출구로 들어가면 클리어, 1스테이지 맵 5개가 읽히고 입구에서 출구까지 이어지며
함정을 피해 갈 수 없음 (assets/maps/build_stage1.py 의 검사)."""
import tempfile
import unittest
from collections import deque
from pathlib import Path

from game import config
from game.input.input_state import Action, InputState
from game.player.facing import Facing
from game.scenes.field_scene import FieldScene
from game.scenes.stage import Stage
from game.world.tile_map import TileMap

DT = 1 / 60

ROOM_A = ["#####>####",
          "#........#",
          "#........#",
          "#...P....#",
          "##########"]
ROOM_B = ["######>#####",
          "#..........#",
          "#..........#",
          "#....M.....#",
          "#..........#",
          "######<#####"]


def write_maps(*rooms) -> list[Path]:
    folder = Path(tempfile.mkdtemp())
    paths = []
    for i, lines in enumerate(rooms):
        path = folder / f"room{i}.txt"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        paths.append(path)
    return paths


def walk(stage, action, seconds):
    inp = InputState()
    for _ in range(int(seconds / DT)):
        inp.begin_frame()
        inp.press(action)
        stage.update(DT, inp)
    inp.release(action)


def idle(stage, seconds):
    inp = InputState()
    for _ in range(int(seconds / DT)):
        inp.begin_frame()
        stage.update(DT, inp)


class StageTest(unittest.TestCase):
    def setUp(self):
        self.paths = write_maps(ROOM_A, ROOM_B)
        self.stage = Stage(self.paths)

    def test_rooms_have_own_size(self):
        room = self.stage.room
        self.assertEqual((room.grid.cols, room.grid.rows), (10, 5))

    def test_next_door_moves_to_next_room_back_door(self):
        stage = self.stage
        player = stage.player
        player.enter_room(stage.room.grid, 5, 2, Facing.UP, stage.room.can_enter)  # 위 문 (5, 4) 아래 두 칸
        walk(stage, Action.MOVE_UP, 0.8)  # (5, 4) = 문
        idle(stage, config.STAGE_FADE_TIME + 0.1)
        self.assertEqual(stage.index, 1)
        self.assertIs(stage.room.player, player)  # 같은 주인공
        self.assertEqual((player.col, player.row), (6, 1))  # 아래 문(6, 0) 앞 칸
        self.assertEqual(player.facing, Facing.UP)
        self.assertEqual((stage.room.grid.cols, stage.room.grid.rows), (12, 6))

    def test_back_and_room_memory(self):
        stage = self.stage
        stage._arrive(1, "back")
        miner = stage.room.miners[0]
        miner.hp = 0
        miner.state = "dead"
        walk(stage, Action.MOVE_DOWN, 0.4)  # 아래 문으로
        idle(stage, config.STAGE_FADE_TIME + 0.1)
        self.assertEqual(stage.index, 0)
        self.assertEqual((stage.player.col, stage.player.row), (5, 3))  # 위 문(5, 4) 앞 칸
        stage._arrive(1, "back")
        self.assertIs(stage.room.miners[0], miner)  # 같은 방 (상태 기억)

    def test_last_room_locked_until_clear(self):
        stage = self.stage
        stage._arrive(1, "back")
        room = stage.room
        self.assertTrue(room.exit_locked)
        self.assertFalse(room.can_enter(6, 5))
        for m in room.monsters:
            m.hp = 0
            m.state = "dead"
        self.assertFalse(room.exit_locked)
        self.assertTrue(room.can_enter(6, 5))
        stage.player.enter_room(room.grid, 6, 4, Facing.UP, room.can_enter)
        walk(stage, Action.MOVE_UP, 0.4)
        self.assertTrue(stage.cleared)


class EveryRoomLockedTest(unittest.TestCase):
    def test_first_room_with_monsters_is_locked(self):
        """마지막 방이 아니어도 그 방 몬스터를 다 잡아야 다음 문이 열림 (2026-11-30 사용자 요청)."""
        stage = Stage(write_maps(ROOM_B, ROOM_A))
        room = stage.room
        self.assertTrue(room.exit_locked)
        for m in room.monsters:
            m.hp = 0
            m.state = "dead"
        self.assertFalse(room.exit_locked)

    def test_room_without_monsters_is_open(self):
        stage = Stage(write_maps(ROOM_A, ROOM_B))
        self.assertFalse(stage.room.exit_locked)


class NoRespawnTest(unittest.TestCase):
    def test_stage_monsters_stay_dead(self):
        path, = write_maps(ROOM_B)
        room = FieldScene(map_path=path, respawn=False)
        miner = room.miners[0]
        self.assertFalse(miner.respawns)
        miner.take_hit(10_000, (0, 1))
        idle_room = InputState()
        for _ in range(int((config.MINER_RESPAWN_TIME + 2) / DT)):
            idle_room.begin_frame()
            room.update(DT, idle_room)
        self.assertFalse(miner.alive)


class Stage1MapsTest(unittest.TestCase):
    def test_six_rooms_load_and_connect(self):
        self.assertEqual(len(config.STAGE1_MAPS), 6)  # 1-0 시험장 + 1-1 ~ 1-5
        for i, path in enumerate(config.STAGE1_MAPS):
            tm = TileMap.load(path)
            self.assertGreaterEqual(tm.cols, 16)
            self.assertGreaterEqual(tm.rows, 9)
            start = tm.player_start if i == 0 else tm.back_doors[0]
            self.assertTrue(tm.next_doors, path)
            seen, queue = {start}, deque([start])
            while queue:
                c, r = queue.popleft()
                for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    n = (c + dc, r + dr)
                    if n not in seen and tm.in_bounds(*n) and not tm.is_wall(*n):
                        seen.add(n)
                        queue.append(n)
            self.assertIn(tm.next_doors[0], seen, path)
            room = FieldScene(map_path=path, respawn=False)
            self.assertTrue(room.monsters or i in (0, 2), path)  # 1-0 은 시험장, 1-2 는 함정 회랑

    def test_traps_cannot_be_bypassed(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_stage1", config.MAP_DIR / "build_stage1.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        for i in range(len(builder.ROOMS)):
            room = builder.build(i)  # 상자까지 놓은 방 (2026-12-04)
            self.assertEqual(builder.check(i, room), [], f"stage1_{i}")
            self.assertEqual(room.text(), config.STAGE1_MAPS[i].read_text(encoding="utf-8"), "맵 파일이 생성기와 다름")

    def test_test_room_has_one_dummy_only(self):
        """1-0 시험장 (2026-12-01 사용자): 허수아비 하나, 몬스터·함정 없음, 출구는 처음부터 열림."""
        room = FieldScene(map_path=config.STAGE1_MAPS[0], respawn=False, lock_exit=True)
        self.assertEqual(len(room.dummies), 1)
        self.assertEqual(room.monsters, [])
        self.assertFalse(room.spikes or room.axes or room.arrow_traps or room.flame_vents)
        self.assertFalse(room.exit_locked)

    def test_no_bgm_in_test_room(self):
        """1-0 시험장은 배경음 없음, 1-1 부터 지하 미궁 배경음 (2026-12-01 사용자)."""
        from game.scenes.stage import Stage
        stage = Stage(config.STAGE1_MAPS, config.STAGE1_NAMES)
        self.assertIsNone(stage.bgm_path)
        stage.index = 1
        self.assertEqual(stage.bgm_path, config.BGM_PATH)


if __name__ == "__main__":
    unittest.main()
