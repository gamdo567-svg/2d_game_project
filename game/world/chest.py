"""상자 (2026-12-04 사용자 결정: 옆에 서서 G 로 열면 회복 포션·룬 같은 것이 튀어나와 가방에 자동으로 들어감).

- 나무 상자(wood): 포션 위주. 철 상자(iron): 룬 또는 검 하나는 꼭 + 포션.
- 내용물은 처음 열 때 config.CHEST_LOOT 표로 무작위로 정한다. 가방에 자리가 없어 못 넣은 것은 상자에 남고, 다시 G 로 꺼낼 수 있다.
- 상자 칸은 지나갈 수 없다 (맵을 읽을 때 벽으로 넣음).
pico2d 를 쓰지 않는 순수 로직이다.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from game import config
from game.player.inventory import Inventory, Item, Potion, Rune, Sword

WOOD = "wood"
IRON = "iron"


@dataclass
class Chest:
    col: int
    row: int
    kind: str  # WOOD / IRON
    opened: bool = False
    age: float = -1.0  # 연 뒤 지난 시간 (안 열었으면 음수)
    contents: list[Item] = field(default_factory=list)  # 가방에 못 넣고 남은 것

    @property
    def has_loot(self) -> bool:
        """아직 꺼낼 것이 있는지 (안 연 상자 포함)."""
        return not self.opened or bool(self.contents)

    def update(self, dt: float) -> None:
        if self.opened:
            self.age += dt

    def open(self, inventory: Inventory, rng: random.Random) -> list[Item]:
        """열어서 가방에 넣는다 (처음이면 내용물을 정함). 가방에 들어간 아이템들을 돌려준다 (그림·이름 표시용)."""
        if not self.opened:
            self.opened = True
            self.age = 0.0
            self.contents = roll_loot(self.kind, rng)
        taken, left = [], []
        for item in self.contents:
            shown = _copy(item)  # 가방에서 쌓이면 개수가 바뀌므로 보여 줄 것은 따로
            if inventory.add(item) is not None:
                taken.append(shown)
            else:
                left.append(item)
        self.contents = left
        return taken


def roll_loot(kind: str, rng: random.Random) -> list[Item]:
    spec = config.CHEST_LOOT[kind]
    items: list[Item] = []
    if spec["guaranteed"]:
        items.append(_make(_pick(spec["guaranteed"], rng), rng))
    for _ in range(rng.randint(*spec["rolls"])):
        items.append(_make(_pick(spec["table"], rng), rng))
    return _merge(items)


def _pick(table: list, rng: random.Random) -> tuple:
    total = sum(entry[0] for entry in table)
    x = rng.uniform(0, total)
    for entry in table:
        x -= entry[0]
        if x <= 0:
            return entry
    return table[-1]


def _make(entry: tuple, rng: random.Random) -> Item:
    _, category, name, lo, hi = entry
    if category == "potion":
        return Potion(name, rng.randint(lo, hi))
    if category == "rune":
        return Rune(name or rng.choice(config.RUNE_KINDS))
    return Sword(name or rng.choice(config.CHEST_SWORDS))


def _merge(items: list[Item]) -> list[Item]:
    """같은 포션은 한 묶음으로 (쌓이는 수까지)."""
    out: list[Item] = []
    for item in items:
        same = next((o for o in out if isinstance(item, Potion) and isinstance(o, Potion) and o.kind == item.kind
                     and o.count + item.count <= config.POTION_STACK), None)
        if same is not None:
            same.count += item.count
        else:
            out.append(item)
    return out


def _copy(item: Item) -> Item:
    return Potion(item.kind, item.count) if isinstance(item, Potion) else item
