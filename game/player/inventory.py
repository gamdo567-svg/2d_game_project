"""인벤토리 (2026-12-03 사용자 요청: Tab 으로 여는 인벤토리, 마법은 룬으로 검에 장착).

- 가방은 INVENTORY_BAG_COLS × INVENTORY_BAG_ROWS 칸이고, **아이템마다 차지하는 칸이 다르다** (같은 날 사용자 요청:
  타르코프처럼). 룬은 2×2, 검은 1×4 (INVENTORY_ITEM_SIZE). 아이템은 왼쪽 위 칸(기준 칸)으로 놓이고 붙은 칸을 모두
  차지하며, 다른 아이템과 겹치거나 가방 밖으로 나가게 놓을 수 없다. 돌리기는 없다 (사용자 결정).
- 장비: 검 칸 하나(WEAPON)와 검의 룬 칸 3개(RUNE). 룬 칸에는 룬만, 검 칸에는 검만 들어간다.
  검 칸은 비울 수 없다 (검끼리 바꿔 끼우기만, 맨손 공격 그림이 없어서).
- 장비 칸의 아이템을 가방의 아이템 하나 위에 놓으면 서로 바뀐다 (그 자리에 들어갈 수 있을 때). 가방 안끼리는 바꾸지 않는다.
- 룬 칸에 끼운 마법 룬들이 E 로 검에 입힐 마법을 정한다 (magic): 하나면 그 속성, RUNE_COMBOS 짝이면 섞인 마법
  (불 + 어둠 = 다크플레임). 짝이 없는 마법 룬끼리는 함께 끼울 수 없다 (2026-12-04 사용자 결정, move 가 막음).
- 능력 룬(체력·공격·패링)은 룬 칸에 끼워 둔 동안 늘 효과 (stat_scale), 같은 룬 여러 개는 겹치지 않음 (2026-12-04).

가방 칸 좌표는 (가로 칸, 세로 칸)이고 (0, 0)이 창의 왼쪽 위 칸이다 (UI 칸이라 맵 칸 좌표와 다르다).
pico2d 를 쓰지 않는 순수 로직이다.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Union

from game import config

BAG = "bag"
RUNE = "rune"
WEAPON = "weapon"
Cell = tuple[int, int]  # 가방 칸 (가로, 세로), (0, 0) = 왼쪽 위
Location = tuple  # (BAG, (가로, 세로)) 기준 칸 / (RUNE, 번호) / (WEAPON, 0)


@dataclass(frozen=True)
class Rune:
    """검에 끼우는 룬. kind 는 config.RUNE_KINDS 중 하나.

    마법 룬(config.SWORD_ELEMENTS: 불·전기·어둠)은 그 칸을 고르고 E 로 검에 입힌다.
    능력 룬(config.STAT_RUNES: 체력·공격·패링, 2026-12-04)은 룬 칸에 끼워 둔 동안 늘 효과가 있다."""
    kind: str
    category = "rune"

    @property
    def is_magic(self) -> bool:
        return self.kind in config.SWORD_ELEMENTS

    @property
    def name(self) -> str:
        if self.is_magic:
            return f"{config.SWORD_ELEMENT_NAMES[self.kind]}의 룬"
        return config.STAT_RUNES[self.kind]["name"]

    @property
    def size(self) -> tuple[int, int]:
        return config.INVENTORY_ITEM_SIZE[self.category]


@dataclass(frozen=True)
class Sword:
    """검. weapon 은 config.SWORD_TYPES 의 이름 (그림 assets/images/player/weapons/<weapon>.png)."""
    weapon: str
    category = "sword"

    @property
    def name(self) -> str:
        return config.SWORD_TYPES[self.weapon]["name"]

    @property
    def damage_scale(self) -> float:
        return config.SWORD_TYPES[self.weapon]["damage"]

    @property
    def size(self) -> tuple[int, int]:
        return config.INVENTORY_ITEM_SIZE[self.category]


@dataclass
class Potion:
    """회복 포션 (2026-12-04). kind 는 config.POTIONS 의 이름, count 는 한 칸에 쌓인 수 (POTION_STACK 까지)."""
    kind: str
    count: int = 1
    category = "potion"

    @property
    def name(self) -> str:
        return config.POTIONS[self.kind]["name"]

    @property
    def size(self) -> tuple[int, int]:
        return config.INVENTORY_ITEM_SIZE[self.category]


Item = Union[Rune, Sword, Potion]


class Inventory:
    def __init__(self, cols: int = config.INVENTORY_BAG_COLS, rows: int = config.INVENTORY_BAG_ROWS,
                 rune_slots: int = config.INVENTORY_RUNE_SLOTS) -> None:
        self.cols, self.rows = cols, rows
        self.bag: dict[Cell, Item] = {}  # 기준 칸(왼쪽 위) -> 아이템
        self.runes: list[Rune | None] = [None] * rune_slots
        self.weapon: Sword | None = None

    @classmethod
    def starting(cls) -> Inventory:
        """처음 가진 것: 낡은 검을 들고, 불·전기·어둠 룬을 룬 칸 1·2·3 에 끼우고, 다른 검들은 가방에."""
        inv = cls()
        inv.weapon = Sword(config.PLAYER_WEAPON)
        for i, element in enumerate(config.INVENTORY_START_RUNES[:len(inv.runes)]):
            inv.runes[i] = Rune(element)
        for weapon in config.INVENTORY_START_SWORDS:
            inv.add(Sword(weapon))
        for kind in config.INVENTORY_START_BAG_RUNES:
            inv.add(Rune(kind))
        for kind, count in config.INVENTORY_START_POTIONS:
            for _ in range(count):
                inv.add(Potion(kind))
        return inv

    # ----- 칸 -----
    @staticmethod
    def cells(anchor: Cell, item: Item) -> list[Cell]:
        """기준 칸에 놓인 아이템이 차지하는 칸들."""
        (c, r), (w, h) = anchor, item.size
        return [(c + dx, r + dy) for dy in range(h) for dx in range(w)]

    def item_at(self, cell: Cell) -> tuple[Cell, Item] | None:
        """그 칸을 차지한 아이템 (기준 칸, 아이템). 비었으면 None."""
        for anchor, item in self.bag.items():
            if cell in self.cells(anchor, item):
                return anchor, item
        return None

    def _blocking(self, item: Item, anchor: Cell, ignore: Cell | None = None) -> list[Cell] | None:
        """그 자리에 놓으면 겹치는 아이템들의 기준 칸. 가방 밖으로 나가면 None."""
        c, r = anchor
        w, h = item.size
        if c < 0 or r < 0 or c + w > self.cols or r + h > self.rows:
            return None
        area = set(self.cells(anchor, item))
        return [a for a, other in self.bag.items() if a != ignore and area & set(self.cells(a, other))]

    def fits(self, item: Item, anchor: Cell, ignore: Cell | None = None) -> bool:
        """그 기준 칸에 놓을 수 있는지 (가방 안, 다른 아이템과 겹치지 않음). ignore 칸의 아이템은 없다고 본다."""
        return self._blocking(item, anchor, ignore) == []

    # ----- 칸 이름(Location) -----
    def valid(self, loc: Location) -> bool:
        kind, index = loc
        if kind == BAG:
            return index in self.bag
        if kind == RUNE:
            return isinstance(index, int) and 0 <= index < len(self.runes)
        return kind == WEAPON and index == 0

    def get(self, loc: Location) -> Item | None:
        kind, index = loc
        if kind == BAG:
            return self.bag.get(index)
        if kind == RUNE:
            return self.runes[index] if self.valid(loc) else None
        return self.weapon if kind == WEAPON else None

    @staticmethod
    def accepts(loc: Location, item: Item | None) -> bool:
        """그 장비 칸에 item 을 둘 수 있는지 (None = 비우기). 룬 칸은 룬만, 검 칸은 검만이고 비울 수 없다."""
        kind = loc[0]
        if kind == RUNE:
            return item is None or isinstance(item, Rune)
        if kind == WEAPON:
            return isinstance(item, Sword)
        return kind == BAG

    def _set(self, loc: Location, item: Item | None) -> None:
        kind, index = loc
        if kind == BAG:
            if item is None:
                self.bag.pop(index, None)
            else:
                self.bag[index] = item
        elif kind == RUNE:
            self.runes[index] = item
        else:
            self.weapon = item

    # ----- 옮기기 -----
    def move(self, src: Location, dst: Location) -> bool:
        """_move 를 하고, 룬 칸의 마법 룬이 섞을 수 없는 조합이 되면 되돌린다 (2026-12-04)."""
        before = (dict(self.bag), list(self.runes), self.weapon)
        if not self._move(src, dst):
            return False
        if not self.magic_allowed():
            self.bag, self.runes, self.weapon = before
            return False
        return True

    def magic_allowed(self) -> bool:
        """룬 칸의 마법 룬 조합이 되는지: 없음·하나, 또는 RUNE_COMBOS 의 짝 (같은 마법 룬 두 개는 안 됨)."""
        equipped = self.equipped_elements()
        kinds = frozenset(equipped)
        if len(equipped) != len(kinds):
            return False
        return len(kinds) <= 1 or kinds in config.RUNE_COMBOS

    def magic(self) -> str | None:
        """E 로 입힐 마법: 끼운 마법 룬 하나면 그 속성, 짝이면 섞인 마법, 없으면 None."""
        kinds = frozenset(self.equipped_elements())
        if not kinds:
            return None
        if len(kinds) == 1:
            return next(iter(kinds))
        return config.RUNE_COMBOS.get(kinds)

    def _move(self, src: Location, dst: Location) -> bool:
        """src 의 아이템을 dst 로 옮긴다. 가방이면 dst 는 놓을 기준 칸. 옮겼으면 True.

        - 가방 빈자리: 그대로 놓음 (가방 안에서 옮길 때는 자기 자리와 겹쳐도 됨).
        - 장비 칸 → 가방의 아이템 하나 위: 그 아이템이 장비 칸에 맞고, 빼낸 자리에 이 아이템이 들어가면 서로 바뀜.
        - 장비 칸: 비었으면 넣고, 차 있으면 서로 바뀜 (가방에서 왔으면 빼낸 자리에 들어갈 때만).
        """
        item = self.get(src)
        if item is None or src == dst:
            return False
        if dst[0] == BAG:
            return self._move_to_bag(src, item, dst[1])
        if not self.accepts(dst, item):
            return False
        other = self.get(dst)
        if not self.accepts(src, other):
            return False
        if src[0] == BAG and other is not None:
            del self.bag[src[1]]
            if not self.fits(other, src[1]):
                self.bag[src[1]] = item
                return False
        self._set(src, other)
        self._set(dst, item)
        return True

    def _move_to_bag(self, src: Location, item: Item, anchor: Cell) -> bool:
        blocking = self._blocking(item, anchor, ignore=src[1] if src[0] == BAG else None)
        if blocking is None:
            return False
        if not blocking:
            if not self.accepts(src, None):
                return False  # 검 칸은 비울 수 없음
            self._set(src, None)
            self.bag[anchor] = item
            return True
        if len(blocking) == 1 and self._stack(item, self.bag[blocking[0]], src):
            return True
        if src[0] == BAG or len(blocking) != 1:
            return False  # 가방 안끼리는 바꾸지 않음
        other_anchor = blocking[0]
        other = self.bag[other_anchor]
        if not self.accepts(src, other):
            return False
        del self.bag[other_anchor]
        if not self.fits(item, anchor):
            self.bag[other_anchor] = other
            return False
        self.bag[anchor] = item
        self._set(src, other)
        return True

    def _stack(self, item: Item, other: Item, src: Location) -> bool:
        """같은 포션 위에 놓으면 쌓는다 (넘치는 만큼은 원래 자리에 남음). 쌓았으면 True."""
        if not (isinstance(item, Potion) and isinstance(other, Potion) and other.kind == item.kind
                and other is not item and other.count < config.POTION_STACK):
            return False
        moved = min(item.count, config.POTION_STACK - other.count)
        other.count += moved
        item.count -= moved
        if item.count == 0:
            self._set(src, None)
        return True

    def take_potion(self, kind: str) -> bool:
        """그 포션 하나를 꺼내 쓴다 (마지막 하나면 칸이 빔). 없으면 False."""
        for anchor, item in list(self.bag.items()):
            if isinstance(item, Potion) and item.kind == kind:
                item.count -= 1
                if item.count <= 0:
                    del self.bag[anchor]
                return True
        return False

    def add(self, item: Item) -> Location | None:
        """가방에서 들어갈 첫 자리(위 줄부터, 왼쪽부터)에 넣는다. 자리가 없으면 None.
        포션은 같은 포션이 덜 찬 칸이 있으면 거기에 쌓는다 (POTION_STACK 까지)."""
        if isinstance(item, Potion):
            for anchor, other in self.bag.items():
                if isinstance(other, Potion) and other.kind == item.kind and other.count < config.POTION_STACK:
                    moved = min(item.count, config.POTION_STACK - other.count)
                    other.count += moved
                    item.count -= moved
                    if item.count == 0:
                        return BAG, anchor
        for r in range(self.rows):
            for c in range(self.cols):
                if self.fits(item, (c, r)):
                    self.bag[(c, r)] = item
                    return BAG, (c, r)
        return None

    def equipped_elements(self) -> list[str]:
        """룬 칸에 끼운 마법 룬의 속성."""
        return [r.kind for r in self.runes if r is not None and r.is_magic]

    def stat_scale(self, kind: str) -> float:
        """능력 룬 배율: 룬 칸에 끼웠으면 STAT_RUNES 배율, 아니면 1 (여러 개 끼워도 겹치지 않음)."""
        if any(r is not None and r.kind == kind for r in self.runes):
            return config.STAT_RUNES[kind]["scale"]
        return 1.0
