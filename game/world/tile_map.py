"""칸 맵 데이터: 칸마다 벽인지 바닥인지, 주인공 시작 칸.

글자 맵 파일 형식 (assets/maps/*.txt, D-023):
    - 한 줄 = 한 행, 한 글자 = 한 칸. 모든 줄의 길이가 같아야 한다.
    - `#` 벽, `.` 바닥, `P` 주인공 시작 칸(바닥), `D` 연습용 허수아비(바닥 위에 놓임),
      `G` 골렘(그 칸이 골렘의 발 칸(몸 1×2 의 아래 칸), 그 위 칸은 바닥이어야 함),
      `S` 균열 거미(몸 3×3 의 왼쪽 아래 칸, 2026-11-21), `H` 무너진 방패병(골렘처럼 몸 1×2 의 발 칸, 2026-11-21).
      `^` 가시 함정, `A` 도끼 함정의 축 칸 (2026-11-29, 바닥이라 지나갈 수 있음). 빈 줄은 무시한다.
      함정 2차 (2026-11-30): `L` 화살 구멍·`F` 불길 분출구·`K` 바위 구멍(벽 칸), `O` 압력판(바닥),
      `T` 테슬라 코일·`=` 코일 레일 (지나갈 수 없음, 코일 두 대가 마주 보고 레일을 따라 왕복).
      스테이지 방 (2026-11-30): `<` 이전 방으로 가는 문, `>` 다음 방으로 가는 문 (바닥 칸, 보통 바깥 벽 줄에 냄).
    - 막는 소품 (2026-11-19, 지하 미궁 꾸미기): `B` 통, `C` 상자 더미, `I` 부서진 기둥. 벽처럼 지나갈 수 없고,
      그림은 맵 바탕 그림에 바닥 위로 그려진다 (assets/concepts/pixellab/labyrinth/build_map_bg.py).
    - 파일의 **맨 위 줄이 가장 위쪽 행**이다. 게임의 칸 좌표는 (0, 0) 이 왼쪽 아래이므로
      맨 아래 줄이 row 0 이 된다.

게임 로직 모듈이라 pico2d 를 import 하지 않는다.
"""
from __future__ import annotations

from pathlib import Path

WALL = "#"
FLOOR = "."
PLAYER_START = "P"
DUMMY = "D"
GOLEM = "G"
SPIDER = "S"
SENTINEL = "H"
SPIKE = "^"
AXE = "A"
MINER = "M"
# 함정 2차 (2026-11-30): 화살 구멍·불길 분출구·바위 구멍은 벽 칸, 전기 기둥은 지나갈 수 없음, 압력판은 바닥
ARROW_SLIT = "L"
FLAME_VENT = "F"
BOULDER_HOLE = "K"
TESLA = "T"
RAIL = "="  # 테슬라 코일 레일 (2026-11-30): 지나갈 수 없는 홈, 코일이 그 위를 오감
PLATE = "O"
# 스테이지 방 문 (2026-11-30): 바닥 칸. 밟으면 이전 방(<)·다음 방(>)으로 넘어간다 (game/scenes/stage.py)
BACK_DOOR = "<"
NEXT_DOOR = ">"
TRAP_WALLS = {ARROW_SLIT: "arrow_slits", FLAME_VENT: "flame_vents", BOULDER_HOLE: "boulder_holes", TESLA: "teslas",
              RAIL: "rails"}
PROPS = {"B": "barrel", "C": "crates", "I": "pillar"}  # 막는 소품 글자 → 그림 이름
CHESTS = {"w": "wood", "x": "iron"}  # 상자 (2026-12-04): 나무·철, 지나갈 수 없음
# 함정 3차 (2026-12-04): 바닥 칸. 내려찍는 천장 블록·돌아다니는 톱날(홈의 한 칸)·무너지는 바닥
FLOOR_TRAPS = {"X": "crushers", "Z": "saws", "V": "crumbles"}
KNOWN_TILES = {WALL, FLOOR, PLAYER_START, DUMMY, GOLEM, SPIDER, SENTINEL, SPIKE, AXE, MINER, PLATE, BACK_DOOR, NEXT_DOOR} | set(TRAP_WALLS) | set(PROPS) | set(CHESTS) | set(FLOOR_TRAPS)


class TileMap:
    def __init__(self, cols: int, rows: int, walls: set[tuple[int, int]],
                 player_start: tuple[int, int] | None = None,
                 dummies: list[tuple[int, int]] | None = None,
                 golems: list[tuple[int, int]] | None = None,
                 props: list[tuple[int, int, str]] | None = None,
                 spiders: list[tuple[int, int]] | None = None,
                 sentinels: list[tuple[int, int]] | None = None,
                 spikes: list[tuple[int, int]] | None = None,
                 axes: list[tuple[int, int]] | None = None,
                 miners: list[tuple[int, int]] | None = None,
                 trap_walls: dict[str, list[tuple[int, int]]] | None = None,
                 plates: list[tuple[int, int]] | None = None,
                 doors: dict[str, list[tuple[int, int]]] | None = None,
                 chests: list[tuple[int, int, str]] | None = None,
                 floor_traps: dict[str, list[tuple[int, int]]] | None = None) -> None:
        if cols <= 0 or rows <= 0:
            raise ValueError("맵 크기는 1 이상이어야 합니다.")
        self.cols = cols
        self.rows = rows
        self.walls = frozenset(walls)
        self.player_start = player_start
        self.dummies = list(dummies or [])  # 허수아비를 놓을 칸
        self.golems = list(golems or [])  # 골렘의 발 칸 (몸 1×2 의 아래 칸)
        self.spiders = list(spiders or [])  # 균열 거미의 왼쪽 아래 칸 (몸 3×3)
        self.sentinels = list(sentinels or [])  # 무너진 방패병의 발 칸 (몸 1×2 의 아래 칸)
        self.spikes = list(spikes or [])  # 가시 함정 칸
        self.axes = list(axes or [])  # 도끼 함정 축 칸
        self.miners = list(miners or [])  # 녹슨 곡괭이꾼 칸 (몸 1×1)
        trap_walls = trap_walls or {}
        self.arrow_slits = list(trap_walls.get("arrow_slits", []))  # 화살 발사 벽 (벽 칸)
        self.flame_vents = list(trap_walls.get("flame_vents", []))  # 불길 분출구 (벽 칸)
        self.boulder_holes = list(trap_walls.get("boulder_holes", []))  # 바위 구멍 (벽 칸)
        self.teslas = list(trap_walls.get("teslas", []))  # 테슬라 코일 시작 칸 (레일의 한 칸, 지나갈 수 없음)
        self.rails = list(trap_walls.get("rails", []))  # 코일 레일 (지나갈 수 없음)
        self.plates = list(plates or [])  # 압력판 (바닥 칸)
        doors = doors or {}
        self.back_doors = list(doors.get(BACK_DOOR, []))  # 이전 방으로 가는 문 (바닥 칸)
        self.next_doors = list(doors.get(NEXT_DOOR, []))  # 다음 방으로 가는 문 (바닥 칸)
        self.props = list(props or [])  # 막는 소품 (칸, 칸, 그림 이름). 그 칸은 walls 에도 들어 있다
        self.chests = list(chests or [])  # 상자 (칸, 칸, 종류). 그 칸은 walls 에도 들어 있다
        floor_traps = floor_traps or {}
        self.crushers = list(floor_traps.get("crushers", []))  # 내려찍는 천장 블록 (바닥 칸)
        self.saws = list(floor_traps.get("saws", []))  # 톱날 (홈의 한 칸, 바닥)
        self.crumbles = list(floor_traps.get("crumbles", []))  # 무너지는 바닥 (바닥 칸)

    @classmethod
    def from_text(cls, text: str) -> TileMap:
        """글자 맵을 읽는다. 맨 위 줄이 가장 위쪽 행(row = rows - 1)."""
        lines = [line.rstrip("\r") for line in text.splitlines() if line.strip()]
        if not lines:
            raise ValueError("맵이 비어 있습니다.")
        cols = len(lines[0])
        if any(len(line) != cols for line in lines):
            raise ValueError("맵의 모든 줄은 길이가 같아야 합니다.")
        rows = len(lines)
        walls: set[tuple[int, int]] = set()
        dummies: list[tuple[int, int]] = []
        golems: list[tuple[int, int]] = []
        spiders: list[tuple[int, int]] = []
        sentinels: list[tuple[int, int]] = []
        spikes: list[tuple[int, int]] = []
        axes: list[tuple[int, int]] = []
        miners: list[tuple[int, int]] = []
        trap_walls: dict[str, list[tuple[int, int]]] = {name: [] for name in TRAP_WALLS.values()}
        plates: list[tuple[int, int]] = []
        doors: dict[str, list[tuple[int, int]]] = {BACK_DOOR: [], NEXT_DOOR: []}
        props: list[tuple[int, int, str]] = []
        chests: list[tuple[int, int, str]] = []
        floor_traps: dict[str, list[tuple[int, int]]] = {name: [] for name in FLOOR_TRAPS.values()}
        start = None
        for i, line in enumerate(lines):
            row = rows - 1 - i
            for col, ch in enumerate(line):
                if ch not in KNOWN_TILES:
                    raise ValueError(f"알 수 없는 칸 글자 {ch!r} (줄 {i + 1}, 칸 {col + 1})")
                if ch == WALL:
                    walls.add((col, row))
                elif ch in CHESTS:
                    walls.add((col, row))  # 상자는 지나갈 수 없다
                    chests.append((col, row, CHESTS[ch]))
                elif ch in PROPS:
                    walls.add((col, row))  # 소품은 지나갈 수 없다
                    props.append((col, row, PROPS[ch]))
                elif ch == PLAYER_START:
                    if start is not None:
                        raise ValueError("주인공 시작 칸(P)이 둘 이상입니다.")
                    start = (col, row)
                elif ch == DUMMY:
                    dummies.append((col, row))
                elif ch == GOLEM:
                    golems.append((col, row))
                elif ch == SPIDER:
                    spiders.append((col, row))
                elif ch == SENTINEL:
                    sentinels.append((col, row))
                elif ch == SPIKE:
                    spikes.append((col, row))
                elif ch == AXE:
                    axes.append((col, row))
                elif ch == MINER:
                    miners.append((col, row))
                elif ch in TRAP_WALLS:
                    walls.add((col, row))  # 함정 구멍·기둥은 지나갈 수 없다
                    trap_walls[TRAP_WALLS[ch]].append((col, row))
                elif ch == PLATE:
                    plates.append((col, row))
                elif ch in FLOOR_TRAPS:
                    floor_traps[FLOOR_TRAPS[ch]].append((col, row))
                elif ch in doors:
                    doors[ch].append((col, row))
        return cls(cols, rows, walls, start, dummies, golems, props, spiders, sentinels, spikes, axes, miners,
                   trap_walls, plates, doors, chests, floor_traps)

    @classmethod
    def load(cls, path: str | Path) -> TileMap:
        return cls.from_text(Path(path).read_text(encoding="utf-8"))

    def in_bounds(self, col: int, row: int) -> bool:
        return 0 <= col < self.cols and 0 <= row < self.rows

    def is_wall(self, col: int, row: int) -> bool:
        """벽 칸인지. 맵 밖은 벽으로 본다."""
        return not self.in_bounds(col, row) or (col, row) in self.walls
