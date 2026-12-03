"""인벤토리 창 (2026-12-03 사용자 요청: Tab 으로 열고, 마법은 룬으로 검에 장착. 기존 HP 처럼 게임 디자인에 맞게).

- Tab 으로 열고 닫는다. 열려 있어도 게임은 계속 진행된다 (사용자 결정). 열린 동안 마우스 왼쪽 클릭은 공격이 아니라 창 조작.
- 왼쪽: 검(무기 칸)과 룬 칸 1·2·3. 오른쪽: 가방 칸. 아래: 마우스를 올린 룬의 설명.
- 마우스로 룬을 끌어 다른 칸에 놓으면 옮겨지고(있으면 서로 바뀜), 룬 칸을 클릭하면 그 칸을 고른다 (1·2·3 키와 같음).
- 그림은 PixelLab 쇠·청동 틀 (assets/concepts/pixellab/inventory/build_inventory.py).

update 는 입력·인벤토리만 다루고 그리기는 draw(renderer) 에서만 한다 (pico2d 를 import 하지 않음).
좌표: 창 안 배치는 창 왼쪽 위를 원점으로 아래로 늘어나는 픽셀(INVENTORY_LAYOUT), 화면 좌표로 바꿔 판정·그리기.
"""
from __future__ import annotations

from game import config
from game.input.input_state import Action, InputState
from game.player.inventory import BAG, RUNE, Location, Rune

Rect = tuple[float, float, float, float]  # 화면 좌표 (왼, 아래, 오른, 위)


class InventoryPanel:
    def __init__(self) -> None:
        self.open = False
        self.hover: Location | None = None
        self.drag: Location | None = None  # 끌고 있는 아이템이 있던 칸
        self._press_at: Location | None = None
        self.mouse = (0.0, 0.0)

    # ----- 배치 -----
    @staticmethod
    def window_rect() -> Rect:
        w, h = config.INVENTORY_WINDOW_SIZE
        left = (config.SCREEN_WIDTH - w) // 2
        bottom = config.SCREEN_HEIGHT - config.INVENTORY_WINDOW_TOP - h
        return left, bottom, left + w, bottom + h

    def _to_screen(self, x: float, y: float, w: float, h: float) -> Rect:
        """창 안 (왼쪽 위 원점, 아래로) 사각형 → 화면 사각형."""
        left, _, _, top = self.window_rect()
        return left + x, top - y - h, left + x + w, top - y

    def slot_rect(self, loc: Location) -> Rect:
        lay = config.INVENTORY_LAYOUT
        kind, i = loc
        if kind == RUNE:
            x, y = lay["sockets"]
            size = lay["socket_size"]
            return self._to_screen(x, y + i * lay["socket_pitch"], size, size)
        x, y = lay["bag"]
        size, pitch = lay["slot_size"], lay["slot_pitch"]
        col, row = i % config.INVENTORY_BAG_COLS, i // config.INVENTORY_BAG_COLS
        return self._to_screen(x + col * pitch, y + row * pitch, size, size)

    def locations(self, inventory) -> list[Location]:
        return [(RUNE, i) for i in range(len(inventory.runes))] + [(BAG, i) for i in range(len(inventory.bag))]

    def location_at(self, inventory, x: float, y: float) -> Location | None:
        for loc in self.locations(inventory):
            left, bottom, right, top = self.slot_rect(loc)
            if left <= x < right and bottom <= y < top:
                return loc
        return None

    # ----- 입력 -----
    def toggle(self) -> None:
        self.open = not self.open
        self.drag = self._press_at = None

    def update(self, input_state: InputState, player) -> None:
        """Tab 으로 열고 닫고, 열려 있으면 마우스로 룬을 옮기거나 룬 칸을 고른다. 열린 동안 클릭은 공격으로 쓰지 않는다."""
        if input_state.was_pressed(Action.INVENTORY):
            self.toggle()
        if not self.open:
            return
        input_state.block(Action.ATTACK)
        inventory = player.inventory
        self.mouse = (input_state.mouse_x, input_state.mouse_y)
        self.hover = self.location_at(inventory, *self.mouse)
        if input_state.mouse_pressed:
            self._press_at = self.hover
            if self.hover is not None and inventory.get(self.hover) is not None:
                self.drag = self.hover
        if input_state.mouse_released:
            moved = False
            if self.drag is not None and self.hover is not None and self.hover != self.drag:
                moved = inventory.move(self.drag, self.hover)
                if moved:
                    player.sync_runes()
            if not moved and self.hover is not None and self.hover == self._press_at and self.hover[0] == RUNE:
                player.select_rune_slot(self.hover[1])  # 룬 칸 클릭: 그 칸 고르기 (1·2·3 키와 같음)
            self.drag = self._press_at = None

    # ----- 그리기 -----
    def draw(self, renderer, player) -> None:
        if not self.open:
            return
        d = config.INVENTORY_IMAGE_DIR
        lay = config.INVENTORY_LAYOUT
        colors = config.INVENTORY_COLORS
        inventory = player.inventory
        wl, wb, wr, wt = self.window_rect()
        _image(renderer, d / "window.png", (wl, wb, wr, wt))
        renderer.draw_text_centered((wl + wr) / 2, wt - lay["title_y"], "인벤토리", colors["title"], 20,
                                    shadow=colors["shadow"])
        renderer.draw_text(wl + lay["hint"][0], wt - lay["hint"][1], "Tab 닫기", colors["dim"], 12)
        for label, (x, y) in (("검 · 룬", lay["equip_label"]), ("가방", lay["bag_label"])):
            renderer.draw_text(wl + x, wt - y, label, colors["label"], 13)
        self._draw_weapon(renderer, player)
        for loc in self.locations(inventory):
            self._draw_slot(renderer, player, loc)
        self._draw_description(renderer, player)
        if self.drag is not None and inventory.get(self.drag) is not None:  # 끌고 있는 룬은 마우스를 따라감
            size = config.INVENTORY_RUNE_DRAW
            x, y = self.mouse
            _image(renderer, _rune_path(inventory.get(self.drag)), (x - size / 2, y - size / 2, x + size / 2, y + size / 2))

    def _draw_weapon(self, renderer, player) -> None:
        lay = config.INVENTORY_LAYOUT
        x, y = lay["weapon"]
        w, h = lay["weapon_size"]
        rect = self._to_screen(x, y, w, h)
        _image(renderer, config.INVENTORY_IMAGE_DIR / "weapon_panel.png", rect)
        cx, cy = (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2
        s = config.INVENTORY_SWORD_SCALE
        sw, sh, off = config.INVENTORY_SWORD_IMAGE
        # 옆모습 칼 그림을 세워(칼끝 위로) 그린다. 그림 가운데와 칼 가운데의 차이(off)만큼 내려 칸 가운데에 맞춤.
        renderer.draw_image_rotated(str(config.PLAYER_IMAGE_DIR / "weapons" / f"{config.PLAYER_WEAPON}.png"),
                                    cx, cy - off * s, sw * s, sh * s, 90)
        active = player.enchant.active
        if active is not None:  # 검에 입힌 속성
            renderer.draw_text_centered(cx, rect[1] - 12, config.SWORD_ELEMENT_NAMES[active],
                                        config.SWORD_ELEMENT_COLORS[active], 12, shadow=config.INVENTORY_COLORS["shadow"])

    def _draw_slot(self, renderer, player, loc: Location) -> None:
        colors = config.INVENTORY_COLORS
        rect = self.slot_rect(loc)
        left, bottom, right, top = rect
        kind, i = loc
        _image(renderer, config.INVENTORY_IMAGE_DIR / ("socket.png" if kind == RUNE else "slot.png"), rect)
        item = player.inventory.get(loc)
        if kind == RUNE and player.enchant.active is not None and item is not None and item.element == player.enchant.active:
            renderer.fill_mist(left + 12, bottom + 12, right - 12, top - 12, 0.12)  # 검에 입힌 룬: 홈이 은은히 밝음
        if loc == self.hover and self.drag != loc:
            renderer.fill_mist(left + 6, bottom + 6, right - 6, top - 6, 0.08)
        if item is not None and loc != self.drag:
            size = config.INVENTORY_RUNE_DRAW
            cx, cy = (left + right) / 2, (bottom + top) / 2
            _image(renderer, _rune_path(item), (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2))
        if kind == RUNE:
            selected = i == player.rune_slot
            renderer.draw_text(left - 14, top - 8, str(i + 1), colors["key_on" if selected else "dim"], 13)
            if selected:  # 고른 룬 칸: 네 모서리 금빛 꺾쇠
                _corners(renderer, rect, colors["select"], 7, 2)

    def _draw_description(self, renderer, player) -> None:
        lay = config.INVENTORY_LAYOUT
        colors = config.INVENTORY_COLORS
        x, y = lay["desc"]
        wl, _, wr, wt = self.window_rect()
        renderer.fill_rect(wl + x, wt - y + 8, wr - x, wt - y + 9, colors["line"])
        loc = self.drag or self.hover
        item = player.inventory.get(loc) if loc is not None else None
        if item is None:
            for k, line in enumerate(config.INVENTORY_HINT):
                renderer.draw_text(wl + x, wt - y - 12 - k * 22, line, colors["dim"], 13)
            return
        renderer.draw_text(wl + x, wt - y - 10, item.name, config.SWORD_ELEMENT_COLORS[item.element], 17)
        for k, line in enumerate(config.RUNE_DESCRIPTIONS[item.element]):
            renderer.draw_text(wl + x, wt - y - 36 - k * 21, line, colors["text"], 13)


def _rune_path(item: Rune):
    return config.INVENTORY_IMAGE_DIR / f"rune_{item.element}.png"


def _image(renderer, path, rect: Rect) -> None:
    """그림 한 장을 화면 사각형에 맞춰 그린다 (그림은 이미 화면 크기로 만들어 둠)."""
    left, bottom, right, top = rect
    renderer.draw_image_centered(str(path), (left + right) / 2, (bottom + top) / 2, scale=1 / config.RENDER_SCALE)


def _corners(renderer, rect: Rect, color, arm: int, thick: int) -> None:
    left, bottom, right, top = rect
    for x, y, dx, dy in ((left, top, 1, -1), (right, top, -1, -1), (left, bottom, 1, 1), (right, bottom, -1, 1)):
        x0 = x if dx > 0 else x - arm
        y0 = y - thick if dy < 0 else y
        renderer.fill_rect(x0, y0, x0 + arm, y0 + thick, color)  # 가로
        x1 = x if dx > 0 else x - thick
        y1 = y - arm if dy < 0 else y
        renderer.fill_rect(x1, y1, x1 + thick, y1 + arm, color)  # 세로
