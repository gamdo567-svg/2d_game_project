"""스테이지: 방(맵) 여러 개를 문으로 잇는다 (2026-11-30 사용자 결정: 1스테이지 = 방 5개, 방마다 크기가 다름,
앞뒤로 오가며 방 상태를 기억, 마지막 방은 몬스터를 다 잡으면 출구가 열리고 들어가면 스테이지 클리어).

- 방은 처음 들어갈 때 FieldScene 으로 만들고 계속 갖고 있어(처치한 몬스터·함정 상태 기억) 다시 오면 그대로 이어 간다.
  스테이지 방의 몬스터는 다시 나타나지 않는다 (respawn=False).
- 주인공은 하나를 방에서 방으로 옮긴다 (Player.enter_room: 체력·검 속성은 그대로).
- 문(`>` 다음 방, `<` 이전 방)에 다 들어서면 화면이 어두워졌다(FADE) 다음 방의 맞은편 문 앞 칸에서 방 안쪽을 보고 선다.
  넘어가는 동안은 방을 멈춘다. 방에 들어서면 위에 방 이름이 잠깐 뜬다.
- 방마다 그 방 몬스터를 다 잡아야 다음 방 문(쇠창살)이 열린다 (같은 날 사용자 요청). 마지막 방의 다음 문으로 들어가면 'STAGE CLEAR'.

pico2d 를 import 하지 않는다 (그리기는 renderer 로만).
"""
from __future__ import annotations

from game import config
from game.input.input_state import InputState
from game.player.facing import Facing
from game.scenes.door_draw import door_side
from game.scenes.field_scene import FieldScene, _hud_meta


class Stage:
    def __init__(self, map_paths: list, names: list[str] | None = None) -> None:
        if not map_paths:
            raise ValueError("스테이지에 방이 없습니다.")
        self.map_paths = list(map_paths)
        self.names = list(names or [f"{i + 1}" for i in range(len(map_paths))])
        self.rooms: dict[int, FieldScene] = {}
        self.index = 0
        room = self._room(0)
        self.player = room.player
        self.fade_left = 0.0  # 어두워지는 중 (끝나면 방을 바꿈)
        self.fade_in_left = 0.0  # 밝아지는 중
        self.pending: tuple[int, str] | None = None  # (갈 방, 도착할 문 종류 "back"/"next")
        self.banner_left = config.STAGE_BANNER_TIME
        self.cleared = False

    @property
    def bgm_path(self):
        """지금 방의 배경음 (STAGE1_SILENT_ROOMS 방은 없음)."""
        return None if self.names[self.index] in config.STAGE1_SILENT_ROOMS else config.BGM_PATH

    @property
    def sounds(self):
        """지금 방의 효과음 (재생기가 가져감)."""
        return self.room.sounds

    @property
    def sound_is_wall(self):
        return self.room.sound_is_wall

    @property
    def player_tile(self) -> tuple[float, float]:
        return self.room.player_tile

    @property
    def loops(self) -> dict:
        return self.room.loops

    @property
    def room(self) -> FieldScene:
        return self.rooms[self.index]

    def _room(self, index: int) -> FieldScene:
        if index not in self.rooms:
            # 모든 방: 그 방 몬스터를 다 잡아야 다음 방 문이 열림 (같은 날 사용자 요청, 몬스터가 없는 방은 늘 열림)
            self.rooms[index] = FieldScene(map_path=self.map_paths[index], respawn=False, lock_exit=True)
            if self.rooms:  # 인벤토리 창은 방을 옮겨도 같은 것 (열린 채 문을 지나도 그대로)
                self.rooms[index].inventory_panel = next(iter(self.rooms.values())).inventory_panel
        return self.rooms[index]

    # ----- 로직 -----
    def update(self, dt: float, input_state: InputState) -> None:
        self.banner_left = max(0.0, self.banner_left - dt)
        if self.fade_left > 0.0:
            self.fade_left -= dt
            if self.fade_left <= 0.0:
                self._arrive(*self.pending)
                self.fade_in_left = config.STAGE_FADE_TIME
            return
        if self.fade_in_left > 0.0:
            self.fade_in_left = max(0.0, self.fade_in_left - dt)
        room = self.room
        room.update(dt, input_state)
        request = room.door_request
        if request == "next":
            if self.index + 1 < len(self.map_paths):
                self._leave(self.index + 1, "back")
            elif not self.cleared:
                self.cleared = True
                self.banner_left = config.STAGE_CLEAR_TIME
                room.sounds.emit("stage_clear")
        elif request == "back" and self.index > 0:
            self._leave(self.index - 1, "next")

    def _leave(self, index: int, arrive_door: str) -> None:
        self.pending = (index, arrive_door)
        self.fade_left = config.STAGE_FADE_TIME

    def _arrive(self, index: int, door_kind: str) -> None:
        """index 방의 door_kind 문 앞 칸(방 안쪽)에 주인공을 세운다."""
        room = self._room(index)
        doors = room.tile_map.back_doors if door_kind == "back" else room.tile_map.next_doors
        col, row = doors[0] if doors else (room.player.col, room.player.row)
        if doors:
            dx, dy = door_side(room.tile_map, col, row)
            col, row = col - dx, row - dy  # 문 앞 (방 안쪽) 칸
            facing = Facing((-dx, -dy))
        else:
            facing = self.player.facing
        self.player.enter_room(room.grid, col, row, facing, room.can_enter)
        room.player = self.player
        room.entry = (col, row, facing)  # 이 방에서 죽으면 여기서 부활 (2026-12-04)
        room.door_request = None
        room._follow_player()
        self.index = index
        self.pending = None
        self.banner_left = config.STAGE_BANNER_TIME

    # ----- 그리기 -----
    def draw(self, renderer) -> None:
        self.room.draw(renderer)
        w, h = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
        if self.fade_left > 0.0:
            renderer.fill_shade(0, 0, w, h, 1.0 - self.fade_left / config.STAGE_FADE_TIME)
        elif self.fade_in_left > 0.0:
            renderer.fill_shade(0, 0, w, h, self.fade_in_left / config.STAGE_FADE_TIME)
        if self.banner_left > 0.0 and self.fade_left <= 0.0:
            self._draw_banner(renderer, w, h)

    def _draw_banner(self, renderer, w: float, h: float) -> None:
        """방 이름 판 (2026-12-01 사용자: 스테이지 알리는 UI 를 게임에 맞게): HUD 와 같은 PixelLab 쇠·청동 판 위에 글자.
        위에서 내려와 머물다 다시 올라감 (STAGE CLEAR 는 화면 가운데에 머묾). 판 그림이 없으면 예전 어두운 상자."""
        text = "STAGE CLEAR" if self.cleared else f"STAGE {self.names[self.index]}"
        total = config.STAGE_CLEAR_TIME if self.cleared else config.STAGE_BANNER_TIME
        shown = total - self.banner_left
        slide = config.STAGE_BANNER_SLIDE
        k = max(0.0, 1.0 - shown / slide, 0.0 if self.cleared else 1.0 - self.banner_left / slide)
        k = k * k  # 끝에서 부드럽게 멈춤
        y = (h / 2 if self.cleared else h - config.STAGE_BANNER_TOP) + k * config.STAGE_BANNER_RISE
        meta = _hud_meta().get("stage_banner")
        if meta is None:
            box_w = 16 + len(text) * 11
            renderer.fill_shade(w / 2 - box_w / 2, y - 20, w / 2 + box_w / 2, y + 20, 0.6)
            renderer.draw_text(w / 2 - box_w / 2 + 8, y, text, config.STAGE_BANNER_COLOR)
            return
        bw, bh = meta["size"]
        renderer.draw_image_centered(str(config.HUD_DIR / "stage_banner.png"), w / 2, y,
                                     scale=1 / config.RENDER_SCALE)
        l, t, r, b = meta["inner"]
        cy = y + bh / 2 - (t + b) / 2  # 판 안쪽 칸 가운데
        renderer.draw_text_centered(w / 2 - bw / 2 + (l + r) / 2, cy, text, config.STAGE_BANNER_COLOR,
                                    config.STAGE_BANNER_TEXT_SIZE, shadow=config.STAGE_BANNER_SHADOW)
