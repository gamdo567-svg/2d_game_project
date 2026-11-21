"""거미줄 (2026-11-21 균열 거미, 사용자 승인. 수치는 config 의 SPIDER_WEB_* 임시값).

- WebPatch: 바닥에 남은 거미줄 칸들. 그 위를 걷는 주인공은 느려진다 (겹쳐도 한 번만). SPIDER_WEB_TIME 뒤 사라짐.
    종류("wide" 넓은 거미줄 / "line" 일자 거미줄이 날아간 자리)마다 SPIDER_WEB_MAX 개까지, 넘으면 가장 오래된 것이 사라짐.
- WebShot: 일자 거미줄. 칸 단위로 곧게 날아가며 벽에서 멈추고, 주인공 칸에 닿으면 묶는다 (회피 무적이면 통과).
    날아간 칸들은 끝나면 "line" 바닥 거미줄로 남는다.
- Snare: 주인공의 거미줄 상태 (느려짐·묶임). 회피하면 묶임이 바로 풀린다.

pico2d 를 쓰지 않는 순수 로직이다. 좌표는 칸.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from game import config

Tile = tuple[int, int]


@dataclass
class WebPatch:
    tiles: frozenset[Tile]
    kind: str  # "wide" / "line"
    left: float = config.SPIDER_WEB_TIME
    age: float = 0.0

    @property
    def opacity(self) -> float:
        """끝 1초 동안 옅어진다."""
        return max(0.0, min(1.0, self.left))

    @property
    def spread(self) -> float:
        """넓은 거미줄이 떨어져 퍼지는 정도 0 → 1 (처음 SPIDER_WEB_LOB spread 초, 빠르게 벌어졌다 살짝 되돌아옴)."""
        t = min(1.0, self.age / config.SPIDER_WEB_LOB["spread"])
        return min(1.08, 0.28 + 0.8 * (1 - (1 - t) ** 3)) if t < 1.0 else 1.0  # 날아온 그물 크기에서 확 퍼짐


@dataclass
class WebLob:
    """날아가는 넓은 거미줄 덩어리: 입(start, 칸 좌표 실수)에서 깔 자리 가운데로 포물선. 다 날아가면 바닥 거미줄이 됨."""
    start: tuple[float, float]
    tiles: frozenset[Tile]
    age: float = 0.0
    mouth_offset: tuple[float, float] = (0.0, 0.0)  # 입 자리 - 뱉은 바닥 자리 (원본 픽셀). 날아가며 0 으로 줄어듦

    @property
    def end(self) -> tuple[float, float]:
        cols = [c for c, _ in self.tiles]
        rows = [r for _, r in self.tiles]
        return (min(cols) + max(cols) + 1) / 2, (min(rows) + max(rows) + 1) / 2

    @property
    def progress(self) -> float:
        return min(1.0, self.age / config.SPIDER_WEB_LOB["time"])

    @property
    def position(self) -> tuple[float, float, float]:
        """(칸 x, 칸 y, 높이(칸)) — 바닥 위 포물선."""
        t = self.progress
        (sx, sy), (ex, ey) = self.start, self.end
        return sx + (ex - sx) * t, sy + (ey - sy) * t, 4 * t * (1 - t) * config.SPIDER_WEB_LOB["arc"]


@dataclass
class WebShot:
    start: Tile  # 처음 칸 (거미 바로 앞)
    direction: Tile
    range: int
    traveled: float = 0.0  # 처음 칸에서 날아간 칸 수 (실수)
    trail: list[Tile] = field(default_factory=list)
    done: bool = False
    hit: bool = False  # 주인공을 맞혔음
    # 입 자리 - 쏘기 시작한 바닥 자리 (원본 픽셀, 화면 기준). 그물이 거미 입 높이에서 곧게 날아가게 그릴 때 더함
    mouth_offset: tuple[float, float] = (0.0, 0.0)

    @property
    def tile(self) -> Tile:
        """머리가 있는 칸."""
        k = int(self.traveled)
        return self.start[0] + self.direction[0] * k, self.start[1] + self.direction[1] * k

    @property
    def head(self) -> tuple[float, float]:
        """그리기용 머리 위치 (칸 좌표, 칸 왼쪽 아래 기준 실수)."""
        return self.start[0] + self.direction[0] * self.traveled, self.start[1] + self.direction[1] * self.traveled


class WebField:
    """맵 위의 바닥 거미줄과 날아가는 일자 거미줄."""

    def __init__(self) -> None:
        self.patches: list[WebPatch] = []
        self.shots: list[WebShot] = []
        self.lobs: list[WebLob] = []

    def add_patch(self, tiles: frozenset[Tile], kind: str) -> None:
        if not tiles:
            return
        self.patches.append(WebPatch(tiles, kind))
        same = [p for p in self.patches if p.kind == kind]
        for old in same[:max(0, len(same) - config.SPIDER_WEB_MAX[kind])]:
            self.patches.remove(old)

    def shoot(self, start: Tile, direction: Tile, reach: int, mouth_offset: tuple[float, float] = (0.0, 0.0)) -> None:
        """start 칸(거미 바로 앞)에서 direction 으로 reach 칸까지 날아가는 일자 거미줄."""
        self.shots.append(WebShot(start, direction, reach, mouth_offset=mouth_offset))

    def lob(self, start: tuple[float, float], tiles: frozenset[Tile],
            mouth_offset: tuple[float, float] = (0.0, 0.0)) -> None:
        """넓은 거미줄 그물을 던진다 (날아가는 동안은 아직 바닥에 없음)."""
        if tiles:
            self.lobs.append(WebLob(start, tiles, mouth_offset=mouth_offset))

    def covers(self, tile: Tile) -> bool:
        return any(tile in p.tiles for p in self.patches)

    def update(self, dt: float, is_wall: Callable[[int, int], bool], player_tile: Tile,
               player_hittable: bool) -> bool:
        """시간을 흘린다. 일자 거미줄이 이번 프레임에 주인공을 맞혔으면 True (장면이 묶는다)."""
        for patch in self.patches:
            patch.left -= dt
            patch.age += dt
        self.patches = [p for p in self.patches if p.left > 0.0]
        for lob in self.lobs:
            lob.age += dt
        for lob in [b for b in self.lobs if b.progress >= 1.0]:
            self.add_patch(lob.tiles, "wide")  # 떨어진 자리에서 확 퍼짐
        self.lobs = [b for b in self.lobs if b.progress < 1.0]
        hit = False
        for shot in self.shots:
            if self._advance(shot, dt * config.SPIDER_WEB_LINE["speed"], is_wall, player_tile, player_hittable):
                hit = True
        for shot in [s for s in self.shots if s.done]:
            self.add_patch(frozenset(shot.trail), "line")
        self.shots = [s for s in self.shots if not s.done]
        return hit

    @staticmethod
    def _advance(shot: WebShot, distance: float, is_wall, player_tile: Tile, player_hittable: bool) -> bool:
        """머리를 distance 칸만큼 옮긴다. 새로 들어선 칸마다 벽·주인공을 본다. 주인공을 맞혔으면 True."""
        if not shot.trail and not WebField._enter(shot, is_wall, player_tile, player_hittable):
            return shot.hit
        target = min(shot.traveled + distance, float(shot.range))
        while not shot.done and int(target) > int(shot.traveled):
            shot.traveled = float(int(shot.traveled) + 1)
            if shot.traveled >= shot.range:
                shot.done = True
                break
            if not WebField._enter(shot, is_wall, player_tile, player_hittable):
                return shot.hit
        if not shot.done:
            shot.traveled = target
        return False

    @staticmethod
    def _enter(shot: WebShot, is_wall, player_tile: Tile, player_hittable: bool) -> bool:
        """머리가 새 칸에 들어섰다: 벽이면 멈추고, 주인공이면 맞히고 멈춘다. 계속 날아가면 True."""
        tile = shot.tile
        if is_wall(*tile):
            shot.done = True
            return False
        shot.trail.append(tile)
        if player_hittable and tile == player_tile:
            shot.done = True
            shot.hit = True
            return False
        return True


class Snare:
    """주인공의 거미줄 상태. slowed 는 장면이 매 프레임 (지금 칸이 거미줄 위인지) 정한다."""

    def __init__(self) -> None:
        self.slowed = False
        self.root_left = 0.0

    @property
    def rooted(self) -> bool:
        return self.root_left > 0.0

    @property
    def speed_scale(self) -> float:
        return config.SPIDER_WEB_SLOW if self.slowed else 1.0

    def root(self) -> None:
        self.root_left = config.SPIDER_WEB_ROOT_TIME

    def clear(self) -> None:
        """회피하면 묶임이 바로 풀린다."""
        self.root_left = 0.0

    def update(self, dt: float) -> None:
        self.root_left = max(0.0, self.root_left - dt)
