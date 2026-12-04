"""pico2d 캔버스 수명 주기와 메인 루프.

프레임 순서: 시간(dt) 계산 -> 입력 -> 로직 갱신 -> 그리기
"""
from __future__ import annotations

import time

import pico2d

from game import config
from game.core.clock import FrameClock
from game.input.input_state import Action, InputState
from game.input.pico2d_input import poll_input
from game.render.renderer import Renderer
from game.render.sound_player import BgmPlayer, SoundPlayer
from game.scenes.field_scene import FieldScene
from game.scenes.stage import Stage
from game.world.grid import Grid


def run(max_frames: int | None = None, test_room: bool = False) -> int:
    """게임을 실행하고, 실행된 프레임 수를 반환한다.

    max_frames 를 지정하면 그 프레임 수만큼 실행한 뒤 종료한다 (자동 테스트용).
    기본은 1스테이지(방 5개, game/scenes/stage.py), test_room 이면 예전 시험 방 하나.
    """
    pico2d.open_canvas(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, sync=config.VSYNC)
    try:
        pico2d.hide_lattice()  # pico2d 기본 격자 배경 끄기

        renderer = Renderer(config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
        input_state = InputState()
        clock = FrameClock(config.MAX_DELTA_TIME)
        sound_player = SoundPlayer()
        bgm = BgmPlayer(config.BGM_VOLUME, config.BGM_FADE_MS)  # 방마다 배경음 (1-0 시험장은 없음)
        if test_room:
            scene = FieldScene(Grid(config.GRID_COLS, config.GRID_ROWS, config.RENDER_TILE_SIZE))
        else:
            scene = Stage(config.STAGE1_MAPS, config.STAGE1_NAMES)

        frames = 0
        while True:
            dt = clock.tick(time.perf_counter())

            poll_input(input_state)
            if input_state.quit_requested or input_state.was_pressed(Action.QUIT):
                break

            scene.update(dt, input_state)
            is_wall = getattr(scene, "sound_is_wall", None)  # 벽 뒤 소리는 작게 (2026-12-04 공간 음향)
            sound_player.play(scene.sounds.take(), scene.player_tile, is_wall)  # 이번 프레임에 난 효과음 (거리·벽·좌우)
            sound_player.update_loops(scene.loops, scene.player_tile, is_wall)  # 불타는 소리처럼 계속 울리는 소리
            bgm.set(scene.bgm_path)

            pico2d.clear_canvas()
            scene.draw(renderer)
            pico2d.update_canvas()

            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
    finally:
        pico2d.close_canvas()

    return frames
