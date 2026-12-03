"""인벤토리 확인용 화면 캡처: 1-0 에서 Tab 으로 창을 열고, 어둠 룬을 가방으로 옮기고, 불을 입힌 상태에서 마우스를 룬 칸 위에 둔다.
실행: python assets/concepts/pixellab/inventory/capture_inventory.py <저장할 png> [drag | bad]
(drag: 전기 룬을 끌어 가방 빈자리 위로, bad: 강철 장검을 룬과 겹치는 자리 위로 - 빨강 표시,
stat: 공격의 룬을 룬 칸 3 에 끼우고 체력의 룬 위에 마우스)"""
import ctypes
import sys

sys.path.insert(0, r"C:\Users\gamdo\2d_game_project")
import pico2d  # noqa: E402
import pico2d.pico2d as P  # noqa: E402
import sdl2  # noqa: E402
from PIL import Image  # noqa: E402

from game import config  # noqa: E402
from game.input.input_state import Action, InputState  # noqa: E402
from game.player.inventory import BAG, RUNE  # noqa: E402
from game.render.renderer import Renderer  # noqa: E402
from game.scenes.stage import Stage  # noqa: E402

pico2d.open_canvas(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, sync=False)
r = Renderer(config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
stage = Stage(config.STAGE1_MAPS, config.STAGE1_NAMES)
inp = InputState()
for _ in range(200):
    stage.update(1 / 60, inp)
    inp.begin_frame()
room = stage.room
player = room.player
player.inventory.move((RUNE, 2), (BAG, (3, 0)))  # 어둠 룬은 가방에
player.sync_runes()
player.enchant.active = "fire"
panel = room.inventory_panel
inp.press(Action.INVENTORY)
cx = lambda loc: ((panel.slot_rect(loc)[0] + panel.slot_rect(loc)[2]) / 2, (panel.slot_rect(loc)[1] + panel.slot_rect(loc)[3]) / 2)
room.update(1 / 60, inp)
inp.begin_frame()
inp.release(Action.INVENTORY)
inp.move_mouse(*cx((RUNE, 1)))
if len(sys.argv) > 2 and sys.argv[2] == "stat":  # 공격의 룬을 룬 칸 3 에 끼우고 체력의 룬 위에 마우스 (2026-12-04)
    from game.player.inventory import Rune  # noqa: E402
    might = next(a for a, i in player.inventory.bag.items() if i == Rune("might"))
    player.inventory.move((BAG, might), (RUNE, 2))
    player.sync_runes()
    vit = next(a for a, i in player.inventory.bag.items() if i == Rune("vitality"))
    left, bottom, right, top = panel.item_rect(vit, (2, 2))
    inp.move_mouse((left + right) / 2, (bottom + top) / 2)
    sys.argv = sys.argv[:2]
if len(sys.argv) > 2 and sys.argv[2] == "bad":  # 강철 장검(가방 (0,0))을 잡음
    inp.move_mouse(*cx((BAG, (0, 1))))
if len(sys.argv) > 2:  # 전기 룬을 끌고 가방 위로
    inp.press_mouse()
    room.update(1 / 60, inp)
    inp.begin_frame()
    left, bottom, right, top = panel.item_rect((6, 2) if sys.argv[2] == "drag" else (3, 1), (2, 2))
    inp.move_mouse((left + right) / 2, (bottom + top) / 2)
room.update(1 / 60, inp)
pico2d.clear_canvas()
stage.draw(r)
w, h = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
buf = ctypes.create_string_buffer(w * h * 4)
sdl2.SDL_RenderReadPixels(P.renderer, None, sdl2.SDL_PIXELFORMAT_ABGR8888, buf, w * 4)
Image.frombuffer("RGBA", (w, h), buf, "raw", "RGBA", 0, 1).convert("RGB").save(sys.argv[1])
pico2d.close_canvas()
print("ok")
