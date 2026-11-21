"""균열 거미의 다리 8개 (A안, 2026-11-21 사용자 결정): 몸통은 그림, 다리는 게임이 계산해 그린다.

- 다리마다 뿌리(몸 둘레)·무릎·발끝 세 점. 발끝은 바닥(높이 0)에 붙어 있고, 몸이 움직여 발끝이 쉴 자리에서
  SPIDER_LEG_STEP_DISTANCE 보다 멀어지면 그 발을 옮긴다 (SPIDER_LEG_STEP_TIME 동안 들었다 내림).
  다리는 두 무리(왼쪽 1·3 + 오른쪽 2·4 / 그 반대)로 나뉘어, 한 무리가 옮기는 동안 다른 무리는 디딘다 (거미 걸음).
- 무릎은 두 마디 길이로 푼다 (2마디 IK, 무릎은 위로 굽음). 발끝이 바닥에 붙어 있어 미끄러지지 않는다.
- 자세(LegPose): 몸 높이, 공중 높이(도약), 다리 오므리기(공중·위장·죽음), 벌리기(기절), 든 다리(앞발 공격).

좌표는 원본 픽셀 단위 월드 좌표 (칸 × LOGICAL_TILE_SIZE, y 는 위쪽 +), 높이 z 는 화면 위쪽으로 더한다 (탑다운 3/4 시점).
pico2d 를 쓰지 않는 순수 로직이다. 그리기는 pixels() 가 낸 픽셀 줄을 spider.py 가 renderer 로 그린다.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from game import config

Vec3 = tuple[float, float, float]

# 깊이 줄임: 몸 둘레의 앞뒤(월드 y) 차이를 화면에서 이만큼만 보인다 (낮은 탑다운 시점이라 옆으로 뻗은 다리가
# 위로 솟아 보이지 않게). 바닥 칸 좌표는 그대로, 다리 모양에만 쓴다.
DEPTH = 0.55

# 다리 4쌍 (앞 → 뒤). 몸 기준 (앞으로, 옆으로) 원본 픽셀: 뿌리 자리, 발끝이 쉬는 자리, 마디 길이 (허벅지, 정강이), 굵기.
# 2026-11-21 사용자: 컨셉처럼 짧고 아주 굵은 다리 (자갈색 허벅지 + 회색 돌판 정강이 + 갈고리 발끝), 몸 3×3칸에 맞춘 크기.
# 첫 쌍(앞발)은 공격용이라 더 굵고 큰 갈고리.
LEG_ROOTS = ((15.0, 15.0), (6.0, 21.0), (-5.0, 21.0), (-14.0, 16.0))
LEG_RESTS = ((36.0, 32.0), (14.0, 47.0), (-13.0, 48.0), (-32.0, 39.0))
LEG_LENGTHS = ((21.0, 24.0), (22.0, 20.0), (22.0, 20.0), (21.0, 20.0))
LEG_WIDTHS = ((9, 9, 3), (8, 7, 2), (8, 7, 2), (8, 7, 2))  # (허벅지, 정강이 시작, 발끝)


@dataclass
class LegPose:
    height: float = config.SPIDER_BODY_HEIGHT  # 몸(뿌리)의 바닥에서 높이
    air: float = 0.0  # 도약: 몸과 다리 전체가 떠오른 높이
    tuck: float = 0.0  # 0 = 평소, 1 = 발끝을 몸 밑으로 다 오므림 (공중·위장·죽음)
    spread: float = 1.0  # 발끝 자리 배율 (기절하면 벌어짐)
    # 든 다리: 다리 번호 → 몸 기준 발끝 자리 (앞으로, 옆으로(바깥 +), 높이). 앞발 공격 동작의 열쇠 자세 (spider.py)
    raised: dict[int, tuple[float, float, float]] = field(default_factory=dict)
    # carry 가 있으면 발끝이 바닥에 디디지 않고 몸에 붙어 함께 돈다 (0 = 쉬는 자리 그대로, 1 = 몸 쪽으로 다 오그림)
    carry: float | None = None
    flail: dict[int, float] = field(default_factory=dict)  # 다리마다 발끝을 몸 쪽(위)으로 더 당기는 만큼 (허우적·떨림)
    carry_blend: float = 1.0  # 0 = 디뎌 있던 자리 그대로 → 1 = 몸에 붙은 자리 (구르기 시작할 때 발이 튀지 않게)
    # 화면 안에서 돌림 (2026-11-21 옆을 볼 때 죽음: 몸 그림과 다리를 같은 중심·같은 각으로 돌려 등을 대고 넘어감, 반시계 +)
    spin: float = 0.0
    fade: float = 0.0  # 0~1: 다리 픽셀이 흩어지며 사라지는 정도 (몸이 옅어지는 것과 같은 시간표)


@dataclass
class Leg:
    index: int  # 0~7: 0~3 왼쪽(앞 → 뒤), 4~7 오른쪽
    foot: tuple[float, float] = (0.0, 0.0)  # 디딘 자리 (월드, 바닥)
    step_from: tuple[float, float] = (0.0, 0.0)
    step_to: tuple[float, float] = (0.0, 0.0)
    step_t: float = -1.0  # 0~1 옮기는 중, 음수면 디딤

    @property
    def side(self) -> int:
        return -1 if self.index < 4 else 1  # -1 왼쪽, +1 오른쪽 (몸이 바라보는 쪽 기준)

    @property
    def pair(self) -> int:
        return self.index % 4

    @property
    def group(self) -> int:
        """번갈아 걷는 무리 (0 / 1)."""
        return (self.pair + (0 if self.side < 0 else 1)) % 2

    @property
    def stepping(self) -> bool:
        return self.step_t >= 0.0


def local_to_world(cx: float, cy: float, facing: tuple[int, int], forward: float, lateral: float) -> tuple[float, float]:
    """몸 기준 (앞으로, 옆으로[오른쪽 +]) → 월드. 바라보는 쪽 F, 오른쪽 R = (F.y, -F.x)."""
    fx, fy = facing
    return cx + fx * forward + fy * lateral, cy + fy * forward - fx * lateral


def solve_knee(root: Vec3, foot: Vec3, thigh: float, shin: float, outward: tuple[float, float]) -> Vec3:
    """두 마디 IK: 뿌리·발끝을 지나는 세로 평면에서 무릎이 위로 굽은 자리."""
    dx, dy = foot[0] - root[0], foot[1] - root[1]
    d = math.hypot(dx, dy)
    ux, uy = (dx / d, dy / d) if d > 1e-6 else outward
    dz = foot[2] - root[2]
    reach = min(math.hypot(d, dz), thigh + shin - 1e-3)
    reach = max(reach, abs(thigh - shin) + 1e-3)
    base = math.atan2(dz, d)
    cos_a = (thigh * thigh + reach * reach - shin * shin) / (2 * thigh * reach)
    a = base + math.acos(max(-1.0, min(1.0, cos_a)))  # 위로 굽음
    ku, kz = thigh * math.cos(a), thigh * math.sin(a)
    return root[0] + ux * ku, root[1] + uy * ku, root[2] + kz


class SpiderLegs:
    def __init__(self) -> None:
        self.legs = [Leg(i) for i in range(8)]
        self._placed = False
        self.center = (0.0, 0.0)
        self.facing = (0, -1)
        self.pose = LegPose()
        self.step_time = config.SPIDER_LEG_STEP_TIME

    # ----- 자리 -----
    def _local(self, leg: Leg, table) -> tuple[float, float]:
        f, l = table[leg.pair]
        return f, l * leg.side

    def root(self, leg: Leg) -> Vec3:
        f, l = self._local(leg, LEG_ROOTS)
        x, y = local_to_world(*self.center, self.facing, f, l)
        return x, y, self.pose.height + self.pose.air

    def target(self, leg: Leg, lead: tuple[float, float] = (0.0, 0.0)) -> tuple[float, float]:
        """발끝이 쉴 자리 (바닥). 오므리면 뿌리 쪽으로, 벌리면 바깥으로. lead = 걷는 쪽으로 미리 내딛는 만큼."""
        rf, rl = self._local(leg, LEG_ROOTS)
        f, l = self._local(leg, LEG_RESTS)
        f, l = f * self.pose.spread, l * self.pose.spread
        t = self.pose.tuck
        f, l = f + (rf - f) * t * 0.8, l + (rl - l) * t * 0.8
        x, y = local_to_world(*self.center, self.facing, f, l)
        return x + lead[0], y + lead[1]

    # ----- 로직 -----
    def update(self, dt: float, center: tuple[float, float], facing: tuple[int, int], pose: LegPose,
               velocity: tuple[float, float] = (0.0, 0.0)) -> None:
        """몸 가운데(월드 원본 픽셀)·바라보는 쪽·자세로 발을 옮긴다. velocity = 몸이 움직이는 속도 (원본 픽셀/초)."""
        turned = facing != self.facing
        self.center, self.facing, self.pose = center, facing, pose
        if not self._placed:
            for leg in self.legs:
                leg.foot = self.target(leg)
            self._placed = True
        speed = math.hypot(*velocity)
        # 빨리 움직일수록 발도 빨리 옮긴다 (한 발에 몸이 SPIDER_LEG_STEP_DISTANCE × 2 이상 가지 않게)
        self.step_time = min(config.SPIDER_LEG_STEP_TIME, config.SPIDER_LEG_STEP_DISTANCE * 2 / speed if speed > 1 else 1.0)
        lead = (velocity[0] * self.step_time, velocity[1] * self.step_time)
        floating = pose.air > 0.5 or pose.tuck > 0.5 or pose.carry is not None
        for leg in self.legs:
            if leg.stepping:
                leg.step_t += dt / self.step_time
                leg.step_to = self.target(leg, lead)  # 내딛는 자리는 몸을 따라 갱신
                if leg.step_t >= 1.0:
                    leg.step_t = -1.0
                    leg.foot = leg.step_to
            if leg.index in pose.raised:
                leg.step_t = -1.0
                leg.foot = self.foot(leg)[:2]  # 든 다리: 내려놓으면 내려꽂은 그 자리에 디딤 (뒤에 걸음으로 돌아옴)
            elif floating and pose.carry is None:
                leg.step_t = -1.0
                leg.foot = self.target(leg)  # 떠 있으면 몸을 따라감
            elif pose.carry is not None:
                leg.step_t = -1.0  # 몸에 붙어 돎: 디뎌 있던 자리는 그대로 기억 (carry_blend 로 옮겨 감)
        if floating:
            return
        busy = {leg.group for leg in self.legs if leg.stepping}
        # 쉴 자리에서 가장 멀어진 발부터, 다른 무리가 디디고 있을 때만 옮긴다
        far = sorted((leg for leg in self.legs if not leg.stepping and leg.index not in pose.raised),
                     key=lambda leg: -math.dist(leg.foot, self.target(leg)))
        limit = config.SPIDER_LEG_STEP_DISTANCE * (0.4 if turned else 1.0)
        for leg in far:
            if math.dist(leg.foot, self.target(leg)) <= limit:
                break
            if busy and leg.group not in busy:
                continue
            busy.add(leg.group)
            leg.step_from = leg.foot
            leg.step_to = self.target(leg, lead)
            leg.step_t = 0.0

    def plant_all(self) -> None:
        """모든 발을 지금 쉴 자리에 바로 디딤 (착지·다시 나타남)."""
        for leg in self.legs:
            leg.step_t = -1.0
            leg.foot = self.target(leg)

    # ----- 세 점 -----
    def foot(self, leg: Leg) -> Vec3:
        pose = self.pose
        if pose.carry is not None:  # 몸에 붙어 함께 돎 (넘어감): 서 있던 모양 그대로 바닥 높이에서 몸 쪽으로 조금 오그림
            f, l = self._local(leg, LEG_RESTS)
            rf, rl = self._local(leg, LEG_ROOTS)
            k = pose.carry
            f, l = f + (rf - f) * k * 0.5, l + (rl - l) * k * 0.4
            x, y = local_to_world(*self.center, self.facing, f, l)
            carried = (x, y, pose.flail.get(leg.index, 0.0))  # 바닥 높이 그대로 — 화면에서 서 있던 다리 길이와 같게 보임
            b = pose.carry_blend
            if b >= 1.0:
                return carried
            planted = (leg.foot[0], leg.foot[1], 0.0)  # 디뎌 있던 자리에서 부드럽게 옮겨 감
            return tuple(p + (c - p) * b for p, c in zip(planted, carried))
        if leg.index in pose.raised:
            fwd, lat, lift = pose.raised[leg.index]
            x, y = local_to_world(*self.center, self.facing, fwd, lat * leg.side)
            return x, y, lift + pose.air
        if leg.stepping:
            t = leg.step_t
            x = leg.step_from[0] + (leg.step_to[0] - leg.step_from[0]) * t
            y = leg.step_from[1] + (leg.step_to[1] - leg.step_from[1]) * t
            return x, y, math.sin(math.pi * t) * config.SPIDER_LEG_STEP_LIFT
        lift = max(0.0, pose.air - 7.0) if pose.air > 0 else 0.0  # 공중: 발끝은 몸보다 조금 아래 (덮치는 자세)
        return leg.foot[0], leg.foot[1], lift

    def screen(self, p: Vec3) -> tuple[float, float]:
        """다리 점의 화면 자리 (월드 원본 픽셀): 몸 가운데 기준 앞뒤는 DEPTH 만큼 줄이고 높이는 위로."""
        x, y = p[0], self.center[1] + (p[1] - self.center[1]) * DEPTH + p[2]
        if self.pose.spin:  # 몸 가운데(화면)를 축으로 돌림 — 몸 그림과 같은 중심·각
            px, py = self.center[0], self.center[1] + self.pose.height + self.pose.air
            c, s = math.cos(self.pose.spin), math.sin(self.pose.spin)
            dx, dy = x - px, y - py
            x, y = px + dx * c - dy * s, py + dx * s + dy * c
        return x, y

    def joints(self, leg: Leg) -> tuple[Vec3, Vec3, Vec3]:
        root, foot = self.root(leg), self.foot(leg)
        thigh, shin = LEG_LENGTHS[leg.pair]
        # 마디 길이는 늘어나지 않는다: 닿지 않는 자리면 발끝을 뿌리 쪽으로 당김 (고무처럼 늘어나 보이지 않게)
        reach = math.dist(root, foot)
        limit = thigh + shin - 0.5
        if reach > limit:
            k = limit / reach
            foot = tuple(r + (f - r) * k for r, f in zip(root, foot))
        rx, ry = local_to_world(0.0, 0.0, self.facing, 0.0, float(leg.side))
        return root, solve_knee(root, foot, thigh, shin, (rx, ry)), foot

    # ----- 픽셀 -----
    def pixels(self, behind: bool, colors: dict | None = None) -> list[tuple[int, int, int, tuple[int, int, int]]]:
        """그릴 다리 픽셀을 가로 줄로 묶어 (x 시작, x 끝(포함), y, 색) 로 낸다 (월드 원본 픽셀, 화면 y = 월드 y + 높이).
        behind=True 면 몸 뒤(화면 위쪽)에 있는 다리, False 면 몸 앞 다리. colors 로 색을 바꿀 수 있음 (감전 실루엣 등)."""
        colors = colors or config.COLOR_SPIDER_LEG
        canvas: dict[tuple[int, int], tuple[int, int, int]] = {}
        outline: set[tuple[int, int]] = set()
        if abs(self.pose.spin) > math.pi / 2:  # 반 넘게 넘어감: 하늘로 향한 다리는 몸 앞, 아래로 처진 다리는 몸 뒤
            pivot = self.center[1] + self.pose.height + self.pose.air
            legs = [leg for leg in self.legs if (self.screen(self.foot(leg))[1] < pivot) == behind]
        else:
            legs = [leg for leg in self.legs if (self.root(leg)[1] >= self.center[1] - 0.01) == behind]
        legs.sort(key=lambda leg: -self.root(leg)[1])  # 먼 다리부터
        for leg in legs:
            root, knee, foot = self.joints(leg)
            w_thigh, w_shin, w_tip = LEG_WIDTHS[leg.pair]
            fill: dict[tuple[int, int], tuple[int, int, int]] = {}
            root, knee, foot = self.screen(root), self.screen(knee), self.screen(foot)
            _segment(fill, root, knee, w_thigh, w_thigh, colors["thigh"], colors["thigh_hi"])
            _segment(fill, knee, foot, w_shin, w_tip, colors["shin"], colors["shin_hi"], tip=colors["claw"],
                     band=colors["outline"], tip_len=7 if leg.pair == 0 else 4)
            kx, ky = round(knee[0]), round(knee[1])
            for dx in range(-2, 3):  # 무릎 관절 (자갈색 둥근 마디)
                for dy in range(-2, 3):
                    if dx * dx + dy * dy <= 5:
                        fill[(kx + dx, ky + dy)] = colors["joint"] if dy >= 0 else colors["thigh_hi"]
            for p in fill:  # 테두리: 이 다리 둘레 (앞 다리가 뒤 다리를 덮도록 다리마다 따로)
                for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
                    if q not in fill:
                        outline.add(q)
                        canvas[q] = colors["outline"]
            if "xray" in colors:  # 감전: 다리 마디 속 뼈대 한 줄 + 무릎 마디 (발끝 갈고리 앞까지)
                _xray_line(fill, root, knee, colors["xray"])
                _xray_line(fill, knee, foot, colors["xray"], trim=4)
                for dx in (0, 1):
                    for dy in (0, -1):
                        fill[(kx + dx, ky + dy)] = colors["xray_glow"]
            canvas.update(fill)
        if self.pose.fade > 0.0:  # 픽셀이 흩어지며 사라짐 (4×4 순서 디더)
            cut = self.pose.fade * 16
            canvas = {p: c for p, c in canvas.items() if _BAYER[p[1] % 4][p[0] % 4] >= cut}
        return _runs(canvas)


def _segment(fill: dict, a: tuple[float, float], b: tuple[float, float], w0: int, w1: int, color, highlight,
             tip=None, band=None, tip_len: int = 4) -> None:
    """화면 점 a → b 마디를 굵기 w0 → w1 로 칠한다 (둥근 단면: 위쪽 가장자리 밝게, 아래쪽 어둡게).
    band 를 주면 일정 간격으로 가로지르는 금(돌판 마디), 끝 tip_len 픽셀은 tip 색 (갈고리 발끝)."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx - ax, by - ay)
    n = max(1, round(max(abs(bx - ax), abs(by - ay))))
    ux, uy = ((bx - ax) / length, (by - ay) / length) if length > 1e-6 else (1.0, 0.0)
    px_, py_ = -uy, ux  # 마디를 가로지르는 쪽
    shade = _darker(color)
    for i in range(n + 1):
        t = i / n
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        w = max(1.0, w0 + (w1 - w0) * t)
        along = t * length
        is_tip = tip is not None and length - along < tip_len
        is_band = band is not None and not is_tip and 4 < along < length - 3 and int(along) % 8 == 0
        half = w / 2
        r = int(half) + 1
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                ox, oy = dx + 0.5 * 0, dy
                across = ox * px_ + oy * py_
                if abs(across) > half or abs(ox * ux + oy * uy) > 0.75:
                    continue
                p = (round(x + dx), round(y + dy))
                if is_tip:
                    c = tip
                elif is_band:
                    c = band
                else:
                    up = across * (1 if py_ >= 0 else -1)  # 화면 위쪽(+)이면 밝게
                    c = highlight if up > half - 1.5 else shade if up < -half + 1.5 else color
                fill[p] = c


def _darker(color: tuple[int, int, int]) -> tuple[int, int, int]:
    return tuple(max(0, int(v * 0.72)) for v in color)


_BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def _xray_line(fill: dict, a: tuple[float, float], b: tuple[float, float], color, trim: int = 0) -> None:
    """화면 점 a → b 를 1 픽셀 선으로 (끝 trim 픽셀은 뺌). 이미 칠한 다리 안쪽에만."""
    n = max(1, round(max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
    for i in range(n + 1 - trim):
        t = i / n
        p = (round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t))
        if p in fill:
            fill[p] = color


def _runs(canvas: dict) -> list[tuple[int, int, int, tuple[int, int, int]]]:
    runs = []
    for (x, y) in sorted(canvas, key=lambda p: (p[1], p[0])):
        color = canvas[(x, y)]
        if runs and runs[-1][2] == y and runs[-1][1] == x - 1 and runs[-1][3] == color:
            x0, _, _, _ = runs[-1]
            runs[-1] = (x0, x, y, color)
        else:
            runs.append((x, x, y, color))
    return runs
