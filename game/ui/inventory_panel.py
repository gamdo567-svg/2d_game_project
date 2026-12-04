"""인벤토리 창 (2026-12-03 사용자 요청: Tab 으로 열고, 마법은 룬으로 검에 장착. 기존 HP 처럼 게임 디자인에 맞게).

- Tab 으로 열고 닫는다. 열려 있어도 게임은 계속 진행된다 (사용자 결정). 열린 동안 마우스 왼쪽 클릭은 공격이 아니라 창 조작.
- 왼쪽: 검 칸과 룬 칸 1·2·3. 오른쪽: 가방(10×6 칸). 아래: 마우스를 올린 아이템의 설명.
- 아이템마다 차지하는 칸이 다르다 (같은 날 사용자 요청: 타르코프처럼). 룬 2×2, 검 1×4. 가방의 아이템은 차지한 칸을
  하나로 묶어 그린다. 끌면 잡은 자리 그대로 마우스를 따라가고, 가방 위에서는 놓일 칸이 초록(놓을 수 있음)·빨강(없음)으로 보인다.
- 룬 칸 아래에 끼운 마법 룬들로 E 가 입힐 마법 이름 (2026-12-04 마법 섞기, 1·2·3 고르기는 없어짐).
- 가방은 칸 사이 틈 없이 붙은 격자 (2026-12-04 사용자: 타르코프처럼). 안내 글·칸 이름·"Tab 닫기" 는 뺌 (같은 날 사용자: 쓸데없는 글).
- 그림은 PixelLab 쇠·청동 틀 (assets/concepts/pixellab/inventory/build_inventory.py). 글자(제목·칸 번호·아이템 이름·설명)는
  미리 찍은 도트 글자 그림 (build_inventory_text.py, 같은 날 사용자: 글자도 게임 컨셉에 맞게 그림으로).

update 는 입력·인벤토리만 다루고 그리기는 draw(renderer) 에서만 한다 (pico2d 를 import 하지 않음).
좌표: 창 안 배치는 창 왼쪽 위를 원점으로 아래로 늘어나는 픽셀(INVENTORY_LAYOUT), 화면 좌표로 바꿔 판정·그리기.
"""
from __future__ import annotations

import copy

from game import config
from game.input.input_state import Action, InputState
from game.player.inventory import BAG, RUNE, WEAPON, Cell, Inventory, Item, Location, Potion, Rune, Sword

Rect = tuple[float, float, float, float]  # 화면 좌표 (왼, 아래, 오른, 위)


class InventoryPanel:
    def __init__(self) -> None:
        self.open = False
        self.hover: Location | None = None  # 마우스 아래 칸 (가방이면 그 칸, 기준 칸이 아님)
        self.drag: Location | None = None  # 끌고 있는 아이템이 있던 자리 (가방이면 기준 칸)
        self.drag_offset = (0.0, 0.0)  # 끄는 아이템 왼쪽 위에서 마우스까지 (화면 픽셀, 오른쪽 +, 아래 +)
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
        """장비 칸 또는 가방 한 칸의 화면 사각형."""
        lay = config.INVENTORY_LAYOUT
        kind, i = loc
        if kind == RUNE:
            x, y = lay["sockets"]
            size = lay["socket_size"]
            return self._to_screen(x, y + i * lay["socket_pitch"], size, size)
        if kind == WEAPON:
            return self._to_screen(*lay["weapon"], *lay["weapon_size"])
        return self.item_rect(i, (1, 1))

    def item_rect(self, anchor: Cell, size: tuple[int, int]) -> Rect:
        """가방에서 기준 칸 anchor 부터 size(가로, 세로) 칸을 차지하는 사각형 (칸 사이 틈 포함)."""
        lay = config.INVENTORY_LAYOUT
        x, y = lay["bag"]
        pitch, slot = lay["slot_pitch"], lay["slot_size"]
        (c, r), (w, h) = anchor, size
        return self._to_screen(x + c * pitch, y + r * pitch, (w - 1) * pitch + slot, (h - 1) * pitch + slot)

    def locations(self, inventory: Inventory) -> list[Location]:
        """장비 칸들과 가방의 모든 칸."""
        bag = [(BAG, (c, r)) for r in range(inventory.rows) for c in range(inventory.cols)]
        return [(WEAPON, 0)] + [(RUNE, i) for i in range(len(inventory.runes))] + bag

    def location_at(self, inventory: Inventory, x: float, y: float) -> Location | None:
        for loc in [(WEAPON, 0)] + [(RUNE, i) for i in range(len(inventory.runes))]:
            left, bottom, right, top = self.slot_rect(loc)
            if left <= x < right and bottom <= y < top:
                return loc
        if self._in_bag(inventory, x, y):
            # 가방은 칸 줄까지 칸으로 친다 (2×2 룬의 가운데가 칸 줄 위라 비어 보이던 문제, 2026-12-04)
            left, _, _, top = self.item_rect((0, 0), (1, 1))
            pitch = config.INVENTORY_LAYOUT["slot_pitch"]
            col, row = int((x - left) // pitch), int((top - y) // pitch)
            return BAG, (min(col, inventory.cols - 1), min(row, inventory.rows - 1))
        return None

    def _cell_near(self, inventory: Inventory, x: float, y: float) -> Cell:
        """화면 점에서 가장 가까운 가방 칸 (가방 밖이어도 늘려서 셈)."""
        left, _, _, top = self.item_rect((0, 0), (1, 1))
        pitch = config.INVENTORY_LAYOUT["slot_pitch"]
        return round((x - left) / pitch), round((top - y) / pitch)

    def _in_bag(self, inventory: Inventory, x: float, y: float) -> bool:
        left, _, _, top = self.item_rect((0, 0), (1, 1))
        pitch = config.INVENTORY_LAYOUT["slot_pitch"]
        return left <= x < left + inventory.cols * pitch and top - inventory.rows * pitch < y <= top

    @staticmethod
    def item_size_px(item: Item) -> tuple[float, float]:
        lay = config.INVENTORY_LAYOUT
        w, h = item.size
        pitch, slot = lay["slot_pitch"], lay["slot_size"]
        return (w - 1) * pitch + slot, (h - 1) * pitch + slot

    def drop_target(self, inventory: Inventory) -> Location | None:
        """지금 손을 떼면 놓일 자리. 가방 위면 끄는 아이템 왼쪽 위에서 가장 가까운 기준 칸."""
        if self.drag is None:
            return None
        x, y = self.mouse
        if self.hover is not None and self.hover[0] != BAG:
            return self.hover
        if not self._in_bag(inventory, x, y):
            return None
        ox, oy = self.drag_offset
        return BAG, self._cell_near(inventory, x - ox, y + oy)  # 끄는 아이템 왼쪽 위가 가장 가까운 칸 모서리로

    def can_drop(self, inventory: Inventory, target: Location) -> bool:
        """그 자리에 놓으면 옮겨지는지 (복사본에 해 봄)."""
        trial = copy.deepcopy(inventory)
        return trial.move(self.drag, target)

    # ----- 입력 -----
    def toggle(self) -> None:
        self.open = not self.open
        self.drag = self._press_at = None

    def update(self, input_state: InputState, player) -> None:
        """Tab 으로 열고 닫고, 열려 있으면 마우스로 아이템을 옮기거나 룬 칸을 고른다. 열린 동안 클릭은 공격으로 쓰지 않는다."""
        if input_state.was_pressed(Action.INVENTORY):
            self.toggle()
        if not self.open:
            return
        input_state.block(Action.ATTACK)
        inventory = player.inventory
        self.mouse = (input_state.mouse_x, input_state.mouse_y)
        self.hover = self.location_at(inventory, *self.mouse)
        if input_state.mouse_right_pressed and self.drag is None and self.hover is not None and self.hover[0] == BAG:
            found = inventory.item_at(self.hover[1])
            if found is not None and isinstance(found[1], Potion):
                if player.start_drink(found[1].kind):  # 오른쪽 클릭: 포션 마시기 (2026-12-04)
                    self.toggle()  # 쓰는 순간 인벤이 닫혀 마시는 동작이 보이게 (같은 날 사용자)
                    return
        if input_state.mouse_pressed:
            self._press_at = self.hover
            self._start_drag(inventory)
        if input_state.mouse_released:
            moved = False
            target = self.drop_target(inventory)
            if target is not None and target != self.drag:
                moved = inventory.move(self.drag, target)
                if moved:
                    player.sync_runes()
            self.drag = self._press_at = None

    def _start_drag(self, inventory: Inventory) -> None:
        loc = self.hover
        if loc is None:
            return
        x, y = self.mouse
        if loc[0] == BAG:
            found = inventory.item_at(loc[1])
            if found is None:
                return
            anchor, item = found
            left, _, _, top = self.item_rect(anchor, item.size)
            self.drag = (BAG, anchor)
            self.drag_offset = (x - left, top - y)  # 잡은 자리 그대로 끌림
            return
        item = inventory.get(loc)
        if item is not None:
            w, h = self.item_size_px(item)
            self.drag = loc
            self.drag_offset = (w / 2, h / 2)  # 장비 칸에서 꺼내면 아이템 가운데를 잡음

    # ----- 그리기 -----
    def draw(self, renderer, player) -> None:
        if not self.open:
            return
        d = config.INVENTORY_IMAGE_DIR
        lay = config.INVENTORY_LAYOUT
        inventory = player.inventory
        wl, wb, wr, wt = self.window_rect()
        _image(renderer, d / "window.png", (wl, wb, wr, wt))
        renderer.draw_image_centered(str(_text("title")), (wl + wr) / 2, wt - lay["title_y"], scale=1 / config.RENDER_SCALE)
        self._draw_weapon(renderer, player)
        for i in range(len(inventory.runes)):
            self._draw_socket(renderer, player, i)
        magic = inventory.magic()
        if magic is not None:  # 끼운 마법 룬들로 E 가 입힐 마법 (2026-12-04 마법 섞기)
            x, y = lay["magic_label"]
            renderer.draw_image_centered(str(_text(f"magic_{magic}")), wl + x, wt - y, scale=1 / config.RENDER_SCALE)
        self._draw_bag(renderer, inventory)
        self._draw_description(renderer, player)
        if self.drag is not None and inventory.get(self.drag) is not None:  # 끌고 있는 아이템은 잡은 자리 그대로 마우스를 따라감
            item = inventory.get(self.drag)
            w, h = self.item_size_px(item)
            x, y = self.mouse
            ox, oy = self.drag_offset
            _draw_item(renderer, item, (x - ox, y + oy - h, x - ox + w, y + oy))

    def _draw_weapon(self, renderer, player) -> None:
        rect = self.slot_rect((WEAPON, 0))
        _image(renderer, config.INVENTORY_IMAGE_DIR / "weapon_panel.png", rect)
        if self.hover == (WEAPON, 0) and self.drag != (WEAPON, 0):
            renderer.fill_mist(rect[0] + 6, rect[1] + 6, rect[2] - 6, rect[3] - 6, 0.08)
        self._draw_drop_slot(renderer, player.inventory, (WEAPON, 0), rect)
        sword = player.inventory.weapon
        if sword is not None and self.drag != (WEAPON, 0):
            _draw_sword(renderer, sword, rect)

    def _draw_socket(self, renderer, player, i: int) -> None:
        loc = (RUNE, i)
        rect = self.slot_rect(loc)
        left, bottom, right, top = rect
        _image(renderer, config.INVENTORY_IMAGE_DIR / "socket.png", rect)
        item = player.inventory.get(loc)
        active_parts = config.MAGIC_PARTS.get(player.enchant.active, (player.enchant.active,))
        if player.enchant.active is not None and item is not None and item.kind in active_parts:
            renderer.fill_mist(left + 12, bottom + 12, right - 12, top - 12, 0.12)  # 검에 입힌 룬: 홈이 은은히 밝음
        if loc == self.hover and self.drag != loc:
            renderer.fill_mist(left + 6, bottom + 6, right - 6, top - 6, 0.08)
        self._draw_drop_slot(renderer, player.inventory, loc, rect)
        if item is not None and loc != self.drag:
            cx, cy = (left + right) / 2, (bottom + top) / 2
            renderer.draw_image_centered(str(_rune_path(item, small=True)), cx, cy, scale=1 / config.RENDER_SCALE)

    def _draw_drop_slot(self, renderer, inventory: Inventory, loc: Location, rect: Rect) -> None:
        """장비 칸 위로 아이템을 끌고 있으면 놓을 수 있는지 색으로."""
        if self.drag is None or self.drag == loc or self.drop_target(inventory) != loc:
            return
        _drop_mark(renderer, rect, self.can_drop(inventory, loc))

    def _draw_bag(self, renderer, inventory: Inventory) -> None:
        colors = config.INVENTORY_COLORS
        lay = config.INVENTORY_LAYOUT
        left, _, _, top = self.item_rect((0, 0), (1, 1))
        edge = 1 + lay["grid_border"]  # 첫 칸 안쪽에서 격자 판 바깥까지
        renderer.draw_image_at(str(config.INVENTORY_IMAGE_DIR / "bag_grid.png"), left - edge, top + edge,
                               scale=1 / config.RENDER_SCALE)
        hovered = inventory.item_at(self.hover[1]) if self.hover is not None and self.hover[0] == BAG else None
        for anchor, item in inventory.bag.items():
            if self.drag == (BAG, anchor):
                continue
            rect = self.item_rect(anchor, item.size)
            left, bottom, right, top = rect
            # 차지한 칸을 한 덩어리로: 어둡게 덮고 테두리
            renderer.fill_rect(left, bottom, right, top, colors["item_bg"])  # 차지한 칸을 덮어 칸 줄이 비치지 않게
            if hovered is not None and hovered[0] == anchor and self.drag is None:
                renderer.fill_mist(left + 1, bottom + 1, right - 1, top - 1, 0.08)
            _outline(renderer, rect, colors["item_edge"])
            _draw_item(renderer, item, rect)
        target = self.drop_target(inventory)
        if target is not None and target[0] == BAG:  # 놓일 자리
            item = inventory.get(self.drag)
            ok = self.can_drop(inventory, target)
            c, r = target[1]
            w, h = item.size
            # 가방 밖으로 나가는 부분은 그리지 않음
            c0, r0 = max(0, c), max(0, r)
            c1, r1 = min(inventory.cols, c + w), min(inventory.rows, r + h)
            if c0 < c1 and r0 < r1:
                _drop_mark(renderer, self.item_rect((c0, r0), (c1 - c0, r1 - r0)), ok)

    def _draw_description(self, renderer, player) -> None:
        """마우스를 올린(끄는) 아이템의 이름·설명 글자 그림. 없으면 비워 둠."""
        lay = config.INVENTORY_LAYOUT
        x, y = lay["desc"]
        wl, _, wr, wt = self.window_rect()
        renderer.fill_rect(wl + x, wt - y + 8, wr - x, wt - y + 9, config.INVENTORY_COLORS["line"])
        item = self._described_item(player.inventory)
        if item is None:
            return
        key = text_key(item)
        scale = 1 / config.RENDER_SCALE
        renderer.draw_image_at(str(_text(f"name_{key}")), wl + x, wt - y, scale=scale)
        for k in range(len(item_lines(item))):
            renderer.draw_image_at(str(_text(f"desc_{key}_{k}")), wl + x, wt - y - 34 - k * 20, scale=scale)

    def _described_item(self, inventory: Inventory) -> Item | None:
        if self.drag is not None:
            return inventory.get(self.drag)
        if self.hover is None:
            return None
        if self.hover[0] == BAG:
            found = inventory.item_at(self.hover[1])
            return found[1] if found is not None else None
        return inventory.get(self.hover)


def text_key(item: Item) -> str:
    """글자 그림 이름에 쓰는 아이템 열쇠 (build_inventory_text.py 와 같음)."""
    if isinstance(item, Potion):
        return item.kind
    return f"rune_{item.kind}" if isinstance(item, Rune) else f"sword_{item.weapon}"


def item_lines(item: Item) -> tuple[str, ...]:
    if isinstance(item, Potion):
        return config.POTIONS[item.kind]["desc"]
    return config.RUNE_DESCRIPTIONS[item.kind] if isinstance(item, Rune) else config.SWORD_TYPES[item.weapon]["desc"]


def _text(name: str):
    return config.INVENTORY_IMAGE_DIR / "text" / f"{name}.png"


def _rune_path(item: Rune, small: bool = False):
    return config.INVENTORY_IMAGE_DIR / f"rune_{item.kind}{'_small' if small else ''}.png"


def _draw_item(renderer, item: Item, rect: Rect) -> None:
    if isinstance(item, Sword):
        _draw_sword(renderer, item, rect)
    elif isinstance(item, Potion):  # 포션 병 + 오른쪽 아래 쌓인 수 (2개 이상일 때)
        _image(renderer, config.ITEM_IMAGE_DIR / f"{item.kind}.png", rect)
        if item.count > 1:
            renderer.draw_image_at(str(_text(f"count_{item.count}")), rect[2] - 15, rect[1] + 19,
                                   scale=1 / config.RENDER_SCALE)
    else:
        _image(renderer, _rune_path(item), rect)


def _draw_sword(renderer, sword: Sword, rect: Rect) -> None:
    """옆모습 칼 그림을 세워(칼끝 위로) 사각형 가운데에 그린다. 그림 가운데와 칼 가운데의 차이(off)만큼 내려 맞춤."""
    cx, cy = (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2
    s = config.INVENTORY_SWORD_SCALE
    sw, sh, off = config.INVENTORY_SWORD_IMAGE
    renderer.draw_image_rotated(str(config.PLAYER_IMAGE_DIR / "weapons" / f"{sword.weapon}.png"),
                                cx, cy - off * s, sw * s, sh * s, 90)


def _image(renderer, path, rect: Rect) -> None:
    """그림 한 장을 화면 사각형 가운데에 그린다 (그림은 이미 화면 크기로 만들어 둠)."""
    left, bottom, right, top = rect
    renderer.draw_image_centered(str(path), (left + right) / 2, (bottom + top) / 2, scale=1 / config.RENDER_SCALE)


def _drop_mark(renderer, rect: Rect, ok: bool) -> None:
    left, bottom, right, top = rect
    path = config.INVENTORY_IMAGE_DIR / ("drop_ok.png" if ok else "drop_bad.png")
    renderer.draw_image_rotated(str(path), (left + right) / 2, (bottom + top) / 2, right - left, top - bottom, 0,
                                opacity=config.INVENTORY_DROP_ALPHA)


def _outline(renderer, rect: Rect, color) -> None:
    left, bottom, right, top = rect
    renderer.fill_rect(left, bottom, right, bottom + 1, color)
    renderer.fill_rect(left, top - 1, right, top, color)
    renderer.fill_rect(left, bottom, left + 1, top, color)
    renderer.fill_rect(right - 1, bottom, right, top, color)
