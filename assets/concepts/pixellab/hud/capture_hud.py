"""HUD 확인용 화면 캡처: 1-0 시험장에서 주인공 체력을 줄여 잔상이 보이는 순간을 찍는다.
실행: python assets/concepts/pixellab/hud/capture_hud.py <저장할 png>"""
import ctypes
import sys

sys.path.insert(0, r"C:\Users\gamdo\2d_game_project")
import pico2d  # noqa: E402
import pico2d.pico2d as P  # noqa: E402
import sdl2  # noqa: E402
from PIL import Image  # noqa: E402

from game import config  # noqa: E402
from game.input.input_state import InputState  # noqa: E402
from game.render.renderer import Renderer  # noqa: E402
from game.scenes.stage import Stage  # noqa: E402

pico2d.open_canvas(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, sync=False)
r = Renderer(config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
stage = Stage(config.STAGE1_MAPS, config.STAGE1_NAMES)
inp = InputState()
for _ in range(60):
    stage.update(1 / 60, inp)
    inp.begin_frame()
room = stage.room
room.player.posture.value = 0.5
room.player.hp = 58  # 맞은 직후처럼: 잃은 만큼 잔상
room.hp_lag, room.hp_lag_hold = 80.0, 1.0
pico2d.clear_canvas()
stage.draw(r)
w, h = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
buf = ctypes.create_string_buffer(w * h * 4)
sdl2.SDL_RenderReadPixels(P.renderer, None, sdl2.SDL_PIXELFORMAT_ABGR8888, buf, w * 4)
Image.frombuffer("RGBA", (w, h), buf, "raw", "RGBA", 0, 1).convert("RGB").save(sys.argv[1])
pico2d.close_canvas()
print("ok")
