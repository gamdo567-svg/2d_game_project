"""균열 거미 (2026-11-21 사용자 결정: Claude 제안 그대로, 다리는 A안. 수치는 config 의 SPIDER_* 임시값).

지하 미궁 돌바닥에 위장한 거미형 몬스터 (몬스터형: 맞거나 패링당해도 경직 없음, 패링 게이지는 저절로 줄지 않음).
몸은 2×1 칸 (col, row) 가 왼쪽 칸. 휴면 = 돌바닥 위장 (다리를 오므리고 납작), 어그로 규칙은 골렘과 같다 (한 번에 한 마리).

행동 고르기 (쉼이 끝날 때, 위에서부터 먼저 맞는 것. 같은 행동은 두 번 연속 쓰지 않음):
1. 후퇴할 일(기절이 막 끝남 / 최근 큰 피해)이 있고 후퇴 대기가 끝났으면 → 후퇴 (막혀 못 벌리면 바로 도약)
2. 앞발 범위(발 칸 앞 3×3)에 주인공 칸이 들면 → 앞발 2연타 (빨강, 한 대마다 따로 패링)
3. 주인공이 SPIDER_WEB_WIDE far 칸 이상이고 거미줄 대기가 끝났으면 → 움직이면 넓은 거미줄 / 거미가 볼 수 있는 직선 위면 일자 거미줄
4. 도약 거리(min~max)이고 도약 대기가 끝났으면 → 도약 내려찍기 (노랑)
5. 그 밖에는 주인공 쪽으로 걷는다.

공격은 EnemyAttack 으로 attacks 에 넣어 장면이 주인공에게 전달하고, 거미줄은 web_patches / web_shots 에 넣어 장면의
WebField 가 받는다. 시간은 모두 dt(초), 로직은 칸 좌표. pico2d 를 import 하지 않는다 (그리기는 renderer 로만).
"""
from __future__ import annotations

import math
import random
import struct
from collections import deque
from collections.abc import Callable

from game import config
from game.combat.burn import Burn, BurnFlames, draw_burn
from game.combat.charge import BLACK, WHITE, Charge, StaticField, draw_charge_bar, draw_static
from game.combat.enemy_attack import EnemyAttack
from game.combat.posture import PostureGauge
from game.combat.training_dummy import DamagePopup
from game.effects.effect import SpriteEffect, draw_stun_stars
from game.enemies.pathfind import next_step, sees
from game.enemies.golem import _lerp_color, _spread, draw_aggro_mark
from game.enemies.spider_legs import LEG_RESTS, LegPose, SpiderLegs, local_to_world
from game.world.grid import Grid

Tile = tuple[int, int]

CLAW, LEAP, WEB_WIDE, WEB_LINE, RETREAT = "claw", "leap", "web_wide", "web_line", "retreat"
DORMANT, WAKING, REST, WALK, WINDUP, AIR, RECOVER, STUNNED, RETREATING, DEAD = (
    "dormant", "waking", "rest", "walk", "windup", "air", "recover", "stunned", "retreating", "dead")
PATTERN_RULES = {
    CLAW: {"parryable": True, "dodgeable": True, "jumpable": False},  # 빨강
    LEAP: {"parryable": False, "dodgeable": True, "jumpable": False},  # 노랑 (퍼펙트 회피 적용)
}
WARN_KIND = {CLAW: "parryable", LEAP: "unparryable", WEB_WIDE: "web", WEB_LINE: "web"}
CLAW_STRIKE_TIME = 0.2  # 초. 앞발을 내려꽂아 두는 시간 (그림)
SPIT_TIME = 0.25  # 초. 거미줄을 뱉으며 몸이 앞으로 튕겼다 돌아오는 시간
# 죽음 동작 시각 (초, 죽은 뒤): 휘청 → 뒤집힘 → 떨다 멈춤 → 부서짐 (2026-11-21 사용자 A안)
DEATH_STAGGER = 0.3  # 맞은 쪽으로 휘청 (다리가 허우적)
DEATH_FLIP = 0.6  # 이때까지 털썩 뒤집힘 (몸이 살짝 튀었다 배가 보임)
DEATH_CRUMBLE = 1.7  # 이때부터 등껍질이 부서지며 다리가 오그라들고 사라짐
# 몸 그림 가운데에서 입까지 (원본 픽셀, 오른쪽 · 위 +). build_spider_art.py 의 머리·입 자리. 후면은 입이 몸 너머라 머리 쪽 위
MOUTH_OFFSETS = {"south": (0.5, -21.0), "east": (35.0, -13.0), "west": (-35.0, -13.0), "north": (0.0, 18.0)}
# 앞발 공격 열쇠 자세 (2026-11-21 사용자: 고무처럼 늘어나지 않게 4방향 공격 모션). 몸 기준 발끝 (앞으로, 옆으로, 높이) 원본 픽셀.
# 마디 길이는 고정이라 다리가 늘어나지 않는다. 쉼 → 번쩍 들어 올림 → 뒤로 젖혀 버팀 → 앞으로 내려꽂음
# 옆으로 높이 들어 몸 윤곽 밖에서 보이게 (위·아래를 볼 때 몸에 가려지지 않게) → 앞 가운데로 내려꽂음
CLAW_KEYS_WINDUP = ((0.0, (36.0, 32.0, 0.0)), (0.3, (32.0, 40.0, 30.0)), (0.75, (24.0, 40.0, 46.0)),
                    (1.0, (22.0, 40.0, 48.0)))
CLAW_KEYS_STRIKE = ((0.0, (22.0, 40.0, 48.0)), (0.35, (46.0, 14.0, 0.0)), (1.0, (46.0, 14.0, 0.0)))
# 둘째 다리 할퀴기 (바리에이션 mid): 둘째 다리를 옆으로 높이 들었다 몸 앞 비스듬히 내려꽂음
# (2026-11-21 사용자: 둘째 다리 첫 타도 앞발처럼 빨리 → 앞발과 같은 박자로 번쩍 들어, 정면에서도 몸에 가려지지 않게 더 높이·바깥으로)
CLAW_KEYS_WINDUP_MID = ((0.0, (11.0, 26.0, 0.0)), (0.25, (20.0, 48.0, 32.0)), (0.7, (24.0, 48.0, 50.0)),
                        (1.0, (24.0, 47.0, 52.0)))
CLAW_KEYS_STRIKE_MID = ((0.0, (24.0, 47.0, 52.0)), (0.35, (42.0, 20.0, 0.0)), (1.0, (42.0, 20.0, 0.0)))
CLAW_KEYS = {0: (CLAW_KEYS_WINDUP, CLAW_KEYS_STRIKE), 1: (CLAW_KEYS_WINDUP_MID, CLAW_KEYS_STRIKE_MID)}


def _keyframe(keys, t: float) -> tuple[float, float, float]:
    """열쇠 자세 사이를 부드럽게 (smoothstep) 잇는다."""
    t = max(0.0, min(1.0, t))
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
            u = u * u * (3 - 2 * u)
            return tuple(x + (y - x) * u for x, y in zip(a, b))
    return keys[-1][1]


class Spider:
    def __init__(self, col: int, row: int, is_wall: Callable[[int, int], bool],
                 rng: random.Random | None = None, dormant: bool = False) -> None:
        self.spawn = (col, row)
        self.respawns = True  # 스테이지 방에서는 False: 죽으면 다시 나타나지 않음 (2026-11-30)
        self.calm = False  # True 면 하던 공격만 마치고 새 행동 없이 쉼 (주인공이 쓰러짐, 2026-12-04 사용자)
        self.starts_dormant = dormant
        self.width, self.height = config.SPIDER_BODY
        self.is_wall = is_wall
        self.rng = rng or random.Random()
        self.attacks: list[EnemyAttack] = []
        self.effects: list[SpriteEffect] = []
        self.web_patches: list[frozenset[Tile]] = []  # 이번 프레임에 깐 넓은 거미줄 (장면이 받음)
        # 이번 프레임에 쏜 일자 거미줄 (처음 칸, 방향, 사거리, 입 오프셋) / 던진 넓은 거미줄 그물 (입, 깔 칸, 입 오프셋)
        self.web_shots: list[tuple[Tile, Tile, int, tuple[float, float]]] = []
        self.web_lobs: list[tuple[tuple[float, float], frozenset[Tile], tuple[float, float]]] = []
        self.popups: list[DamagePopup] = []
        self.flames = BurnFlames(config.BURN_BODY_SPIDER)
        self.static = StaticField(config.BURN_BODY_SPIDER)
        self.burst_now = False
        self.time = 0.0
        self._can_land: Callable[[int, int], bool] = lambda c, r: True
        self._respawn()

    def _respawn(self) -> None:
        self.col, self.row = self.spawn
        self.homing = False  # 어그로가 풀려 제자리로 돌아가는 중 (2026-12-04)
        self.hp = config.SPIDER_MAX_HP
        self.burn = Burn()
        self.charge = Charge()
        self.posture = PostureGauge(decays=False)  # 몬스터형
        self.state = DORMANT if self.starts_dormant else REST
        self.state_left = config.SPIDER_REST_TIME
        self.pattern: str | None = None
        self.last_pattern: str | None = None
        self.phase = 0  # 앞발: 1 = 첫 타, 2 = 둘째 타
        self.claw_side = -1  # 지금 드는 앞발 (-1 왼쪽, +1 오른쪽)
        self.claw_variant = "front"  # 할퀴기 바리에이션 (SPIDER_CLAW_VARIANTS)
        self.turned_once = False
        self.claw_strike_left = 0.0  # 앞발을 내려친 뒤 잠깐 바닥에 꽂아 둠
        self.struck_side = -1  # 방금 내려친 앞발
        self.spit_left = 0.0  # 거미줄을 뱉은 뒤 몸이 앞으로 튕기는 동안
        self.last_hit_dir: Tile = (0, 1)  # 마지막으로 맞은 방향 (죽을 때 그쪽으로 휘청)
        self.line_shot: tuple[Tile, Tile] = ((0, 0), (0, -1))  # 일자 거미줄 (처음 칸, 방향)
        self.facing: Tile = (0, -1)
        self.aggro_mark_age = -1.0
        self.target_tiles: frozenset[Tile] = frozenset()
        self.flash_left = 0.0
        self.stun_time = 0.0
        self._move_from = (float(self.col), float(self.row))
        self._move_t = 1.0
        self._move_speed = config.SPIDER_MOVE_SPEED
        # 도약
        self.leap_cooldown = 0.0
        self.leap_from = (float(self.col), float(self.row))
        self.leap_target: Tile = (self.col, self.row)  # 그림자·착지 범위 가운데 칸
        self.leap_landing: Tile = (self.col, self.row)  # 몸이 내려앉을 칸 (왼쪽 칸)
        self.leap_locked = False
        self.reentry = False  # 후퇴 뒤 다시 들어오는 도약
        # 거미줄
        self.web_cooldown = 0.0
        # 후퇴
        self.retreat_cooldown = 0.0
        self.retreat_pending = False
        self.retreat_path: deque[Tile] = deque()
        self.recent_damage: list[tuple[float, int]] = []
        self.legs = SpiderLegs()
        self.legs.update(0.0, self._body_world(), self.facing, self._leg_pose())

    # ----- 조회 -----
    @property
    def alive(self) -> bool:
        return self.state != DEAD

    @property
    def dormant(self) -> bool:
        return self.state == DORMANT

    def wake(self) -> None:
        if self.state != DORMANT:
            return
        self.state = WAKING
        self.state_left = config.SPIDER_WAKE_TIME
        self.aggro_mark_age = 0.0

    @property
    def wake_progress(self) -> float:
        if self.state != WAKING:
            return 1.0
        return 1.0 - max(0.0, self.state_left) / config.SPIDER_WAKE_TIME

    @property
    def airborne(self) -> bool:
        return self.state == AIR

    @property
    def tiles(self) -> frozenset[Tile]:
        """차지한 칸 (죽었거나 공중이면 없음: 공중에서는 맞지도 막지도 않는다)."""
        if not self.alive or self.airborne:
            return frozenset()
        return self.body_tiles(self.col, self.row)

    def body_tiles(self, col: int, row: int) -> frozenset[Tile]:
        return frozenset((col + dx, row + dy) for dx in range(self.width) for dy in range(self.height))

    @property
    def center(self) -> tuple[float, float]:
        return self.col + self.width / 2, self.row + self.height / 2

    @property
    def visual_position(self) -> tuple[float, float]:
        """그리기용 왼쪽 아래 칸 (실수). 공중이면 출발 자리에서 착지 자리로 옮겨 가는 중."""
        if self.state == AIR:
            t = self.air_progress
            tx, ty = self.leap_landing
            return (self.leap_from[0] + (tx - self.leap_from[0]) * t,
                    self.leap_from[1] + (ty - self.leap_from[1]) * t)
        t = self._move_t
        return (self._move_from[0] + (self.col - self._move_from[0]) * t,
                self._move_from[1] + (self.row - self._move_from[1]) * t)

    @property
    def air_progress(self) -> float:
        if self.state != AIR:
            return 0.0
        return 1.0 - max(0.0, self.state_left) / config.SPIDER_LEAP["air"]

    @property
    def air_height(self) -> float:
        """공중 높이 (원본 픽셀): 포물선."""
        if self.state != AIR:
            return 0.0
        t = self.air_progress
        return 4 * t * (1 - t) * config.SPIDER_LEAP["height"]

    @property
    def windup_progress(self) -> float:
        if self.state != WINDUP or self.pattern is None:
            return 0.0
        total = self._windup_time()
        return 1.0 - max(0.0, self.state_left) / total if total > 0 else 1.0

    def _windup_time(self) -> float:
        if self.pattern == CLAW:
            spec = config.SPIDER_CLAW_VARIANTS[self.claw_variant]
            return spec["windup"] if self.phase == 1 else spec["windup2"]
        if self.pattern == LEAP:
            return config.SPIDER_LEAP["crouch"]
        if self.pattern == WEB_WIDE:
            return config.SPIDER_WEB_WIDE["windup"]
        return config.SPIDER_WEB_LINE["windup"]

    def distance_to(self, tile: Tile) -> int:
        c, r = tile
        dx = max(self.col - c, 0, c - (self.col + self.width - 1))
        dy = max(self.row - r, 0, r - (self.row + self.height - 1))
        return max(dx, dy)

    @property
    def view(self) -> str:
        return {(0, -1): "south", (0, 1): "north", (1, 0): "east", (-1, 0): "west"}[self.facing]

    # ----- 맞기 -----
    def take_hit(self, damage: int, direction: Tile) -> bool:
        if not self.alive or self.airborne:
            return False
        if direction != (0, 0):
            self.last_hit_dir = direction
        self.flash_left = config.SPIDER_HIT_FLASH_TIME
        self._lose_hp(damage, DamagePopup(damage))  # 죽으면 _die 가 번쩍임을 끔
        return True

    def _lose_hp(self, damage: int, popup: DamagePopup) -> None:
        self.hp = max(0, self.hp - damage)
        self.popups.append(popup)
        self.recent_damage.append((self.time, damage))
        if self.hp == 0:
            self._die()

    def ignite(self, dark: bool = False) -> None:
        if self.alive:
            self.burn.ignite(dark)

    def add_charge(self, dark: bool = False) -> None:
        if self.alive:
            self.charge.add(dark)

    def discharge(self) -> bool:
        if not self.alive or not self.charge.discharge():
            return False
        if self.state in (WINDUP, RECOVER):
            self._rest()
        return True

    def _die(self) -> None:
        self.flash_left = 0.0  # 죽는 순간에는 하얗게 번쩍이지 않음
        self.state = DEAD
        self.state_left = config.SPIDER_RESPAWN_TIME
        self.target_tiles = frozenset()
        self.burn.extinguish()
        self.charge.clear()

    def on_attack_result(self, attack: EnemyAttack, result: str, perfect_dodged: bool) -> None:
        """골렘과 같은 자리에서 장면이 부른다 (거미는 쌓는 것이 없음)."""

    def on_perfect_dodged(self, scale: float = 1.0) -> None:
        self._add_posture(config.POSTURE_PERFECT_DODGE_GAIN * scale)  # scale: 패링의 룬 (2026-12-04)

    def on_parried(self, scale: float = 1.0) -> None:
        """앞발 한 대가 패링당했다: 게이지 25% (한 대마다 따로, 사용자 승인). 경직 없음, 가득 차면 기절."""
        self._add_posture(config.POSTURE_PARRIED_GAIN * scale)

    def _add_posture(self, amount: float) -> None:
        if self.posture.add(amount) and self.state != AIR:
            self.state = STUNNED
            self.stun_time = 0.0
            self.target_tiles = frozenset()

    # ----- 로직 -----
    def update(self, dt: float, player_tile: Tile, can_place: Callable[[int, int], bool],
               player_motion: Tile = (0, 0), can_land: Callable[[int, int], bool] | None = None) -> None:
        """can_place(col, row): 몸(왼쪽 아래 칸)을 그 자리에 둘 수 있는지. player_motion: 주인공이 걷는 방향 (서 있으면 (0, 0)).
        can_land: 도약 착지용 — 주인공 칸은 막지 않는 can_place (몸이 주인공 위로 내려앉고, 장면이 주인공을 밀어냄)."""
        self._can_land = can_land or can_place
        self.time += dt
        self.attacks, self.effects, self.web_patches, self.web_shots, self.web_lobs = [], [], [], [], []
        self.flash_left = max(0.0, self.flash_left - dt)
        for cd in ("leap_cooldown", "web_cooldown", "retreat_cooldown"):
            setattr(self, cd, max(0.0, getattr(self, cd) - dt))
        for popup in self.popups:
            popup.age += dt
        self.popups = [p for p in self.popups if p.age < config.DAMAGE_POPUP_TIME]
        burn_damage = self.burn.update(dt)
        if burn_damage and self.alive:
            self._lose_hp(burn_damage, DamagePopup(burn_damage, color=self.burn.text_color))
        self.flames.update(dt, self.burn.visual_time, self.burn.dark)
        self.burst_now = False
        damage = self.charge.update(dt)
        if self.charge.just_burst and self.alive:
            self.burst_now = True
            self.static.burst(self.charge.shock_power)
        if damage and self.alive:
            self._lose_hp(damage, DamagePopup(damage, color=self.charge.text_color,
                                    size=config.PLASMA_STRIKE_TEXT_SIZE if self.charge.just_struck else None))
        self.static.update(dt, self.charge.static_level, self.charge.shocked, self.charge.gather_progress, self.charge.release)
        if self.aggro_mark_age >= 0.0:
            self.aggro_mark_age += dt
            if self.aggro_mark_age > config.AGGRO_MARK_TIME:
                self.aggro_mark_age = -1.0
        self._think(dt, player_tile, can_place, player_motion)
        self._update_legs(dt)

    def _think(self, dt, player_tile, can_place, player_motion) -> None:
        if self.charge.frozen and self.alive:
            return  # 전기가 모이는 동안·감전: 굳음
        if self._move_t < 1.0:
            self._move_t = min(1.0, self._move_t + dt * self._move_speed)
        if self.state == DEAD:
            before = self.dead_time
            self.state_left -= dt
            if before < DEATH_CRUMBLE <= self.dead_time:  # 등껍질이 돌판으로 부서지며 먼지
                cx, cy = self.center
                self.effects.append(SpriteEffect(config.SPIDER_CRUMBLE_EFFECT, cx, cy))
            if not self.respawns:
                self.state_left = max(self.state_left, -1.0)  # 죽은 채 남음 (죽음 동작이 끝난 모습)
            elif self.state_left <= 0.0 and can_place(*self.spawn):
                self._respawn()
            return
        if self.state == DORMANT:
            return
        if self.state == WAKING:
            self.state_left -= dt
            if self.state_left <= 0.0:
                self._rest(config.SPIDER_AFTER_WAKE_REST)
            return
        self.posture.update(dt)
        if self.state == STUNNED:
            self.stun_time += dt
            if not self.posture.is_stunned:
                self.retreat_pending = True  # 기절이 끝난 뒤 후퇴 (기절 중 공격 기회를 보장, 사용자 승인)
                self._rest(0.2)
            return
        self._check_heavy_loss()
        self.state_left -= dt
        if self.state == AIR:
            self._update_air(player_tile, can_place)
            return
        if self.state == RETREATING:
            self._update_retreat(player_tile, can_place)
            return
        if self.state_left > 0.0:
            return
        if self.state == WINDUP:
            self._release(player_tile, can_place)
        elif self.state == RECOVER:
            self._rest()
        elif self.state in (REST, WALK) and self._move_t >= 1.0:
            self._decide(player_tile, can_place, player_motion)

    def _check_heavy_loss(self) -> None:
        spec = config.SPIDER_RETREAT
        self.recent_damage = [(t, d) for t, d in self.recent_damage if self.time - t <= spec["window"]]
        if sum(d for _, d in self.recent_damage) >= spec["loss"] * config.SPIDER_MAX_HP:
            self.retreat_pending = True
            self.recent_damage = []

    def _rest(self, seconds: float = config.SPIDER_REST_TIME) -> None:
        self.state = REST
        self.state_left = seconds
        self.pattern = None
        self.target_tiles = frozenset()
        self._move_speed = config.SPIDER_MOVE_SPEED

    def disengage(self) -> None:
        """어그로가 풀림 (주인공이 너무 멀어짐, 2026-12-04 사용자): 하던 동작을 마친 뒤 제자리로 돌아가 체력을 채우고 휴면."""
        if self.alive and not self.dormant:
            self.homing = True

    def _go_home(self, can_place) -> None:
        """제자리로 한 걸음 (길찾기). 다 왔거나 길이 없으면 제자리에서 처음 상태로 (체력 가득·휴면)."""
        if next_step((self.col, self.row), (self.width, self.height), self.spawn, can_place) is None:
            self._respawn()
            return
        if not self._step_toward(self.spawn, can_place):
            self._rest()

    def _decide(self, player_tile: Tile, can_place, player_motion: Tile) -> None:
        if self.calm:  # 주인공이 쓰러짐: 새로 다가가거나 공격하지 않고 그 자리에서 쉼
            self._rest()
            return
        if self.homing:  # 어그로가 풀림: 제자리로 돌아감
            self._go_home(can_place)
            return
        if not sees(self, player_tile):  # 벽 너머: 도약·거미줄·앞발 없이 길을 돌아 다가감 (2026-12-04 큰 미로)
            if not self._step_toward(player_tile, can_place):
                self._rest()
            return
        dist = self.distance_to(player_tile)
        allowed = lambda p: p != self.last_pattern  # noqa: E731 - 같은 행동 두 번 연속 금지
        if self.retreat_pending and self.retreat_cooldown <= 0.0:
            self.retreat_pending = False
            self.retreat_cooldown = config.SPIDER_RETREAT["cooldown"]
            if self._start_retreat(player_tile, can_place):
                return
            self._start_leap(player_tile, reentry=True)  # 막혀 못 벌림 → 바로 도약 (사용자 승인)
            return
        self.retreat_pending = False  # 후퇴 대기 중에 생긴 후퇴 사유는 버린다 (무한 반복 방지)
        if allowed(CLAW) and self.reaches_claw(player_tile):
            self._start_claw(player_tile)
            return
        if dist >= config.SPIDER_WEB_WIDE["far"] and self.web_cooldown <= 0.0:
            if player_motion != (0, 0) and allowed(WEB_WIDE):
                self._start_web_wide(player_tile, player_motion)
                return
            if allowed(WEB_LINE) and self.line_target(player_tile) is not None:
                self._start_web_line(player_tile)
                return
        leap = config.SPIDER_LEAP
        if allowed(LEAP) and self.leap_cooldown <= 0.0 and leap["min"] <= dist <= leap["max"]:
            self._start_leap(player_tile)
            return
        if self.reaches_claw(player_tile):
            self._start_claw(player_tile)  # 붙어 있는데 다른 행동이 없으면 앞발을 다시 씀 (옆으로 서성이지 않게)
            return
        if not self._step_toward(player_tile, can_place):
            self._rest(0.4)

    # ----- 걷기 -----
    def _step(self, dx: int, dy: int, speed: float, face: bool = True) -> None:
        self._move_from = (float(self.col), float(self.row))
        self.col += dx
        self.row += dy
        self._move_t = 0.0
        self._move_speed = speed
        if face:
            self.facing = (dx, dy)

    def _step_toward(self, player_tile: Tile, can_place) -> bool:
        cx, cy = self.center
        dx = player_tile[0] + 0.5 - cx
        dy = player_tile[1] + 0.5 - cy
        steps = [(int(math.copysign(1, dx)), 0), (0, int(math.copysign(1, dy)))]
        if abs(dy) > abs(dx):
            steps.reverse()
        path = next_step((self.col, self.row), (self.width, self.height), player_tile, can_place)  # 벽을 돌아감 (2026-12-04)
        if path is not None:
            steps.insert(0, path)
        for sx, sy in steps:
            if (sx, sy) != (0, 0) and can_place(self.col + sx, self.row + sy):
                self._step(sx, sy, config.SPIDER_MOVE_SPEED)
                self.state = WALK
                self.state_left = 1.0 / config.SPIDER_MOVE_SPEED
                return True
        return False

    def _face(self, player_tile: Tile) -> None:
        cx, cy = self.center
        dx = player_tile[0] + 0.5 - cx
        dy = player_tile[1] + 0.5 - cy
        if abs(dx) >= abs(dy):
            self.facing = (1 if dx > 0 else -1, 0)
        else:
            self.facing = (0, 1 if dy > 0 else -1)

    # ----- 앞발 2연타 -----
    def front_area(self, width: int, depth: int, player_tile: Tile) -> frozenset[Tile]:
        """몸 앞 가장자리 바로 앞부터 바라보는 쪽으로 (가로 width × 앞으로 depth). 가로는 몸 너비를 가운데로 늘리고
        짝수 차이로 남는 줄은 골렘과 같은 규칙(_spread). 줄마다 벽을 만나면 그 너머는 맞지 않는다.
        몸 칸도 넣는다 (2026-12-01 사용자: 주인공이 몬스터와 겹칠 수 있어 몬스터가 자기가 선 칸까지 때리게)."""
        fx, fy = self.facing
        if fx != 0:
            low, high, toward = self.row, self.row + self.height - 1, player_tile[1]
            edge = self.col + self.width - 1 if fx > 0 else self.col
        else:
            low, high, toward = self.col, self.col + self.width - 1, player_tile[0]
            edge = self.row + self.height - 1 if fy > 0 else self.row
        before, after = _spread(low, high, width, toward)
        body_depth = self.width if fx != 0 else self.height
        tiles = set()
        for lane in range(low - before, high + 1 + after):
            for k in range(1 - body_depth, depth + 1):  # 0 이하는 몸이 선 줄 (2026-12-01 사용자: 범위 너비 그대로 자기가 선 줄까지)
                tile = (edge + fx * k, lane) if fx != 0 else (lane, edge + fy * k)
                if self.is_wall(*tile):
                    break
                tiles.add(tile)
        return frozenset(tiles) | self.tiles

    def claw_area(self, player_tile: Tile) -> frozenset[Tile]:
        spec = config.SPIDER_CLAW
        return self.front_area(spec["width"], spec["depth"], player_tile)

    def reaches_claw(self, player_tile: Tile) -> bool:
        facing = self.facing
        self._face(player_tile)
        hit = player_tile in self.claw_area(player_tile)
        self.facing = facing
        return hit

    def _start_claw(self, player_tile: Tile) -> None:
        self.pattern = self.last_pattern = CLAW
        self.state = WINDUP
        self.phase = 1
        self.turned_once = False
        self.claw_side = self.rng.choice((-1, 1))
        self.claw_variant = self.rng.choice(tuple(config.SPIDER_CLAW_VARIANTS))
        self._face(player_tile)
        self.state_left = config.SPIDER_CLAW_VARIANTS[self.claw_variant]["windup"]
        self.target_tiles = self.claw_area(player_tile)

    # ----- 거미줄 -----
    def wide_web_area(self, player_tile: Tile, player_motion: Tile) -> frozenset[Tile]:
        """주인공이 가는 쪽으로 lead 칸 앞을 가운데로 size × size (서 있으면 주인공 칸이 가운데). 벽 칸은 뺀다."""
        spec = config.SPIDER_WEB_WIDE
        n = spec["size"]
        cx = player_tile[0] + player_motion[0] * spec["lead"]
        cy = player_tile[1] + player_motion[1] * spec["lead"]
        left, bottom = cx - n // 2, cy - n // 2
        return frozenset((c, r) for c in range(left, left + n) for r in range(bottom, bottom + n) if not self.is_wall(c, r))

    def _start_web_wide(self, player_tile: Tile, player_motion: Tile) -> None:
        self.pattern = self.last_pattern = WEB_WIDE
        self.state = WINDUP
        self._face(player_tile)
        self.state_left = config.SPIDER_WEB_WIDE["windup"]
        self.target_tiles = self.wide_web_area(player_tile, player_motion)

    def line_target(self, player_tile: Tile) -> tuple[Tile, Tile, list[Tile]] | None:
        """거미가 몸 앞 직선(가로·세로)으로 주인공을 볼 수 있으면 (처음 칸, 방향, 날아갈 칸들). 아니면 None."""
        reach = config.SPIDER_WEB_LINE["range"]
        pc, pr = player_tile
        options = []
        if self.row <= pr <= self.row + self.height - 1:
            if pc > self.col + self.width - 1:
                options.append(((self.col + self.width, pr), (1, 0)))
            elif pc < self.col:
                options.append(((self.col - 1, pr), (-1, 0)))
        if self.col <= pc <= self.col + self.width - 1:
            if pr > self.row + self.height - 1:
                options.append(((pc, self.row + self.height), (0, 1)))
            elif pr < self.row:
                options.append(((pc, self.row - 1), (0, -1)))
        for start, d in options:
            path = []
            for k in range(reach):
                tile = (start[0] + d[0] * k, start[1] + d[1] * k)
                if self.is_wall(*tile):
                    break
                path.append(tile)
            if player_tile in path:
                return start, d, path
        return None

    def _start_web_line(self, player_tile: Tile) -> None:
        start, d, path = self.line_target(player_tile)
        self.pattern = self.last_pattern = WEB_LINE
        self.state = WINDUP
        self.facing = d
        self.line_shot = (start, d)
        self.state_left = config.SPIDER_WEB_LINE["windup"]
        self.target_tiles = frozenset(path)

    # ----- 도약 -----
    def leap_area(self, landing: Tile) -> frozenset[Tile]:
        """착지 범위 = 내려앉을 몸 칸 (3×3, 2026-11-21 사용자: 히트박스와 크기가 맞게)."""
        return self.body_tiles(*landing)

    def _start_leap(self, player_tile: Tile, reentry: bool = False) -> None:
        self.pattern = self.last_pattern = LEAP
        self.state = WINDUP
        self.reentry = reentry
        self._face(player_tile)
        self.state_left = config.SPIDER_LEAP["crouch"]
        self.leap_target = player_tile
        self.leap_locked = False
        self.target_tiles = frozenset()  # 예고는 그림자 (자리가 고정되면 노란 칸)

    def _landing_spot(self, target: Tile, can_place=None) -> Tile:
        """착지 자리 (몸 왼쪽 아래 칸): 몸 가운데가 목표 칸이 되는 자리, 벽·다른 몬스터에 막히면 가장 가까운 놓을 수 있는 자리.
        주인공 칸은 막지 않는다 (주인공 위로 내려앉고 장면이 밀어냄). 없으면 지금 자리."""
        can_land = self._can_land
        best, best_d = (self.col, self.row), float("inf")
        for dc in range(-3, 4):
            for dr in range(-3, 4):
                c, r = target[0] - self.width // 2 + dc, target[1] - self.height // 2 + dr
                if can_land(c, r) or (c, r) == (self.col, self.row):
                    d = math.hypot(dc, dr)
                    if d < best_d:
                        best, best_d = (c, r), d
        return best

    def _update_air(self, player_tile: Tile, can_place) -> None:
        spec = config.SPIDER_LEAP
        if not self.leap_locked:
            self.leap_target = player_tile  # 착지 lock_before 초 전까지는 주인공을 따라감
            if self.state_left <= spec["lock_before"]:
                self.leap_locked = True
        if not self.leap_locked or self.target_tiles == frozenset():
            self.leap_landing = self._landing_spot(self.leap_target)
        if self.leap_locked:
            self.target_tiles = self.leap_area(self.leap_landing)  # 노란 칸 = 내려앉을 몸 자리
        if self.state_left > 0.0:
            return
        # 착지
        self.col, self.row = self.leap_landing
        self._move_from = (float(self.col), float(self.row))
        self._move_t = 1.0
        tiles = self.leap_area(self.leap_landing)
        self.attacks.append(EnemyAttack(tiles, spec["damage"], direction=self.facing, knockback=spec["knockback"],
                                        **PATTERN_RULES[LEAP]))
        cx, cy = self.center
        self.effects.append(SpriteEffect(config.SPIDER_LAND_EFFECT, cx, cy))
        self.leap_cooldown = spec["cooldown"]
        self.legs.plant_all()
        self.state = RECOVER
        self.state_left = spec["recover"]
        self.target_tiles = frozenset()

    # ----- 터짐 -----
    def _release(self, player_tile: Tile, can_place) -> None:
        if self.pattern == CLAW:
            tiles = self.target_tiles
            self.attacks.append(EnemyAttack(tiles, config.SPIDER_CLAW["damage"], direction=self.facing,
                                            **PATTERN_RULES[CLAW]))
            if self.phase == 1:
                # 둘째 타: 반대쪽 앞발. 한 번만 주인공 쪽으로 돌 수 있음 (끝까지 따라오지 않게)
                self.phase = 2
                self.claw_side = -self.claw_side
                if not self.turned_once and not self.reaches_claw_now(player_tile):
                    self._face(player_tile)
                    self.turned_once = True
                self.state_left = config.SPIDER_CLAW_VARIANTS[self.claw_variant]["windup2"]
                self.target_tiles = self.claw_area(player_tile)
                self.claw_strike_left = CLAW_STRIKE_TIME
                self.struck_side = -self.claw_side
                self._claw_effect()
                return
            self.claw_strike_left = CLAW_STRIKE_TIME
            self.struck_side = self.claw_side
            self._claw_effect()
            self._recover()
        elif self.pattern == WEB_WIDE:
            # 입에서 거미줄 덩어리를 뱉어 포물선으로 날림 (떨어지면 확 퍼짐, 2026-11-21 사용자: 발사 장면이 없어 부자연스러움)
            self.web_lobs.append((self.mouth, self.target_tiles, self.mouth_offset))
            self.effects.append(SpriteEffect(config.SPIDER_SPIT_EFFECT, *self.mouth_screen_tile))
            self.web_cooldown = config.SPIDER_WEB_COOLDOWN
            self.spit_left = SPIT_TIME
            self._recover()
        elif self.pattern == WEB_LINE:
            start, d = self.line_shot
            self.web_shots.append((start, d, config.SPIDER_WEB_LINE["range"], self.mouth_offset))
            self.effects.append(SpriteEffect(config.SPIDER_SPIT_EFFECT, *self.mouth_screen_tile))
            self.web_cooldown = config.SPIDER_WEB_COOLDOWN
            self.spit_left = SPIT_TIME
            self._recover()
        elif self.pattern == LEAP:
            self.state = AIR
            self.state_left = config.SPIDER_LEAP["air"]
            self.leap_from = (float(self.col), float(self.row))
            self.leap_landing = self._landing_spot(self.leap_target)

    @property
    def mouth(self) -> tuple[float, float]:
        """입 자리 (칸 좌표 실수): 몸 앞 가장자리 가운데."""
        cx, cy = self.center
        fx, fy = self.facing
        return cx + fx * self.width / 2, cy + fy * self.height / 2

    @property
    def mouth_screen(self) -> tuple[float, float]:
        """그림에서 입이 있는 화면 자리 (원본 픽셀, 월드 x · 화면 y). 몸 그림 가운데에서 방향별 입 자리만큼
        (2026-11-21 사용자: 일자 거미줄이 입이 아니라 위쪽에서 나감)."""
        bx, by = self._body_world()
        dx, dy = MOUTH_OFFSETS[self.view]
        pose = self.legs.pose
        return bx + dx, by + pose.height + pose.air + dy

    @property
    def mouth_offset(self) -> tuple[float, float]:
        """입 화면 자리 - 입 앞 바닥 자리 (mouth × 칸 크기), 원본 픽셀. 거미줄이 입에서 나가게 그릴 때 더함."""
        t = config.LOGICAL_TILE_SIZE
        sx, sy = self.mouth_screen
        mx, my = self.mouth
        return sx - mx * t, sy - my * t

    @property
    def mouth_screen_tile(self) -> tuple[float, float]:
        """이펙트를 그릴 입 자리 (칸 좌표)."""
        sx, sy = self.mouth_screen
        return sx / config.LOGICAL_TILE_SIZE, sy / config.LOGICAL_TILE_SIZE

    def _claw_effect(self) -> None:
        """앞발을 내려꽂은 자리에 할퀸 자국·돌 부스러기 (사용자: 2타에 이펙트가 없음). 왼발·오른발로 좌우를 뒤집음."""
        fwd, lat, _ = CLAW_KEYS[self.claw_pair][1][-1][1]
        bx, by = self._body_world()
        x, y = local_to_world(bx, by, self.facing, fwd, lat * self.struck_side)
        t = config.LOGICAL_TILE_SIZE
        screen_left = x < bx - 0.5 or (abs(x - bx) <= 0.5 and self.struck_side < 0)
        spec = config.SPIDER_CLAW_EFFECT_L if screen_left else config.SPIDER_CLAW_EFFECT
        self.effects.append(SpriteEffect(spec, x / t, y / t + 0.35))

    @property
    def dead_time(self) -> float:
        """죽은 뒤 흐른 시간 (살아 있으면 0)."""
        return config.SPIDER_RESPAWN_TIME - self.state_left if self.state == DEAD else 0.0

    @property
    def flip_progress(self) -> float:
        """뒤집히는 진행도 0 → 1 (죽음 동작). 0.5 를 넘으면 배가 보인다."""
        t = self.dead_time
        return max(0.0, min(1.0, (t - DEATH_STAGGER) / (DEATH_FLIP - DEATH_STAGGER))) if self.state == DEAD else 0.0

    @property
    def flipped(self) -> bool:
        return self.state == DEAD and self.flip_progress >= 0.5

    @property
    def claw_pair(self) -> int:
        """할퀴는 다리 쌍 (0 = 앞발, 1 = 둘째 다리)."""
        return config.SPIDER_CLAW_VARIANTS[self.claw_variant]["pair"]

    @property
    def claw_raise_progress(self) -> float:
        """다리를 드는 진행도 0~1. 둘째 다리 바리에이션의 둘째 타는 앞의 pause 초 동안 0 (엇박으로 쉼)."""
        p = self.windup_progress
        if self.pattern != CLAW or self.phase != 2:
            return p
        spec = config.SPIDER_CLAW_VARIANTS[self.claw_variant]
        f = spec["pause"] / spec["windup2"]
        return max(0.0, (p - f) / (1.0 - f)) if f < 1.0 else p

    def _claw_leg(self, side: int) -> int:
        return self.claw_pair + (0 if side < 0 else 4)

    def reaches_claw_now(self, player_tile: Tile) -> bool:
        return player_tile in self.claw_area(player_tile)

    def _recover(self) -> None:
        self.state = RECOVER
        self.state_left = config.SPIDER_RECOVER_TIME
        self.target_tiles = frozenset()

    # ----- 후퇴 -----
    def _start_retreat(self, player_tile: Tile, can_place) -> bool:
        """주인공에게서 가장 멀어지는 자리로 가는 길 (몸 자리 BFS, 최대 tiles 걸음). min_gain 칸도 못 벌리면 False."""
        spec = config.SPIDER_RETREAT
        start = (self.col, self.row)
        now = self.distance_to(player_tile)
        prev = {start: None}
        queue = deque([(start, 0)])
        best, best_d = start, now
        while queue:
            (c, r), steps = queue.popleft()
            d = self._distance_from(c, r, player_tile)
            if d > best_d:
                best, best_d = (c, r), d
            if steps >= spec["tiles"]:
                continue
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (c + dc, r + dr)
                if nxt not in prev and can_place(*nxt):
                    prev[nxt] = (c, r)
                    queue.append((nxt, steps + 1))
        if best_d - now < spec["min_gain"]:
            return False
        path = deque()
        node = best
        while node != start:
            path.appendleft(node)
            node = prev[node]
        self.retreat_path = path
        self.pattern = self.last_pattern = RETREAT
        self.state = RETREATING
        self.state_left = spec["max_time"]
        self.recent_damage = []
        return True

    def _distance_from(self, col: int, row: int, tile: Tile) -> int:
        c, r = tile
        dx = max(col - c, 0, c - (col + self.width - 1))
        dy = max(row - r, 0, r - (row + self.height - 1))
        return max(dx, dy)

    def _update_retreat(self, player_tile: Tile, can_place) -> None:
        """길을 따라 빠르게 물러난다 (등을 보이며 가는 쪽을 바라봐 추격 방향이 읽힘). 다 가면 멀리서 도약으로 다시 들어온다."""
        if self._move_t < 1.0:
            return
        if self.retreat_path and self.state_left > 0.0:
            c, r = self.retreat_path[0]
            if can_place(c, r):
                self.retreat_path.popleft()
                self._step(c - self.col, r - self.row, config.SPIDER_RETREAT["speed"])
                return
        self.retreat_path.clear()
        if self.distance_to(player_tile) >= config.SPIDER_RETREAT["reengage"]:
            self._start_leap(player_tile, reentry=True)
        else:
            self._rest(0.3)

    # ----- 다리 -----
    def _body_world(self) -> tuple[float, float]:
        vc, vr = self.visual_position
        t = config.LOGICAL_TILE_SIZE
        ox, oy = self._body_offset()
        jx, jy = self.charge.shock_jitter if self.alive else (0, 0)  # 감전: 몸이 파르르 떨림 (발은 디딘 채)
        return (vc + self.width / 2) * t + ox + jx, (vr + self.height / 2) * t + oy + jy

    def _body_offset(self) -> tuple[float, float]:
        """몸이 실리는 만큼 (원본 픽셀, 발은 디딘 채 몸만): 앞발 예고 때 뒤로 젖히며 든 발 쪽으로 기울고,
        내려꽂을 때 앞으로 확 실렸다 돌아옴 (2026-11-21 사용자: 공격 모션에 생동감이 없음). 거미줄 준비 때 뒤로 버텼다 뱉으며 튕김."""
        if self.state == DEAD and self.dead_time < DEATH_FLIP:
            # 맞은 쪽으로 휘청이다 뒤집힘 (발은 디딘 채 몸만)
            k = math.sin(math.pi * min(1.0, self.dead_time / DEATH_FLIP))
            dx, dy = self.last_hit_dir
            return dx * 9.0 * k, dy * 9.0 * k
        fwd = lat = 0.0
        if self.pattern == CLAW and self.state in (WINDUP, RECOVER):
            if self.state == WINDUP:
                p = self.claw_raise_progress
                fwd -= 5.0 * p
                lat += 4.0 * p * self.claw_side
            if self.claw_strike_left > 0.0:
                q = 1.0 - self.claw_strike_left / CLAW_STRIKE_TIME
                kick = math.sin(math.pi * min(1.0, q * 1.6)) if q < 0.62 else 0.0
                fwd += 11.0 * kick
                lat += 5.0 * kick * self.struck_side
        elif self.pattern in (WEB_WIDE, WEB_LINE) and self.state == WINDUP:
            fwd -= 6.0 * self.windup_progress
        if self.spit_left > 0.0:
            fwd += 8.0 * math.sin(math.pi * (1.0 - self.spit_left / SPIT_TIME))
        if fwd == 0.0 and lat == 0.0:
            return 0.0, 0.0
        x, y = local_to_world(0.0, 0.0, self.facing, fwd, lat)
        return x, y

    def _leg_pose(self) -> LegPose:
        pose = LegPose()
        state = self.state
        if state == DORMANT:
            pose.tuck, pose.height = 0.9, 3.0  # 돌바닥 위장: 다리를 오므리고 납작하게
        elif state == WAKING:
            p = self.wake_progress
            pose.tuck, pose.height = 0.9 * (1 - p), 3.0 + (config.SPIDER_BODY_HEIGHT - 3.0) * p
        elif state == DEAD:
            self._death_pose(pose)
        elif state == STUNNED:
            pose.spread, pose.height = 1.15, 4.0  # 다리가 벌어지며 배를 깔고 주저앉음
        elif state == AIR:
            pose.air = self.air_height
            pose.spread = 1.1  # 덮치듯 다리를 쫙 벌림
        elif state == WINDUP and self.pattern == LEAP:
            p = self.windup_progress
            pose.height = config.SPIDER_BODY_HEIGHT - 5.0 * p  # 몸을 낮추고 뒷다리를 접음
            pose.spread = 1.0 + 0.1 * p
        elif state == WINDUP and self.pattern == WEB_WIDE:
            pose.height = config.SPIDER_BODY_HEIGHT - 4.0 * self.windup_progress  # 몸을 낮춤 (입을 크게)
        elif state == WINDUP and self.pattern == WEB_LINE:
            pose.height = config.SPIDER_BODY_HEIGHT + 3.0 * self.windup_progress  # 머리를 듦
        elif state == RECOVER and self.pattern == LEAP:
            p = 1.0 - max(0.0, self.state_left) / config.SPIDER_LEAP["recover"]
            pose.height = config.SPIDER_BODY_HEIGHT - 4.0 * (1 - p)  # 착지 충격으로 눌렸다 일어남
        if self.pattern == CLAW and state in (WINDUP, RECOVER):
            keys_up, keys_down = CLAW_KEYS[self.claw_pair]
            if state == WINDUP and self.claw_raise_progress > 0.0:  # 드는 다리: 번쩍 들어 뒤로 젖혀 버팀, 몸 앞쪽을 살짝 쳐듦
                p = self.claw_raise_progress
                fx, lx, hz = _keyframe(keys_up, p)
                if p > 0.6:  # 치기 직전 버티며 파르르 떪
                    hz += 1.5 * math.sin(self.time * 70.0)
                pose.raised[self._claw_leg(self.claw_side)] = (fx, lx, hz)
                pose.height += 5.0 * p
            if self.claw_strike_left > 0.0:  # 방금 친 다리: 앞으로 내려꽂음, 몸이 앞으로 실림
                q = 1.0 - self.claw_strike_left / CLAW_STRIKE_TIME
                pose.raised[self._claw_leg(self.struck_side)] = _keyframe(keys_down, q)
                pose.height -= 3.0 * (1.0 - q)
        return pose

    @property
    def side_view(self) -> bool:
        return self.view in ("east", "west")

    @property
    def spin_angle(self) -> float:
        """죽음: 몸 그림 그대로 화면 안에서 돌아 넘어가는 각 (라디안, 반시계 +). 다리도 같은 중심·같은 각
        (2026-11-21 사용자: 굴릴 때 얼굴·다리 길이가 달라짐 → 모든 방향에서 그림을 그대로 돌림).
        옆을 볼 때는 앞에서 맞으면 뒤로·뒤에서 맞으면 앞으로, 앞뒤를 볼 때는 맞은 쪽(화면 좌우)으로 넘어감."""
        if self.state != DEAD:
            return 0.0
        u = self.flip_progress
        u = u * u * (3 - 2 * u)  # 천천히 기울다 털썩
        dx, dy = self.last_hit_dir
        if self.side_view:
            fx, fy = self.facing
            backward = dx * fx + dy * fy <= 0  # 앞에서 맞음 → 뒤로 넘어감
            sign = 1.0 if backward else -1.0  # 오른쪽을 볼 때 뒤로 넘어가면 반시계
            if self.view == "west":
                sign = -sign
        else:
            sign = 1.0 if dx < 0 else -1.0  # 오른쪽으로 밀리면 시계 방향(윗부분이 오른쪽으로)
        return sign * math.pi * u

    @property
    def death_fade(self) -> float:
        """죽음: 부서지며 사라지는 정도 0~1 (몸 그림 투명도·다리 픽셀 흩어짐이 같은 시간표)."""
        if self.state != DEAD:
            return 0.0
        return max(0.0, min(1.0, (self.dead_time - DEATH_CRUMBLE) / 0.4))

    def _death_pose(self, pose: LegPose) -> None:
        """죽음 동작의 다리: 휘청(허우적) → 몸과 함께 옆으로 굴러 뒤집힘(다리가 몸에 붙어 같이 돎) → 하늘로 오그린 채
        파르르 떨다 멈춤 → 부서지며 몸으로 말려 들어감 (2026-11-21 사용자: 다리와 같이 뒤집히는 느낌이 없음)."""
        t = self.dead_time
        h = config.SPIDER_BODY_HEIGHT
        if t < DEATH_STAGGER:
            u = t / DEATH_STAGGER
            pose.height = h - 3.0 * u
            pose.spread = 1.0 + 0.12 * math.sin(u * math.pi * 3)  # 허우적
            return
        pose.spin = self.spin_angle
        pose.fade = self.death_fade
        crumble = max(0.0, min(1.0, (t - DEATH_CRUMBLE) / (config.SPIDER_DEATH_TIME - DEATH_CRUMBLE)))
        pose.carry_blend = min(1.0, (t - DEATH_STAGGER) / 0.15)  # 디뎌 있던 자리에서 몸에 붙은 자리로 부드럽게
        if t < DEATH_FLIP:
            u = self.flip_progress
            pose.height = h - 3.0 * (1 - u) + 10.0 * math.sin(math.pi * u)  # 휘청 끝 높이에서 이어서, 넘어가며 살짝 들림
            pose.carry = 0.5 * u  # 넘어가며 다리를 조금 오그림
            amp = 6.0 * u
        else:
            pose.height = h
            pose.carry = 0.5 + 0.4 * crumble  # 하늘로 오그린 채, 부서질 때 몸으로 말려 들어감
            amp = 6.0 * math.exp(-(t - DEATH_FLIP) * 2.4)  # 떨림이 잦아듦 (넘어갈 때의 버둥거림에서 끊기지 않고)
        for leg in range(8):
            pose.flail[leg] = amp * math.sin(t * 24.0 + leg * 1.7)

    def _update_legs(self, dt: float) -> None:
        self.claw_strike_left = max(0.0, self.claw_strike_left - dt)
        self.spit_left = max(0.0, self.spit_left - dt)
        t = config.LOGICAL_TILE_SIZE
        moving = self._move_t < 1.0 and self.state not in (AIR,)
        if moving:
            vx = (self.col - self._move_from[0]) * self._move_speed * t
            vy = (self.row - self._move_from[1]) * self._move_speed * t
        else:
            vx = vy = 0.0
        self.legs.update(dt, self._body_world(), self.facing, self._leg_pose(), (vx, vy))

    # ----- 그리기 -----
    def warning_color(self, pattern: str | None = None) -> tuple[int, int, int]:
        faint, strong = config.COLOR_WARN[WARN_KIND[pattern or self.pattern]]
        if self.state == AIR:
            p = 1.0 - max(0.0, self.state_left) / config.SPIDER_LEAP["lock_before"]
            return _lerp_color(faint, strong, max(0.0, min(1.0, p)))
        return _lerp_color(faint, strong, self.claw_raise_progress if self.pattern == CLAW else self.windup_progress)

    def draw_warning(self, renderer, grid: Grid) -> None:
        """예고 칸 (바닥): 앞발 빨강, 거미줄 상아색, 도약은 착지 자리가 고정된 뒤 노랑. 도약 그림자는 착지 칸에."""
        if self.state in (WINDUP, AIR) and self.target_tiles:
            color = self.warning_color()
            for col, row in self.target_tiles:
                renderer.fill_tile(grid, col, row, color, inset=2)
        if self.state == AIR or (self.state == WINDUP and self.pattern == LEAP):
            self._draw_leap_shadow(renderer, grid)

    def _draw_leap_shadow(self, renderer, grid: Grid) -> None:
        """착지 예고 그림자: 처음엔 작고 옅다가 떨어질수록 커지고 짙어짐. 자리가 고정되면 테두리가 깜빡임 (회피 시점)."""
        s = config.RENDER_SCALE
        cx, cy = grid.tile_to_pixel(*self.leap_target)
        p = self.air_progress if self.state == AIR else 0.0
        if self.leap_locked:  # 고정되면 내려앉을 몸 자리 가운데
            cx = grid.origin_x + (self.leap_landing[0] + self.width / 2) * grid.tile_size
            cy = grid.origin_y + (self.leap_landing[1] + self.height / 2) * grid.tile_size
        rx = (8 + 36 * p) * s
        ry = rx * 0.45
        alpha = 0.15 + 0.5 * p
        _fill_ellipse_shade(renderer, cx, cy, rx, ry, alpha)
        if self.leap_locked and int(self.time * 16) % 2 == 0:
            color = config.COLOR_WARN["unparryable"][1]
            steps = 28
            for k in range(steps):
                a = 2 * math.pi * k / steps
                x, y = cx + math.cos(a) * (rx + s), cy + math.sin(a) * (ry + s)
                renderer.fill_rect(x - s / 2, y - s / 2, x + s / 2, y + s / 2, color)

    def draw(self, renderer, grid: Grid) -> None:
        s = config.RENDER_SCALE
        bx, by = self._body_world()
        ox, oy = grid.origin_x, grid.origin_y
        ground_x, ground_y = ox + bx * s, oy + by * s  # 몸 가운데 바로 밑 바닥 (화면)
        if self.state == DEAD and self.dead_time > config.SPIDER_DEATH_TIME:
            return
        # 몸 밑 그림자 (공중이면 작게)
        shrink = 1.0 - 0.5 * min(1.0, self.air_height / config.SPIDER_LEAP["height"])
        _fill_ellipse_shade(renderer, ground_x, ground_y - 2 * s, 38 * s * shrink, 12 * s * shrink,
                            config.COLOR_SPIDER_SHADOW_ALPHA * (1.0 - min(1.0, max(0.0, self.dead_time - DEATH_CRUMBLE) / 0.5)))
        look = self.charge.shock_look if self.alive else None
        leg_colors = None
        if look == BLACK:  # 감전: 검은 그림자에 밝은 다리 속 뼈대 (2026-11-21 사용자: 감전당할 때 거미 내부도)
            leg_colors = {k: (10, 8, 14) for k in config.COLOR_SPIDER_LEG}
            leg_colors["xray"], leg_colors["xray_glow"] = config.SPIDER_XRAY_LIGHT
        elif look == WHITE:  # 흰 그림에 진한 다리 속 뼈대
            leg_colors = {k: (255, 255, 255) for k in config.COLOR_SPIDER_LEG}
            leg_colors["xray"], leg_colors["xray_glow"] = config.SPIDER_XRAY_DARK
        elif self.flash_left > 0.0:
            leg_colors = {k: (255, 255, 255) for k in config.COLOR_SPIDER_LEG}
        bottom = ground_y  # 불·번개 기준 (몸 밑 바닥 가운데)
        draw_burn(renderer, self.flames, ground_x, bottom, behind=True)
        pose = self.legs.pose
        # 몸 뒤 다리 → 몸 → 몸 앞 다리 (반 넘게 넘어가면 하늘로 향한 다리가 몸 앞). 다리는 몸과 같은 시간표로 흩어지며 사라짐
        _draw_runs(renderer, self.legs.pixels(True, leg_colors), ox, oy, s)
        self._draw_body(renderer, ground_x, ground_y, look)
        _draw_runs(renderer, self.legs.pixels(False, leg_colors), ox, oy, s)
        draw_burn(renderer, self.flames, ground_x, bottom, behind=False)
        draw_static(renderer, self.static, ground_x, bottom, self.charge.dark_look, self.charge.plasma_look)
        if look in (BLACK, WHITE):  # 몸속은 번개 섬광 위에 한 번 더 (방전이 터지는 순간에도 심장이 보이게)
            self._draw_xray(renderer, ground_x, ground_y, look)
        if self.state == DEAD:
            return
        bar_top = ground_y + (self.legs.pose.height + self.legs.pose.air + 40) * s
        if self.state == STUNNED:
            draw_stun_stars(renderer, ground_x, bar_top - 2 * s, s, self.stun_time)
            bar_top += config.STUN_BAR_LIFT * s
        if self.aggro_mark_age >= 0.0:
            draw_aggro_mark(renderer, self.aggro_mark_age, ground_x, bar_top + 12 * s)
        tile = grid.tile_size
        if self.state != DORMANT:
            renderer.fill_rect(ground_x - 22 * s, bar_top, ground_x + 22 * s, bar_top + 3 * s, config.COLOR_BAR_BACK)
            renderer.fill_rect(ground_x - 22 * s, bar_top, ground_x - 22 * s + 44 * s * self.hp / config.SPIDER_MAX_HP,
                               bar_top + 3 * s, config.COLOR_DUMMY_HP)
            renderer.fill_rect(ground_x - 22 * s, bar_top - 3 * s, ground_x + 22 * s, bar_top - 1 * s, config.COLOR_BAR_BACK)
            renderer.fill_rect(ground_x - 22 * s, bar_top - 3 * s, ground_x - 22 * s + 44 * s * self.posture.value,
                               bar_top - 1 * s, config.COLOR_POSTURE)
            draw_charge_bar(renderer, self.charge.bar_value, ground_x, bar_top - 6 * s, 22 * s, dark=self.charge.dark_look, plasma=self.charge.plasma_look)
        for popup in self.popups:
            rise = popup.age / config.DAMAGE_POPUP_TIME * config.DAMAGE_POPUP_RISE * tile
            renderer.draw_text(ground_x - 6 * s, bar_top + 18 * s + rise, str(popup.amount), popup.color, popup.size)

    def _draw_xray(self, renderer, ground_x: float, ground_y: float, look) -> None:
        """감전: 몸속(균열 심장·핏줄·실샘·신경·독샘)이 엑스레이처럼 비침. 검은 그림자에는 밝게, 흰 그림에는 진하게."""
        s = config.RENDER_SCALE
        pose = self.legs.pose
        view = "east" if self.view == "west" else self.view
        path = config.SPIDER_IMAGE_DIR / f"xray_{view}_{'light' if look == BLACK else 'dark'}.png"
        w, h = _image_size(self.body_sprite_path())
        renderer.draw_image_rotated(str(path), ground_x, ground_y + (pose.height + pose.air) * s, w * s, h * s, 0.0,
                                    self.view == "west")

    def body_sprite_path(self, look: str | None = None) -> str:
        view = "east" if self.view == "west" else self.view
        suffix = {BLACK: "_black", WHITE: "_white"}.get(look, "")
        return str(config.SPIDER_IMAGE_DIR / f"body_{view}{suffix}.png")

    def _draw_body(self, renderer, ground_x: float, ground_y: float, look) -> None:
        s = config.RENDER_SCALE
        pose = self.legs.pose
        y = ground_y + (pose.height + pose.air) * s
        flip = self.view == "west"
        path = self.body_sprite_path(look)
        scale_y = 1.0
        opacity = 1.0
        if self.state == DEAD:
            # 몸 그림 그대로 화면 안에서 돌아 넘어감 (다리도 같은 중심·같은 각이라 얼굴·다리 길이가 바뀌지 않음)
            w, h = _image_size(path)
            renderer.draw_image_rotated(path, ground_x, y, w * s, h * s, math.degrees(self.spin_angle), flip,
                                        opacity=1.0 - self.death_fade)
            return
        w, h = _image_size(path)
        renderer.draw_image_rotated(path, ground_x, y, w * s, max(1, round(h * s * scale_y)), 0.0, flip, opacity=opacity)
        view = "east" if self.view == "west" else self.view
        if self.alive and self.charge.glow > 0.0 and look not in (BLACK, WHITE):  # 방전 직전: 안의 전기가 모이며 몸이 파랗게 달아오름 (검은·흰 그림일 때는 속이 가리지 않게 빼고)
            dark = self.charge.rim_suffix  # 검은 번개는 보라로 달아오름
            renderer.draw_image_rotated(str(config.SPIDER_IMAGE_DIR / f"shock_{view}_charge{dark}.png"), ground_x, y,
                                        w * s, h * s, 0.0, flip, opacity=min(1.0, self.charge.glow))
        if self.alive and self.charge.shock_rim:  # 감전: 몸을 감싼 전기 테두리가 깜빡임
            dark = self.charge.rim_suffix
            renderer.draw_image_rotated(str(config.SPIDER_IMAGE_DIR / f"shock_{view}_rim{dark}.png"), ground_x, y,
                                        w * s, h * s, 0.0, flip)
        if self.flash_left > 0.0 and look not in (BLACK, WHITE):  # 맞으면 하얗게 번쩍 (평소 look 은 NORMAL)
            renderer.draw_image_rotated(self.body_sprite_path(WHITE), ground_x, y, w * s, h * s, 0.0, flip)


_SIZES: dict[str, tuple[int, int]] = {}


def _image_size(path: str) -> tuple[int, int]:
    """몸 그림 원본 크기 (그리기 전에 한 번만 읽음). 못 읽으면 기본 크기."""
    if path not in _SIZES:
        try:
            with open(path, "rb") as fp:
                head = fp.read(24)
            _SIZES[path] = struct.unpack(">II", head[16:24])
        except OSError:
            _SIZES[path] = (44, 36)
    return _SIZES[path]


def _draw_runs(renderer, runs, ox: float, oy: float, s: int) -> None:
    for x0, x1, y, color in runs:
        renderer.fill_rect(ox + x0 * s, oy + y * s, ox + (x1 + 1) * s, oy + (y + 1) * s, color)


def _fill_ellipse_shade(renderer, cx: float, cy: float, rx: float, ry: float, alpha: float) -> None:
    """반투명 검은 타원 (가로 줄로 채움, 원본 픽셀 단위)."""
    s = config.RENDER_SCALE
    rows = max(1, int(ry / s))
    for k in range(-rows, rows + 1):
        y = cy + k * s
        half = rx * math.sqrt(max(0.0, 1 - (k * s / ry) ** 2)) if ry > 0 else 0
        half = round(half / s) * s
        if half > 0:
            renderer.fill_shade(cx - half, y, cx + half, y + s, alpha)
