"""인벤토리 (2026-12-03 사용자 요청: Tab 으로 여는 인벤토리, 마법은 룬으로 검에 장착).

- 가방 칸(INVENTORY_BAG_COLS × INVENTORY_BAG_ROWS)과 검의 룬 칸(INVENTORY_RUNE_SLOTS = 3)이 있다.
- 지금 아이템은 룬뿐이다 (불·전기·어둠). 가방 칸은 나중에 다른 아이템도 담는다.
- 룬 칸에는 룬만 들어간다. 두 칸 사이를 옮기면 서로 바뀐다 (빈칸이면 그냥 옮김).
- 룬 칸에 끼운 룬이 1·2·3 으로 고르고 E 로 검에 입힐 수 있는 속성이다 (Player.select_rune_slot).

pico2d 를 쓰지 않는 순수 로직이다.
"""
from __future__ import annotations

from dataclasses import dataclass

from game import config

BAG = "bag"
RUNE = "rune"
Location = tuple[str, int]  # (BAG 또는 RUNE, 칸 번호)


@dataclass(frozen=True)
class Rune:
    """검에 끼우는 룬. element 는 config.SWORD_ELEMENTS 중 하나."""
    element: str

    @property
    def name(self) -> str:
        return f"{config.SWORD_ELEMENT_NAMES[self.element]}의 룬"


class Inventory:
    def __init__(self, bag_size: int = config.INVENTORY_BAG_COLS * config.INVENTORY_BAG_ROWS,
                 rune_slots: int = config.INVENTORY_RUNE_SLOTS) -> None:
        self.bag: list[Rune | None] = [None] * bag_size
        self.runes: list[Rune | None] = [None] * rune_slots

    @classmethod
    def starting(cls) -> Inventory:
        """처음 가진 것: 불·전기·어둠 룬을 룬 칸 1·2·3 에 끼운 채 (예전 1·2·3 고르기와 같게)."""
        inv = cls()
        for i, element in enumerate(config.INVENTORY_START_RUNES[:len(inv.runes)]):
            inv.runes[i] = Rune(element)
        return inv

    def _list(self, kind: str) -> list:
        return self.bag if kind == BAG else self.runes

    def valid(self, loc: Location) -> bool:
        kind, index = loc
        return kind in (BAG, RUNE) and 0 <= index < len(self._list(kind))

    def get(self, loc: Location) -> Rune | None:
        return self._list(loc[0])[loc[1]] if self.valid(loc) else None

    def accepts(self, loc: Location, item: Rune | None) -> bool:
        """그 칸에 item 을 둘 수 있는지 (빈칸으로 만드는 것은 언제나 됨). 룬 칸은 룬만."""
        if not self.valid(loc):
            return False
        return item is None or loc[0] == BAG or isinstance(item, Rune)

    def move(self, src: Location, dst: Location) -> bool:
        """src 의 아이템을 dst 로 옮긴다. dst 에 아이템이 있으면 서로 바뀐다. 옮겼으면 True."""
        item = self.get(src)
        if item is None or src == dst:
            return False
        other = self.get(dst)
        if not (self.accepts(dst, item) and self.accepts(src, other)):
            return False
        self._list(dst[0])[dst[1]] = item
        self._list(src[0])[src[1]] = other
        return True

    def add(self, item: Rune) -> Location | None:
        """가방의 첫 빈칸에 넣는다. 자리가 없으면 None."""
        for i, slot in enumerate(self.bag):
            if slot is None:
                self.bag[i] = item
                return BAG, i
        return None

    def equipped_elements(self) -> list[str]:
        return [r.element for r in self.runes if r is not None]
