"""주인공 이동 확인용 장면.

- 글자 맵 파일(config.FIELD_MAP_PATH)의 칸 맵 위에서 주인공을 상하좌우 4방향으로 움직인다.
- 벽 칸으로는 들어갈 수 없다 (game/physics/collision.py). 벽은 타일 그림이 생기기 전까지 단색 칸으로 그린다.
- 맵의 `D` 칸에 연습용 허수아비를 세운다. 허수아비 칸도 지나갈 수 없다.
- 주인공이 낸 공격(Strike)을 칸 단위로 판정해 닿는 칸의 허수아비·골렘에게 피해를 준다 (벽 너머는 맞지 않음).
- 맵의 `G` 칸에 골렘(1×2)을 둔다. 골렘이 낸 공격(EnemyAttack)은 주인공이 받는다 (패링·회피 무적·점프 판정은 Player).
  ① 내려찍기가 패링당하면 골렘의 패링 게이지가 찬다.
- 맵의 `S` 칸에 균열 거미(2×1)를 둔다 (2026-11-21). 거미가 깐 거미줄(WebField)은 장면이 갖고, 그 위의 주인공은 느려지고
  일자 거미줄에 맞으면 묶인다. 골렘·거미를 합쳐 monsters 로 다룬다 (어그로는 한 번에 한 마리).
- 맵의 `H` 칸에 무너진 방패병(1×2)을 둔다 (2026-11-21). 정면에서 친 공격은 방패가 막고 (blocks), 방패 돌진에 맞으면
  돌진 길의 옆으로 튕겨 나간다 (_knock_aside, 벽·몬스터를 넘지 않음). 내려찍기 충격파는 점프로만 넘는다.
- 맵의 `^` 가시 함정, `A` 도끼 함정 (2026-11-29). 함정은 주인공만 친다 (game/combat/traps.py).
- 맵이 화면보다 크므로 카메라가 주인공을 따라간다. 카메라 위치는 grid 의 원점(origin)으로 반영한다.

이 모듈은 pico2d 를 import 하지 않는다. 그리기는 전달받은 renderer 로만 한다.
"""
from __future__ import annotations

import json
import math
import os
import random

from game import config
from game.input.input_state import Action, InputState
from game.combat.enemy_attack import HIT, PARRIED
from game.combat.strike import attack_tiles
from game.combat.training_dummy import TrainingDummy
from game.combat.traps import ArrowTrap, AxeTrap, BoulderTrap, FlameVent, SpikeTrap, TeslaPair, pair_teslas
from game.combat.traps3 import CrumbleFloor, Crusher, SawBlade
from game.audio.sounds import SoundQueue, monster_sounds
from game.combat.web import WebField
from game.effects.effect import ScreenShake, SpriteEffect
from game.enemies.aggro import AggroTracker
from game.enemies.golem import Golem
from game.enemies.miner import Miner
from game.enemies.sentinel import Sentinel
from game.enemies.spider import Spider
from game.physics.collision import can_enter
from game.ui.inventory_panel import InventoryPanel
from game.scenes.door_draw import draw_doors
from game.scenes.trap_draw import (draw_trap_floor, draw_trap_projectiles, draw_trap_walls, draw_traps3_floor,
                                   trap_actors, traps3_actors)
from game.player.death import BANNER, DeathSequence
from game.player.facing import Facing
from game.player.player import Player, parry_spark_point
from game.player.inventory import Potion, Rune, Sword
from game.world.camera import Camera
from game.world.chest import Chest
from game.world.grid import Grid
from game.world.tile_map import TileMap


def pair_offset(wave: float, period: float, col: int, row: int, split: float = 0.5) -> float:
    """함정 박자 (2026-12-04 사용자: 둘씩 붙은 도끼·화살을 더 어긋나게 해 사이로 피하게): 같은 묶음(미로 한 칸, MAZE_CELL) 안에서 바로 옆에 붙은
    두 함정은 (col + row) 홀짝이 달라 주기의 split 만큼 어긋나고, 묶음이 멀어질수록 wave 초씩 늦어 물결처럼 이어짐.
    화살은 반 주기(번갈아 쏨), 진자 도끼는 4분의 1 주기 (반 주기면 두 날이 가운데를 동시에 지나감 → 한 날이 가운데일 때 다른 날은 끝)."""
    cell = config.MAZE_CELL
    block = (col - 1) // cell + (row - 1) // cell
    return wave * cell * block + period * split * ((col + row) % 2)


def load_torches(path: str) -> dict | None:
    """맵 그림을 만들 때 내보낸 횃불 자리 (없으면 None)."""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fp:
        return json.load(fp)


def torch_glow_opacity(time: float, index: int) -> float:
    """횃불 빛 고리 불투명도: 빠르기가 다른 두 사인파를 섞어 불규칙하게 깜빡임 (횃불마다 박자가 다름)."""
    phase = index * 1.7
    swing = 0.6 * math.sin(time * 7.3 + phase) + 0.4 * math.sin(time * 12.9 + phase * 2.3)
    return max(0.0, min(1.0, config.MAP_TORCH_GLOW_BASE + config.MAP_TORCH_GLOW_SWING * swing))



def monster_kind(monster) -> str:
    """몬스터 종류 이름 (golem, spider, sentinel, miner): 클래스에 kind 가 있으면 그것, 없으면 클래스 이름."""
    return getattr(monster, "kind", type(monster).__name__.lower())



_HUD_META: dict | None = None


def _hud_meta() -> dict:
    """HUD 조각 크기·안쪽 칸 (assets/images/hud/hud.json). 없으면 빈 dict (예전 막대로 그림)."""
    global _HUD_META
    if _HUD_META is None:
        import json
        path = config.HUD_DIR / "hud.json"
        _HUD_META = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return _HUD_META

class FieldScene:
    def __init__(self, grid: Grid | None = None, tile_map: TileMap | None = None, map_path=None,
                 respawn: bool = True, lock_exit: bool = False) -> None:
        """grid 를 주지 않으면 맵 크기로 만든다 (2026-11-30 스테이지: 방마다 크기가 다름).
        map_path: 읽을 맵 파일 (기본 config.FIELD_MAP_PATH). respawn: 죽은 몬스터가 다시 나타나는지 (스테이지 방은 False).
        lock_exit: 몬스터가 모두 죽을 때까지 다음 방 문(>)이 닫혀 있음 (마지막 방)."""
        map_path = map_path or config.FIELD_MAP_PATH
        self.map_path = map_path
        # 바탕 그림은 맵 파일에 짝지은 것만 쓴다 (테스트 등에서 맵을 직접 넘기면 단색 네모로 그림)
        self.map_background = config.map_background_path(map_path) if tile_map is None else None
        self.map_walltop = config.map_walltop_path(map_path) if tile_map is None else None
        self.torches = load_torches(config.map_torches_path(map_path)) if tile_map is None else None
        self.time = 0.0  # 장면이 흐른 시간 (횃불 불꽃·빛 깜빡임)
        self.inventory_panel = InventoryPanel()  # Tab 인벤토리 (스테이지는 방마다 같은 창을 넘겨 줌)
        self.hp_lag: float | None = None  # HUD: 방금 잃은 체력 잔상 (맞은 뒤 잠깐 머물다 줄어듦)
        self.hp_lag_hold = 0.0
        self.tile_map = tile_map or TileMap.load(map_path)
        if grid is None:
            grid = Grid(self.tile_map.cols, self.tile_map.rows, config.RENDER_TILE_SIZE)
        self.grid = grid
        self.lock_exit = lock_exit
        self.door_request: str | None = None  # 이번 프레임에 밟은 문 ("back" / "next"), 스테이지가 읽음
        if (self.tile_map.cols, self.tile_map.rows) != (grid.cols, grid.rows):
            raise ValueError(f"맵 크기 {self.tile_map.cols}×{self.tile_map.rows} 가 격자 {grid.cols}×{grid.rows} 와 다릅니다.")
        start = self.tile_map.player_start or self._default_start()
        self.dummies = [TrainingDummy(col, row) for col, row in self.tile_map.dummies]
        self.chests = [Chest(col, row, kind) for col, row, kind in self.tile_map.chests]  # 상자 (2026-12-04)
        self.loot_fx: list[dict] = []  # 상자에서 튀어나와 가방으로 날아가는 아이템 (그림)
        self.chest_rng = random.Random()
        self.fx_clock = 0.0  # 그림용 시계 (G 표시가 위아래로 까딱임)
        self.respawn = respawn
        self._spawn_monsters()
        spike = config.TRAP_SPIKE
        self.spikes = [SpikeTrap(c, r, spike["offset"] * ((c + r) % 2)) for c, r in self.tile_map.spikes]
        # 박자 물결 (2026-11-30 1스테이지 미로): 같은 종류 함정은 자리(col + row)마다 조금씩 늦게 작동해 줄지어 놓으면 물결처럼 이어짐
        wave = config.TRAP_WAVE
        axe_period = config.TRAP_AXE["period"]
        self.axes = [AxeTrap(c, r, pair_offset(wave["axe"], axe_period, c, r, 0.25), is_wall=self.tile_map.is_wall)
                     for c, r in self.tile_map.axes]
        # 함정 2차 (2026-11-30): 화살 발사 벽 L · 불길 분출구 F · 바위 구멍 K + 압력판 O · 전기 기둥 T 한 쌍 (모두 주인공만 맞음)
        wall = self.tile_map.is_wall
        arrow_period = config.TRAP_ARROW["period"]
        self.arrow_traps = [ArrowTrap(c, r, wall, pair_offset(wave["arrow"], arrow_period, c, r))
                            for c, r in self.tile_map.arrow_slits]
        self.flame_vents = [FlameVent(c, r, wall, wave["flame"] * (c + r)) for c, r in self.tile_map.flame_vents]
        self.boulder_traps = [BoulderTrap(c, r, wall) for c, r in self.tile_map.boulder_holes]
        self.tesla_pairs = [TeslaPair(a, b, frozenset(self.tile_map.rails), wall)
                            for a, b in pair_teslas(self.tile_map.teslas, wall)]
        # 함정 3차 (2026-12-04): 내려찍는 천장 블록 X · 돌아다니는 톱날 Z · 무너지는 바닥 V (모두 주인공만)
        self.crushers = [Crusher(c, r, wave["crusher"] * (c + r)) for c, r in self.tile_map.crushers]
        self.saws = [SawBlade(c, r, wall, wave["saw"] * (c + r)) for c, r in self.tile_map.saws]
        self.crumbles = [CrumbleFloor(c, r) for c, r in self.tile_map.crumbles]
        self._crumble_tiles = {f.tile for f in self.crumbles}
        self.safe_tile: tuple[int, int] | None = None  # 무너지는 바닥 밖에서 마지막으로 선 칸 (떨어지면 여기로)
        self.webs = WebField()  # 균열 거미가 깐 바닥 거미줄·날아가는 일자 거미줄
        self.aggro = AggroTracker()
        self.player = Player(grid, *start, can_enter=self.can_enter)
        # 죽으면 다시 서는 자리 (2026-12-04 사망): 처음은 시작 자리, 스테이지는 들어온 문 앞 (Stage._arrive 가 바꿈)
        self.entry: tuple[int, int, Facing] = (*start, self.player.facing)
        self.death: DeathSequence | None = None  # 주인공이 쓰러져 부활을 기다리는 동안
        self.camera = Camera(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, grid.width_px, grid.height_px)
        self.effects: list[SpriteEffect] = []  # 재생 중인 이펙트 (그리기 전용)
        self.drain_motes: list[list[float]] = []  # 검은 번개로 흡수한 생명 [시작 col, row, 나이, 굽음] (2026-12-04)
        self.heal_popups: list[list[float]] = []  # 회복 숫자 [양, 나이]
        self.rng_fx = random.Random()  # 그림용 무작위 (흡수 알갱이)
        self.plasma_bolts: list[list[float]] = []  # 플라즈마 큰 번개 [col, row, 나이, 모양 씨앗] (2026-12-04)
        self.plasma_sparks: list[list[float]] = []  # 큰 번개 불티 [col, row, vx, vy, 나이, 수명] (칸/초)
        self.plasma_scorches: list[list[float]] = []  # 큰 번개가 그을린 바닥 [col, row, 나이, 씨앗]
        self.sounds = SoundQueue()  # 이번 프레임에 난 효과음 (재생은 game/render/sound_player.py, 2026-12-01)
        self.shake = ScreenShake()
        self._follow_player()

    @property
    def bgm_path(self):
        """이 방의 배경음 (없으면 None). 시험 방 하나로 돌릴 때는 지하 미궁 배경음."""
        return config.BGM_PATH

    @property
    def loops(self) -> dict:
        """지금 계속 울려야 하는 반복 소리 → 그 소리가 나는 가장 가까운 칸 (재생기가 거리로 볼륨을 정함).
        불타는 소리: 주인공·몬스터·허수아비 중 불이 붙은 것 (2026-12-01 사용자가 구해 온 소리)."""
        burning = []
        if self.player.burn.burning:
            burning.append(self.player_tile)
        burning += [m.center for m in self.monsters if m.burn.burning and m.alive]
        burning += [(d.col + 0.5, d.row + 0.5) for d in self.dummies if d.burn.burning]
        px, py = self.player_tile
        near = lambda points: min(points, key=lambda p: (p[0] - px) ** 2 + (p[1] - py) ** 2)  # noqa: E731
        loops = {}
        if burning:
            loops["burning_loop"] = near(burning)
        if self.saws:  # 톱날 도는 소리 (가장 가까운 톱날, 2026-12-04)
            loops["saw_loop"] = near([s.center for s in self.saws])
        return loops

    @property
    def sound_is_wall(self):
        """소리를 가리는 칸 (벽 뒤 소리는 작게, 2026-12-04): 맵의 벽."""
        return self.tile_map.is_wall

    @property
    def player_tile(self) -> tuple[float, float]:
        """소리를 듣는 자리 (주인공이 보이는 칸, 칸 가운데 기준)."""
        col, row = self.player.mover.visual_position
        return col + 0.5, row + 0.5

    def _default_start(self) -> tuple[int, int]:
        """맵에 P 가 없을 때 주인공 자리: 예전 기본 칸이 바닥이면 거기, 아니면 문 앞·첫 바닥 칸 (스테이지 방은 문으로 들어옴)."""
        col, row = config.PLAYER_START_COL, config.PLAYER_START_ROW
        if self.tile_map.in_bounds(col, row) and not self.tile_map.is_wall(col, row):
            return col, row
        for door in [*self.tile_map.back_doors, *self.tile_map.next_doors]:
            return door
        return next((c, r) for r in range(self.tile_map.rows) for c in range(self.tile_map.cols)
                    if not self.tile_map.is_wall(c, r))

    # ----- 로직 -----
    def _spawn_monsters(self) -> None:
        """맵의 몬스터를 처음 상태로 세움 (주인공이 죽었다 부활할 때 그 방 몬스터도 다시, 2026-12-04).
        몬스터는 휴면으로 시작하고, 주인공은 한 번에 한 마리만 끈다 (2026-11-20 어그로 시스템)."""
        wall = self.tile_map.is_wall
        self.golems = [Golem(col, row, wall, dormant=True) for col, row in self.tile_map.golems]
        self.spiders = [Spider(col, row, wall, dormant=True) for col, row in self.tile_map.spiders]
        self.sentinels = [Sentinel(col, row, wall, dormant=True) for col, row in self.tile_map.sentinels]
        self.miners = [Miner(col, row, wall, dormant=True) for col, row in self.tile_map.miners]
        for monster in self.monsters:
            monster.respawns = self.respawn

    @property
    def monsters(self) -> list:
        """골렘·균열 거미·무너진 방패병·녹슨 곡괭이꾼 (공격 판정·어그로·감전을 함께 다룸)."""
        return [*self.golems, *self.spiders, *self.sentinels, *self.miners]

    @property
    def aggro_monsters(self) -> list:
        """어그로가 끌릴 수 있는 몬스터 (config.AGGRO_DISABLED_KINDS 종류는 빼서 휴면 그대로 — 테스트용)."""
        return [m for m in self.monsters if monster_kind(m) not in config.AGGRO_DISABLED_KINDS]

    @property
    def exit_locked(self) -> bool:
        """마지막 방: 몬스터가 하나라도 살아 있으면 다음 방 문이 닫혀 있음."""
        return self.lock_exit and any(m.alive for m in self.monsters)

    def can_enter(self, col: int, row: int) -> bool:
        """벽·허수아비가 있는 칸, 닫힌 문에는 들어갈 수 없다.
        몬스터와 주인공은 서로 통과한다 (2026-12-01 사용자: 몬스터와 캐릭터가 충돌되는데 통과되게)."""
        if self.exit_locked and (col, row) in self.tile_map.next_doors:
            return False
        return (can_enter(self.tile_map, col, row)
                and not any((d.col, d.row) == (col, row) for d in self.dummies))

    def _monster_can_place(self, monster, col: int, row: int, ignore_player: bool = False) -> bool:
        """몬스터의 왼쪽 아래 칸을 (col, row) 에 둘 수 있는지: 몸 칸이 모두 벽·허수아비·다른 몬스터가 없는 칸.
        주인공 칸은 막지 않음 (2026-12-01 사용자: 몬스터와 주인공은 서로 통과). ignore_player 는 예전 호출과 맞추려고 남김."""
        for c in range(col, col + monster.width):
            for r in range(row, row + monster.height):
                if not can_enter(self.tile_map, c, r):
                    return False
                if any((d.col, d.row) == (c, r) for d in self.dummies):
                    return False
                if any((c, r) in m.tiles for m in self.monsters if m is not monster):
                    return False
        return True

    def _golem_can_place(self, golem: Golem, col: int, row: int) -> bool:
        return self._monster_can_place(golem, col, row)

    def update(self, dt: float, input_state: InputState) -> None:
        self.time += dt
        self._update_hp_lag(dt)
        if self.death is not None:
            # 쓰러져 부활을 기다림: 세상(몬스터·함정)은 그대로 움직이고 (2026-12-04 사용자: 바로 멈춰 어색함),
            # 입력은 YOU DIED 판 넘기기에만 씀 (쓰러진 자리 옆 상자가 G 로 열리거나 인벤이 열리지 않게)
            self._update_death(dt, input_state)
            input_state = InputState()
        state0, hp0, locked0 = self.player.state, self.player.hp, self.exit_locked
        enchant0 = (self.player.enchant.active, self.player.enchant.pending)
        self.player.snare.slowed = self.webs.covers((self.player.col, self.player.row))  # 거미줄 위면 느려짐
        self.inventory_panel.update(input_state, self.player)  # 열린 동안 왼쪽 클릭은 창 조작 (공격 아님)
        if input_state.mouse_right_pressed and not self.inventory_panel.open:
            self._click_teleport(input_state.mouse_x, input_state.mouse_y)  # 분신을 오른쪽 클릭: 그 자리로 텔포
        self.player.update(dt, input_state)
        self._player_sounds(state0, enchant0)
        # 몬스터 소리: 이번 프레임 전 상태 (어그로가 깨우거나 맞아서 바뀌는 것까지 비교)
        before = {id(m): (m.state, getattr(m, "pattern", None)) for m in self.monsters}
        for shake in self.player.shake_requests:  # 검 속성이 다 차오른 순간 등
            self.shake.start(**shake)
        if self.player.discharge_requested:  # 검의 번개를 끔: 전기 게이지가 찬 상대가 모두 감전 (2026-11-20)
            for target in self.player_targets:
                target.discharge()  # 안의 전기가 모이기 시작 (잠시 뒤 터짐)
        if self.player.plasma_strike_requested:  # 플라즈마를 끔(납도): 찌릿찌릿하던 상대에게 위에서 큰 번개 (2026-12-04)
            struck = False
            for target in self.player_targets:
                if _target_alive(target) and target.charge.plasma_strike():
                    col, row = _target_center(target)
                    seed = self.rng_fx.randrange(1 << 20)
                    self.plasma_bolts.append([col, row, 0.0, seed])
                    self.plasma_scorches.append([col, row - 0.2, 0.0, seed])
                    for _ in range(36):  # 꽂힌 자리에서 사방으로 튀는 불티
                        a, v = self.rng_fx.uniform(0, 2 * math.pi), self.rng_fx.uniform(3.0, 9.0)
                        self.plasma_sparks.append([col, row - 0.2, math.cos(a) * v, math.sin(a) * v * 0.6 + 2.0, 0.0,
                                                   self.rng_fx.uniform(0.25, 0.55)])
                    self.sounds.emit("plasma_strike", col, row)  # 우르릉 쾅 (같은 날 사용자: 임팩트 있게)
                    struck = True
            if struck:
                self.shake.start(**config.PLASMA_BOLT_SHAKE)
        heavy = False
        if self.player.strikes:  # 칼을 휘두름: 같은 휘두르는 소리를 타마다 높낮이만 바꿔 (1타·2타 올려베기·3타 찌르기)
            step = self.player.combo.index
            heavy = step >= 2
            self.sounds.emit(("sword_swing1", "sword_swing2", "sword_thrust")[min(step, 2)])
        hit_suffix = "_heavy" if heavy else ""  # 3타로 맞히면 낮고 묵직한 타격음
        for strike in self.player.strikes:
            tiles = attack_tiles(strike, self.tile_map.is_wall)
            for dummy in self.dummies:
                if (dummy.col, dummy.row) in tiles and dummy.take_hit(strike.damage, strike.direction):
                    self.sounds.emit("hit_straw" + hit_suffix, dummy.col, dummy.row)
                    if strike.element in (config.BURN_ELEMENT, config.DARK_FLAME_ELEMENT):
                        dummy.ignite(strike.element == config.DARK_FLAME_ELEMENT)  # 불·다크플레임 칼: 불이 붙음
                    elif strike.element in config.CHARGE_ELEMENTS:
                        dummy.add_charge(strike.element == config.DRAIN_ELEMENT)  # 전기·검은 번개 칼: 게이지가 참
                    elif strike.element == config.PLASMA_ELEMENT and _target_alive(dummy):
                        dummy.charge.ignite_plasma()  # 플라즈마 칼: 찌릿찌릿 도트 (게이지는 도트가 채움)
            for monster in self.monsters:
                if not monster.tiles.intersection(tiles) or not self.can_touch(monster):
                    continue  # 어그로가 안 끌린 몬스터는 맞지 않음 (2026-12-04 사용자)
                if isinstance(monster, Sentinel) and monster.blocks((strike.col, strike.row)):
                    monster.on_blocked(strike.direction)  # 정면: 방패가 막음 (피해·불·전기 없음)
                    self.sounds.emit("guard_block", *monster.center)
                    self._aggro_hit(monster)
                    continue
                if monster.take_hit(strike.damage, strike.direction):
                    hard = monster_kind(monster) in ("golem", "sentinel")  # 돌·쇠는 딱딱한 소리
                    self.sounds.emit(("hit_stone" if hard else "hit_flesh") + hit_suffix, *monster.center)
                    self._aggro_hit(monster)  # 휴면 중에 맞으면 (끈 몬스터가 없을 때) 깨어나 끌림
                    if strike.element in (config.BURN_ELEMENT, config.DARK_FLAME_ELEMENT):
                        monster.ignite(strike.element == config.DARK_FLAME_ELEMENT)
                    elif strike.element in config.CHARGE_ELEMENTS:
                        monster.add_charge(strike.element == config.DRAIN_ELEMENT)
                    elif strike.element == config.PLASMA_ELEMENT and _target_alive(monster):
                        monster.charge.ignite_plasma()
        for dummy in self.dummies:
            dummy.update(dt)
        player_tile = (self.player.col, self.player.row)
        if not self.player.is_dead:  # 쓰러져 있는 동안은 새로 깨어나는 몬스터 없음
            self.aggro.update(player_tile, self.aggro_monsters)
        motion = self.player.mover.move_direction  # 넓은 거미줄이 앞을 내다봄 (서 있으면 (0, 0))
        for golem in self.monsters:
            can_place = (lambda c, r, m=golem: self._monster_can_place(m, c, r))
            if isinstance(golem, Spider):
                golem.update(dt, player_tile, can_place, motion,
                             lambda c, r, m=golem: self._monster_can_place(m, c, r, ignore_player=True))
                for tiles in golem.web_patches:
                    self.webs.add_patch(tiles, "wide")
                for start, direction, reach, offset in golem.web_shots:
                    self.webs.shoot(start, direction, reach, offset)
                for mouth, tiles, offset in golem.web_lobs:
                    self.webs.lob(mouth, tiles, offset)  # 넓은 거미줄 그물이 날아감 (떨어지면 바닥에 깔림)
            else:
                golem.update(dt, player_tile, can_place)
            spat = isinstance(golem, Spider) and bool(golem.web_shots or golem.web_lobs)
            for name in monster_sounds(monster_kind(golem), before[id(golem)], (golem.state, getattr(golem, "pattern", None)),
                                       bool(golem.attacks), bool(golem.effects), spat):
                self.sounds.emit(name, *golem.center)
            for attack in golem.attacks:
                result = self.player.receive_attack(attack)
                if attack.side_push != (0, 0):
                    if result == HIT:  # 방패 돌진: 돌진 길의 옆으로 튕겨 나감
                        self._knock_aside(attack)
                elif attack.knockback:
                    # 거미 도약: 몸 밖으로 밀려남 (맞았으면 knockback 칸 더, 피했어도 몸과 겹치지 않게 밖으로)
                    self._push_out(golem, attack.knockback if result == HIT else 0)  # 본체가 맞으면 그림자 분신이 모두 흩어짐 (분신은 맞지 않음)
                # 막지 못한 빨강·노랑 공격은 레이저 스택, 맞은 것은 세지 않음 (2026-11-18 사용자 결정)
                golem.on_attack_result(attack, result, self.player.last_perfect_dodge)
                if self.player.last_perfect_dodge:
                    golem.on_perfect_dodged(self.player.posture_damage_scale)  # 퍼펙트 회피당하면 패링 게이지가 찬다 (2026-11-18 사용자 요청)
                if result == PARRIED:
                    golem.on_parried(self.player.posture_damage_scale)  # 패링의 룬이면 게이지가 더 참
                    # 패링 성공: 칼이 막은 자리에서 노란 불꽃 (2026-11-17 사용자 요청)
                    point = parry_spark_point(self.player.col, self.player.row, self.player.facing)
                    self._start_effects([SpriteEffect(config.PARRY_SPARK_EFFECT, *point)])
            self._start_effects(golem.effects)
        self._update_drain(dt)
        self._potion_effects()
        self._update_chests(dt, input_state)
        self._plasma_zap_sounds()
        self._update_traps(dt)
        if self.webs.update(dt, self.tile_map.is_wall, (self.player.col, self.player.row),
                            not self.player.is_invincible):
            self.player.snare.root()  # 일자 거미줄에 맞음: 묶임 (회피하면 풀림)
        if any(target.burst_now for target in [*self.dummies, *self.monsters]):
            self.shake.start(**config.SHOCK_SHAKE)  # 모인 전기가 터지는 순간 화면이 짧게 흔들림
            self.sounds.emit("shock")
        self._update_effects(dt)
        self._follow_player()
        if self.player.hp < hp0:
            self.sounds.emit("player_hurt")
            self.note_player_hurt()  # HUD 잔상이 잠깐 머묾
        if self.player.is_dead:  # 체력이 0: 쓰러짐 → YOU DIED → 방 입구에서 부활 (2026-12-04 사용자 결정)
            if self.death is None:
                self._start_death()
            return
        if locked0 and not self.exit_locked:
            self.sounds.emit("door_open")  # 몬스터를 다 잡아 출구 쇠창살이 열림
        self.door_request = None  # 문 칸에 다 들어섰으면 스테이지에 알림
        if not self.player.mover.is_moving:
            if player_tile in self.tile_map.back_doors:
                self.door_request = "back"
            elif player_tile in self.tile_map.next_doors and not self.exit_locked:
                self.door_request = "next"

    def clone_at_screen(self, x: float, y: float):
        """화면 좌표 (x, y) 를 가리키는 그림자 분신 (발 칸부터 그림 높이만큼, 겹치면 앞(아래쪽 줄)의 것). 없으면 None."""
        tile = self.grid.tile_size
        hits = []
        for clone in self.player.clones.clones:
            left, bottom, right, _ = self.grid.tile_to_pixel_rect(clone.col, clone.row)
            if left <= x < right and bottom <= y < bottom + tile * config.SHADOW_TELEPORT["click_height"]:
                hits.append(clone)
        return min(hits, key=lambda c: c.row) if hits else None

    def _click_teleport(self, x: float, y: float) -> None:
        """분신 텔포 (2026-12-04 사용자 결정: 어둠 분신을 오른쪽 클릭하면 분신이 사라지고 그 자리로)."""
        clone = self.clone_at_screen(x, y)
        if clone is None:
            return
        if self.player.teleport_to_clone(clone.col, clone.row):
            self.sounds.emit("shadow_teleport")  # 주인공 소리라 거리와 상관없이
            self._follow_player()

    def _start_death(self) -> None:
        self.death = DeathSequence()
        self.aggro.target = None  # 끌던 몬스터의 어그로가 풀림 (부활하면 그 방 몬스터는 처음 상태)
        for monster in self.monsters:
            monster.calm = True  # 하던 공격만 마치고 쉼 (2026-12-04 사용자: 쓰러진 몸을 계속 공격해 어색함)
        self.inventory_panel.open = False
        self.door_request = None
        self.sounds.emit("player_death")

    def _update_death(self, dt: float, input_state: InputState) -> None:
        death = self.death
        phase0 = death.phase
        skip = any(input_state.was_pressed(a) for a in (Action.ATTACK, Action.JUMP, Action.INTERACT, Action.DODGE))
        death.update(dt, skip)
        if death.phase == BANNER and phase0 != BANNER:
            self.sounds.emit("you_died")
        if death.revive_now:
            self._revive()
        if death.done:
            self.death = None

    def _revive(self) -> None:
        """방 입구에서 부활: 그 방 몬스터·거미줄을 처음 상태로, 주인공은 체력 가득·잠깐 무적 (아무것도 잃지 않음).
        함정·상자(이미 연 상자는 열린 채)는 그대로."""
        self._spawn_monsters()
        self.aggro = AggroTracker()
        self.webs = WebField()
        self.effects = []
        self.drain_motes, self.plasma_bolts, self.plasma_sparks, self.plasma_scorches = [], [], [], []
        col, row, facing = self.entry
        self.player.revive(self.grid, col, row, facing, self.can_enter)
        self.hp_lag = None
        self.door_request = None
        self._follow_player()

    def _near(self, col: float, row: float) -> bool:
        """화면에 보일 만큼 가까운지 (멀리서 구르는 바위로 화면이 흔들리지 않게)."""
        return (abs(col - self.player.col) <= config.SCREEN_WIDTH / self.grid.tile_size / 2 + 1
                and abs(row - self.player.row) <= config.SCREEN_HEIGHT / self.grid.tile_size / 2 + 1)

    def can_touch(self, monster) -> bool:
        """주인공의 공격·마법이 닿는 몬스터 (2026-12-04 사용자: 어그로가 안 끌린 몬스터는 상호작용이 안 되게):
        끈 몬스터, 끈 몬스터가 없으면 휴면 몬스터 (때리면 깨어나 끌림). 다른 몬스터·제자리로 돌아가는 몬스터는 안 닿음."""
        if monster_kind(monster) in config.AGGRO_DISABLED_KINDS:
            return False
        if self.aggro.target is not None:
            return monster is self.aggro.target
        return monster.dormant

    @property
    def player_targets(self) -> list:
        """주인공의 방전·큰 번개·흡혈이 닿는 상대: 허수아비 + 끈 몬스터."""
        return [*self.dummies, *([self.aggro.target] if self.aggro.target is not None else [])]

    def _aggro_hit(self, monster) -> None:
        if monster_kind(monster) not in config.AGGRO_DISABLED_KINDS:
            self.aggro.on_hit(monster)

    def _push_out(self, monster, extra: int) -> None:
        """주인공이 몬스터 몸 칸 안에 있으면 몸 밖으로 밀어낸다 (2026-11-21 사용자: 도약에 맞으면 뒤로 밀려나게).
        몸 가운데에서 주인공 쪽(큰 축)으로, 몸을 벗어난 첫 빈 칸에서 extra 칸 더 (막히면 거기까지). 그쪽이 막히면 옆·반대쪽."""
        tile = (self.player.col, self.player.row)
        body = monster.tiles
        if tile not in body:
            return
        cx, cy = monster.center
        dx, dy = tile[0] + 0.5 - cx, tile[1] + 0.5 - cy
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            main = monster.facing  # 한가운데: 몬스터가 뛰어온 쪽으로 (뒤로) 밀림
        elif abs(dx) >= abs(dy):
            main = (1 if dx > 0 else -1, 0)
        else:
            main = (0, 1 if dy > 0 else -1)
        side = (main[1], main[0])
        for d in (main, side, (-side[0], -side[1]), (-main[0], -main[1])):
            c, r = tile
            while (c, r) in body:
                c, r = c + d[0], r + d[1]
            if not self.can_enter(c, r):
                continue
            for _ in range(extra):
                if not self.can_enter(c + d[0], r + d[1]):
                    break
                c, r = c + d[0], r + d[1]
            self.player.knockback_to(c, r)
            return

    def _trap_tile(self) -> tuple[int, int]:
        """함정 판정용 주인공 칸: 보이는 자리를 반올림한 칸. 논리적 칸은 이동·회피를 시작하자마자 도착 칸이 되어,
        회피(0.25초에 2칸)로 지나가는 중간 칸의 함정을 건너뛰었음 (2026-12-01 사용자: 회피 무적일 때 피해짐)."""
        col, row = self.player.mover.visual_position
        return round(col), round(row)

    def _update_traps(self, dt: float) -> None:
        """함정을 돌리고, 주인공이 위험한 칸에 있으면 친다 (점프·회피 판정은 Player.receive_attack).
        주인공 칸은 화면에서 실제로 있는 칸 (`_trap_tile`): 회피로 2칸을 지나갈 때 중간 칸의 함정도 밟음 (2026-12-01 사용자)."""
        tile = self._trap_tile()
        for spike in self.spikes:
            up0 = spike.phase[0]
            spike.update(dt)
            if spike.phase[0] != up0 and spike.phase[0] == "up":
                self.sounds.emit("spike_up", spike.col, spike.row)
            attack = spike.attack()
            if attack and tile in attack.tiles and self.player.receive_attack(attack, at=tile) == HIT:
                spike.has_hit = True
        for axe in self.axes:
            swing0 = axe.swing
            axe.update(dt, tile)
            if (swing0 < 0) != (axe.swing < 0):  # 날이 가운데를 지나감
                self.sounds.emit("axe_swing", axe.col, axe.row)
            attack = axe.attack()
            if attack and tile in attack.tiles and self.player.receive_attack(attack, at=tile) == HIT:
                axe.on_hit()
                self._knock_aside(attack, config.TRAP_AXE["knock_time"])  # 날이 가는 쪽으로 밀려남
        self._update_traps2(dt, tile)
        self._update_traps3(dt, tile)

    def _update_traps3(self, dt: float, tile) -> None:
        """함정 3차 (2026-12-04): 천장 블록(내려찍는 순간)·톱날(지나가는 칸, 옆으로 튕김)·무너지는 바닥(구멍에 떨어지면 되돌아감)."""
        for crusher in self.crushers:
            crusher.update(dt)
            if crusher.slammed:
                if self._near(crusher.col, crusher.row):
                    self.shake.start(**config.TRAP_CRUSHER_SHAKE)
                    self._start_effects([SpriteEffect(config.MINER_DUST_EFFECT, crusher.col + 0.5, crusher.row + 0.3)])
                self.sounds.emit("crusher_slam", crusher.col, crusher.row)
            attack = crusher.attack()
            if attack and tile in attack.tiles and self.player.receive_attack(attack, at=tile) == HIT:
                crusher.has_hit = True
        for saw in self.saws:
            saw.update(dt, tile)
            attack = saw.attack()
            if attack and tile in attack.tiles and self.player.receive_attack(attack, at=tile) == HIT:
                saw.on_hit()
                self._knock_aside(attack, config.TRAP_SAW["knock_time"])
        if tile not in self._crumble_tiles and self.can_enter(*tile):
            self.safe_tile = tile
        for floor in self.crumbles:
            floor.update(dt, tile if not self.player.is_dead else None)
            if floor.cracked:
                self.sounds.emit("floor_crack", floor.col, floor.row)
            if floor.collapsed:
                self.sounds.emit("floor_collapse", floor.col, floor.row)
                self._start_effects([SpriteEffect(config.MINER_DUST_EFFECT, floor.col + 0.5, floor.row + 0.4)])
            attack = floor.attack()
            if (attack and tile in attack.tiles and not self.player.falling
                    and self.player.receive_attack(attack, at=tile) == HIT):
                if self.safe_tile is not None:  # 떨어짐: 구멍으로 빨려 들어간 뒤 들어오기 전 칸에 다시 나타남
                    self.player.fall_into(floor.tile, self.safe_tile)
                    self.sounds.emit("player_fall")

    def _update_traps2(self, dt: float, tile) -> None:
        """함정 2차 (2026-11-30): 화살(패링하면 부서짐)·불길(맞으면 불이 붙음)·바위(압력판, 맞으면 옆으로 튕김)·번개(점프로만)."""
        for trap in self.arrow_traps:
            count0 = len(trap.arrows)
            trap.update(dt)
            if len(trap.arrows) > count0:
                self.sounds.emit("arrow_fire", trap.col, trap.row)
            for arrow, attack in trap.attacks():
                if tile in attack.tiles:
                    result = self.player.receive_attack(attack, at=tile)
                    trap.on_result(arrow, result)
                    if result == PARRIED:  # 쳐낸 화살이 부서지며 불꽃
                        self._start_effects([SpriteEffect(config.PARRY_SPARK_EFFECT, arrow.x, arrow.y + 0.3)])
            for x, y, why in trap.broken:
                self.sounds.emit("arrow_break", x, y)
                if why == "wall":
                    self._start_effects([SpriteEffect(config.MINER_DUST_EFFECT, x, y)])
        for vent in self.flame_vents:
            phase0 = vent.phase[0]
            vent.update(dt)
            if vent.phase[0] != phase0 and vent.phase[0] in ("warn", "active"):
                self.sounds.emit("flame_warn" if vent.phase[0] == "warn" else "flame_burst", vent.col, vent.row)
            attack = vent.attack()
            if attack and tile in attack.tiles and self.player.receive_attack(attack, at=tile) == HIT:
                vent.cycle.has_hit = True
                self.player.burn.ignite()  # 불이 붙음 (회피하면 꺼짐)
                self.sounds.emit("burn_ignite")
        for boulder in self.boulder_traps:
            rumbling = boulder.state == "rumble"
            rocks0 = len(boulder.rocks)
            boulder.update(dt)
            if boulder.state == "rumble" and not rumbling:
                self.sounds.emit("boulder_rumble", boulder.col, boulder.row)
            if len(boulder.rocks) > rocks0 - len(boulder.crashed):
                self.sounds.emit("boulder_roll", *boulder.rocks[-1].center)
            if boulder.state == "rumble" and not rumbling and self._near(boulder.col, boulder.row):
                self.shake.start(**config.TRAP_BOULDER_RUMBLE_SHAKE)  # 우르르 (가까이 있을 때만)
            for rock, attack in boulder.attacks():
                if tile in attack.tiles and self.player.receive_attack(attack, at=tile) == HIT:
                    rock.has_hit = True
                    self._knock_aside(attack, config.TRAP_BOULDER["knock_time"])
            if boulder.rocks and int(boulder.time * 6) != int((boulder.time - dt) * 6) and any(
                    self._near(*rock.center) for rock in boulder.rocks):
                self.shake.start(**config.TRAP_BOULDER_ROLL_SHAKE)  # 쿵쿵 구르는 진동 (가까이 있을 때만)
            for point in boulder.crashed:
                self._start_effects([SpriteEffect(config.SENTINEL_SLAM_EFFECT, *point)])
                self.sounds.emit("boulder_crash", *point)
        for pair in self.tesla_pairs:
            line0 = pair.line()
            pair.update(dt)
            if pair.line() is not None and pair.line() != line0:  # 번개 줄이 새 줄에 닿음: 지직
                (ac, ar), (bc, br) = pair.coil_tiles
                self.sounds.emit("tesla_zap", (ac + bc) / 2, (ar + br) / 2)
            attack = pair.attack()
            if attack and tile in attack.tiles and self.player.receive_attack(attack, at=tile) == HIT:
                pair.on_hit()

    def _knock_aside(self, attack, knock_time: float | None = None) -> None:
        """방패 돌진에 맞음 (2026-11-21): side_push 쪽으로 knockback 칸 튕겨 나간다. 돌진 범위(가로 3칸) 안에 떨어지면
        밖으로 나갈 때까지 더 민다. 벽·몬스터·허수아비는 넘지 않는다. 그쪽으로는 범위 밖에 못 나가면 반대쪽,
        둘 다 막혀 있으면 피해만 받는다 (방패병은 멈춤)."""
        c0, r0 = self.player.col, self.player.row
        dx, dy = attack.side_push
        for d in ((dx, dy), (-dx, -dy)):
            c, r = c0, r0
            moved = 0
            while moved < attack.knockback or (c, r) in attack.tiles:
                nc, nr = c + d[0], r + d[1]
                if not self.can_enter(nc, nr) or moved >= attack.knockback + 3:
                    break
                c, r = nc, nr
                moved += 1
            if (c, r) != (c0, r0) and (c, r) not in attack.tiles:
                self.player.knockback_to(c, r, knock_time or config.SENTINEL_CHARGE["knock_time"])
                return

    def _player_sounds(self, state0: str, enchant0: tuple[str | None, str | None] = (None, None)) -> None:
        """주인공 소리: 회피·점프 시작, 착지, 검 속성 입히기(차오름 시작·입혀지는 순간), 번개 방전.
        enchant0 = 이번 프레임 전 (active, pending). 입혀지는 순간 신호(just_applied)는 주인공이 같은 update 안에서
        지워 장면이 볼 수 없어 (2026-12-01 사용자: E 로 입힐 때 소리가 없음) 앞뒤 상태를 비교한다."""
        state = self.player.state
        if state != state0:
            if state == "dodge":
                self.sounds.emit("dodge")
            elif state == "jump":
                self.sounds.emit("jump")
            if state0 == "jump":
                self.sounds.emit("land")
        enchant = self.player.enchant
        active0, pending0 = enchant0
        # 섞인 마법(다크플레임)은 재료 속성의 소리를 겹쳐 냄 (2026-12-04)
        if enchant.pending is not None and (enchant.pending != pending0 or state0 != "enchant"):
            for part in config.MAGIC_PARTS.get(enchant.pending, (enchant.pending,)):
                self.sounds.emit(f"enchant_{part}")  # E: 손잡이에서 칼끝으로 차오르는 소리
        if enchant.active is not None and enchant.active != active0:
            for part in config.MAGIC_PARTS.get(enchant.active, (enchant.active,)):
                self.sounds.emit(f"enchant_burst_{part}")  # 다 차올라 속성이 터지는 순간
        if self.player.discharge_requested:
            self.sounds.emit("discharge")

    def _start_effects(self, effects: list[SpriteEffect]) -> None:
        for effect in effects:
            if effect.spec is config.PARRY_SPARK_EFFECT:
                self.sounds.emit("parry")  # 패링 성공 (칼이 막은 자리 불꽃과 같이)
            self.effects.append(effect)
            if effect.shake:
                self.shake.start(**effect.shake)

    def _update_effects(self, dt: float) -> None:
        for effect in self.effects:
            effect.update(dt)
        self.effects = [e for e in self.effects if not e.finished]
        self.shake.update(dt)

    def _follow_player(self) -> None:
        # 보간 중인 그림 위치(칸 중심)를 따라가 스크롤이 칸 단위로 끊기지 않게 한다.
        vcol, vrow = self.player.mover.visual_position
        tile = self.grid.tile_size
        self.camera.follow((vcol + 0.5) * tile, (vrow + 0.5) * tile)
        # 화면 흔들림은 카메라 위치에 더한다: 바닥·이펙트·인물이 모두 같이 흔들린다 (글자·체력 막대는 화면에 고정)
        shake_x, shake_y = self.shake.offset
        self.grid.origin_x = -self.camera.left + shake_x
        self.grid.origin_y = -self.camera.bottom + shake_y

    # ----- 그리기 -----
    def _draw_map_background(self, renderer) -> bool:
        """맵 바탕 그림(지하 미궁 타일을 미리 합친 한 장)을 그린다. 그림이 없거나 못 읽으면 False."""
        if not self.map_background or not os.path.exists(self.map_background):
            return False
        grid = self.grid
        width, height = grid.cols * config.LOGICAL_TILE_SIZE, grid.rows * config.LOGICAL_TILE_SIZE
        return renderer.draw_sprite_frame(
            self.map_background, 0, width, height,
            grid.origin_x + grid.width_px / 2, grid.origin_y, grid.width_px, grid.height_px,
        )

    def _draw_torches(self, renderer) -> None:
        """벽 횃불: 따뜻한 빛 고리(불투명도가 두 사인파로 흔들림) → 불꽃 그림. 횃불마다 박자를 어긋나게 한다."""
        if not self.torches:
            return
        grid, scale = self.grid, config.RENDER_SCALE
        map_height = grid.rows * config.LOGICAL_TILE_SIZE
        info = self.torches
        fw, fh, frames = info["frame_width"], info["frame_height"], info["frames"]
        for k, spot in enumerate(info["torches"]):
            x = grid.origin_x + spot["x"] * scale
            flame_y = grid.origin_y + (map_height - spot["flame_y"]) * scale
            if not (-200 <= x <= config.SCREEN_WIDTH + 200 and -200 <= flame_y <= config.SCREEN_HEIGHT + 200):
                continue  # 화면 밖 횃불 (빛 고리 반지름보다 넉넉히)
            bottom = grid.origin_y + (map_height - spot["bottom"]) * scale
            opacity = torch_glow_opacity(self.time, k)
            renderer.draw_image_centered(config.MAP_TORCH_GLOW, x, flame_y, opacity=opacity)
            frame = int(self.time * config.MAP_TORCH_FPS + k * 3) % frames
            renderer.draw_sprite_frame(config.MAP_TORCH_SHEET, frame, fw, fh, x, bottom, fw * scale, fh * scale)

    def _repaint_walls(self, renderer) -> None:
        """화면에 보이는 벽 칸을 바탕 그림에서 다시 그린다 (불줄기·화살 위에 벽이 오게). 바탕 그림이 벽으로 그린 칸
        (벽·벽에 박힌 함정)만: 레일·코일·소품 칸은 바탕 그림에서 바닥이라 빼고, 그 위 그림(레일)이 지워지지 않게 한다.
        앞면이 보이는 벽(바로 아래가 바닥)은 덮지 않는다: 비스듬히 보이는 벽면 앞의 불·화살은 벽면 위에 보여야 함 (2026-12-01 사용자)."""
        if not self.map_background or not os.path.exists(self.map_background):
            return
        if not any(v.phase[0] in ("active", "warn") for v in self.flame_vents) and not any(
                t.arrows for t in self.arrow_traps):
            return  # 벽을 넘볼 것이 없으면 그대로
        grid, t = self.grid, self.grid.tile_size
        lt = config.LOGICAL_TILE_SIZE
        skip = set(self.tile_map.rails) | set(self.tile_map.teslas) | {(c, r) for c, r, _ in self.tile_map.props}
        c0 = max(0, int(-grid.origin_x // t) - 1)
        c1 = min(self.tile_map.cols - 1, int((config.SCREEN_WIDTH - grid.origin_x) // t) + 1)
        r0 = max(0, int(-grid.origin_y // t) - 1)
        r1 = min(self.tile_map.rows - 1, int((config.SCREEN_HEIGHT - grid.origin_y) // t) + 1)
        for row in range(r0, r1 + 1):
            for col in range(c0, c1 + 1):
                if (col, row) in skip or not self.tile_map.is_wall(col, row):
                    continue
                if row > 0 and not self.tile_map.is_wall(col, row - 1):
                    continue  # 앞면이 보이는 벽: 그 앞의 불·화살이 벽면 위에
                x, y = grid.tile_to_pixel(col, row)
                renderer.draw_image_part(self.map_background, col * lt, (self.tile_map.rows - 1 - row) * lt, lt, lt,
                                         x, y, t, t)

    def _draw_walltop_band(self, renderer, row: int) -> None:
        """칸 줄 row 의 벽 가운데 위가 바닥인 칸의 솟은 윗면 (그 줄 칸 위쪽 경계 바로 위에 붙음)."""
        grid = self.grid
        band = config.MAP_WALL_OVERHANG
        width = grid.cols * config.LOGICAL_TILE_SIZE
        height = band * config.RENDER_SCALE
        top_of_row = grid.origin_y + (row + 1) * grid.tile_size
        renderer.draw_sheet_frame(self.map_walltop, self.tile_map.rows - 1 - row, 1, width, band,
                                  grid.origin_x + grid.width_px / 2, top_of_row + height / 2, grid.width_px, height)

    def on_screen(self, col: float, row: float, margin: float = 2.0) -> bool:
        """칸 (col, row) 이 화면에서 margin 칸 안에 있는지 (2026-12-04 큰 미로: 화면 밖 함정·몬스터·횃불은 그리지 않음)."""
        t = self.grid.tile_size
        x = self.grid.origin_x + col * t
        y = self.grid.origin_y + row * t
        m = margin * t
        return -m - t <= x <= config.SCREEN_WIDTH + m and -m - t <= y <= config.SCREEN_HEIGHT + m

    def _monster_visible(self, monster) -> bool:
        """몬스터 그림·예고 칸을 그릴지: 화면 가까이 있거나 끌린 몬스터 (레이저·도약 예고는 멀리 닿을 수 있음)."""
        col, row = monster.visual_position
        return monster is self.aggro.target or self.on_screen(col, row, config.DRAW_CULL_MONSTER)

    def draw(self, renderer) -> None:
        grid = self.grid
        renderer.fill_screen(config.COLOR_BACKGROUND)
        if not self._draw_map_background(renderer):
            renderer.draw_grid(grid, config.COLOR_GRID_LINE)
            for col, row in sorted(self.tile_map.walls):
                renderer.fill_tile(grid, col, row, config.COLOR_WALL_EDGE)
                renderer.fill_tile(grid, col, row, config.COLOR_WALL, inset=3)

        self._draw_webs(renderer)  # 바닥 거미줄
        spikes = [s for s in self.spikes if self.on_screen(s.col, s.row)]
        axes = [a for a in self.axes if self.on_screen(a.col, a.row, config.TRAP_AXE["reach"] + 2)]
        monsters = [m for m in self.monsters if self._monster_visible(m)]
        for spike in spikes:  # 바닥 가시 함정 (솟은 가시는 인물과 함께 정렬해 다시 그림)
            self._draw_spike(renderer, spike, base_only=True)
        for axe in axes:  # 도끼 날 그림자 (바닥)
            self._draw_axe_shadow(renderer, axe)
        draw_trap_floor(renderer, grid, self)  # 함정 2차: 압력판·예고 칸·벽 구멍·바위 그림자
        draw_traps3_floor(renderer, grid, self)  # 함정 3차: 무너지는 바닥·톱날 홈·천장 블록 그림자
        draw_doors(renderer, grid, self)  # 스테이지 방 문 (어두운 통로·닫힌 쇠창살)
        # 불줄기·화살은 벽보다 아래: 그린 뒤 벽 칸을 바탕 그림으로 다시 덮어 벽을 뚫고 보이지 않게 (2026-11-30 사용자)
        draw_trap_projectiles(renderer, grid, self)
        self._repaint_walls(renderer)
        self._draw_torches(renderer)
        draw_trap_walls(renderer, grid, self)  # 벽에 박힌 함정 그림·바위 굴
        for monster in monsters:
            monster.draw_warning(renderer, grid)  # 공격 예고 칸·레이저·도약 그림자는 바닥에
        self._draw_plasma_scorch(renderer)  # 큰 번개가 그을린 바닥 (2026-12-04)
        for effect in self.effects:  # 바닥 이펙트 (금·솟은 바닥 판·돌): 인물보다 먼저
            if not effect.spec.get("on_top"):
                self._draw_effect(renderer, effect)
        # 위쪽 행(멀리 있는 것)부터 그려서 아래쪽 행이 앞에 보이게 한다
        actors = [(dummy.row, dummy.draw) for dummy in self.dummies if self.on_screen(dummy.col, dummy.row)]
        actors += [(c.row, lambda r, g, c=c: self._draw_chest(r, c)) for c in self.chests if self.on_screen(c.col, c.row)]
        actors += [(m.visual_position[1], m.draw) for m in monsters]
        actors.append((self.player.mover.visual_position[1], lambda r, g: self.player.draw(r)))
        actors += [(s.row + 0.01, lambda r, g, s=s: self._draw_spike(r, s)) for s in spikes if s.frame > 0]
        actors += [(a.row + a.swing - 0.01, lambda r, g, a=a: self._draw_axe(r, a)) for a in axes]
        actors += trap_actors(self)  # 함정 2차: 화살·불기둥·바위·전기 기둥과 번개
        actors += traps3_actors(self)  # 함정 3차: 톱날·천장 블록
        # 솟은 벽 윗면 띠: 줄 R 의 띠는 위 칸(R+1)에 선 인물보다 나중에, 줄 R 인물보다 먼저 (벽 뒤 인물의 발을 가림)
        if self.map_walltop and os.path.exists(self.map_walltop):
            actors += [(row + 0.5, lambda r, g, row=row: self._draw_walltop_band(r, row))
                       for row in range(self.tile_map.rows - 1)
                       if -2 * grid.tile_size <= grid.origin_y + row * grid.tile_size <= config.SCREEN_HEIGHT + grid.tile_size]
        for _, draw in sorted(actors, key=lambda a: -a[0]):
            draw(renderer, grid)
        self._draw_web_shots(renderer)
        if self.player.snare.rooted:  # 묶인 주인공을 감은 거미줄
            vcol, vrow = self.player.mover.visual_position
            x, y = grid.tile_to_pixel(vcol, vrow)
            renderer.draw_image_centered(str(config.SPIDER_IMAGE_DIR / "snare.png"), x, y + 8 * config.RENDER_SCALE)
        for effect in self.effects:  # 인물 위에 그리는 이펙트 (패링 불꽃)
            if effect.spec.get("on_top"):
                self._draw_effect(renderer, effect)
        self._draw_drain(renderer)  # 검은 번개로 흡수한 생명 (2026-12-04)
        self._draw_loot(renderer)  # 상자에서 나온 아이템·이름 (2026-12-04)
        self._draw_plasma_bolts(renderer)  # 플라즈마 큰 번개 (2026-12-04)

        self._draw_hud(renderer)
        self.inventory_panel.draw(renderer, self.player)
        if self.death is not None:
            self._draw_death(renderer)

    def _draw_death(self, renderer) -> None:
        """사망 화면 (2026-12-04): 어두워지며 HUD 와 같은 쇠·청동 판에 붉은 도트 글자 'YOU DIED' 가 떠오름."""
        death = self.death
        w, h = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
        if death.shade > 0.0:
            renderer.fill_shade(0, 0, w, h, death.shade)
        alpha = death.banner_alpha
        if alpha <= 0.0:
            return
        y = h / 2 - (1.0 - death.banner_rise) ** 2 * 24  # 아래에서 살짝 떠오름
        panel = config.HUD_DIR / "stage_banner.png"
        if os.path.exists(panel):
            renderer.draw_image_centered(str(panel), w / 2, y, scale=1 / config.RENDER_SCALE, opacity=alpha)
        text = config.HUD_DIR / "you_died.png"
        if os.path.exists(text):
            renderer.draw_image_centered(str(text), w / 2, y + config.DEATH_TEXT_DY, opacity=alpha,
                                         scale=1 / config.RENDER_SCALE)
        else:
            renderer.draw_text_centered(w / 2, y, "YOU DIED", config.PLAYER_DEATH_TEXT_COLOR[1], 28)

    def _draw_spike(self, renderer, spike, base_only: bool = False) -> None:
        """가시 함정: 칸 바닥 가운데에 그 단계 그림 (base_only 면 들어간 판만, 바닥 층)."""
        w, h = config.TRAP_SPIKE_SPRITE
        s = config.RENDER_SCALE
        frame = 0 if base_only else spike.frame
        x, _ = self.grid.tile_to_pixel(spike.col, spike.row)
        bottom = self.grid.origin_y + spike.row * self.grid.tile_size
        renderer.draw_sprite_frame(str(config.TRAP_IMAGE_DIR / "spike.png"), frame, w, h, x, bottom, w * s, h * s)

    def _draw_axe_shadow(self, renderer, axe) -> None:
        """날이 지나는 세로줄의 바닥에 날 그림자 (지금 날 자리) — 날이 바닥에 가까울수록 짙고 작게, 타이밍이 읽히게."""
        tile = self.grid.tile_size
        x, y = self.grid.tile_to_pixel(axe.col, axe.row + axe.swing)
        k = axe.depth_scale
        alpha = 0.5 / (1.0 + axe.blade_height)
        renderer.fill_shade(x - tile * 0.4 * k, y - tile * 0.32, x + tile * 0.4 * k, y - tile * 0.12, alpha)

    def _axe_blade_geometry(self, axe, swing: float) -> tuple[float, float, int]:
        """swing 자리에서 허브(날 가운데)의 화면 y, 크기 배율, 날 그림 프레임 (흔들림 각)."""
        import math
        tile = self.grid.tile_size
        reach = config.TRAP_AXE["reach"]
        length = config.TRAP_AXE_LENGTH
        d = min(abs(swing), length * 0.95)
        height = config.TRAP_AXE_SWEEP_HEIGHT + (length - math.sqrt(length * length - d * d))
        k = 1.0 - config.TRAP_AXE_PERSPECTIVE * swing / reach
        _, row_y = self.grid.tile_to_pixel(axe.col, axe.row)
        hub_y = row_y + (swing + height) * tile
        n = config.TRAP_AXE_BLADE_FRAMES  # 여러 장이면 흔들림 기울기 (지금은 1장)
        tilt = max(-1.0, min(1.0, -swing / reach))  # 위(안쪽)로 가면 날 아래가 멀어짐
        frame = round((tilt + 1.0) / 2.0 * (n - 1))
        return hub_y, k, frame

    def _draw_axe_blade(self, renderer, x: float, hub_y: float, k: float, frame: int, opacity: float = 1.0) -> None:
        fw, fh = config.TRAP_AXE_BLADE_FRAME
        _, hub_top = config.TRAP_AXE_BLADE_HUB
        s = config.RENDER_SCALE
        renderer.draw_sprite_frame(str(config.TRAP_IMAGE_DIR / "axe_blade.png"), frame, fw, fh, x,
                                   hub_y - (fh - hub_top) * s * k, round(fw * s * k), round(fh * s * k),
                                   opacity=opacity)

    def _draw_axe(self, renderer, axe) -> None:
        """원근이 있는 진자 도끼 (2026-11-29 사용자: 위아래로 원근감 있게, 위아래가 날): 날은 입체로 계산한 양날 도끼
        (2026-11-30 사용자: 2.5D 입체감, 똑바로 서서 세로축 40°), (행 + 높이) 자리에 가까울수록 크게, 자루는 천장의 축에서 날까지 늘였다 줄임
        (아래로 오면 길게, 안쪽으로 가면 짧게 접힘). 빠르게 지나가는 동안 지나온 자리에 잔상."""
        w, _ = config.TRAP_AXE_SPRITE
        s, tile = config.RENDER_SCALE, self.grid.tile_size
        x, row_y = self.grid.tile_to_pixel(axe.col, axe.row)
        pivot_y = row_y + (config.TRAP_AXE_LENGTH + config.TRAP_AXE_SWEEP_HEIGHT) * tile
        for lag, alpha in config.TRAP_AXE_TRAIL:  # 잔상: 지나온 자리 (빠를 때만 떨어져 보임)
            self._draw_axe_blade(renderer, x, *self._axe_blade_geometry(axe, axe.swing_at(axe.time - lag)), opacity=alpha)
        hub_y, k, frame = self._axe_blade_geometry(axe, axe.swing)
        rod_end = hub_y + config.TRAP_AXE_ROD_JOIN * s * k
        rod_len = max(1.0, pivot_y - rod_end)
        renderer.draw_image_part(str(config.TRAP_IMAGE_DIR / "axe.png"), 0, 0, w, config.TRAP_AXE_ROD_ROWS,
                                 x, (pivot_y + rod_end) / 2, w * s * k, rod_len)  # 자루 (늘이고 줄임)
        self._draw_axe_blade(renderer, x, hub_y, k, frame)

    def _draw_webs(self, renderer) -> None:
        """바닥 거미줄: 넓은 거미줄은 칸들 가운데에 한 장(칸 수에 맞춤), 일자 거미줄 자리는 칸마다 가닥. 끝 1초 동안 옅어짐."""
        grid, tile = self.grid, self.grid.tile_size
        for patch in self.webs.patches:
            if patch.kind == "wide":
                cols = [c for c, _ in patch.tiles]
                rows = [r for _, r in patch.tiles]
                x = grid.origin_x + (min(cols) + max(cols) + 1) / 2 * tile
                y = grid.origin_y + (min(rows) + max(rows) + 1) / 2 * tile
                size = max(max(cols) - min(cols), max(rows) - min(rows)) + 1
                renderer.draw_image_centered(str(config.SPIDER_IMAGE_DIR / "web_patch.png"), x, y,
                                             opacity=patch.opacity * 0.9,
                                             scale=size / config.SPIDER_WEB_WIDE["size"] * patch.spread)  # 떨어지며 확 퍼짐
            else:
                tiles = sorted(patch.tiles)
                vertical = len({c for c, _ in tiles}) == 1 and len(tiles) > 1
                image = "web_line_v.png" if vertical else "web_line.png"
                for col, row in tiles:
                    x, y = grid.tile_to_pixel(col, row)
                    renderer.draw_image_centered(str(config.SPIDER_IMAGE_DIR / image), x, y, opacity=patch.opacity * 0.9)
        faint = config.COLOR_WARN["web"][0]
        for lob in self.webs.lobs:  # 날아가는 덩어리가 떨어질 자리 (예고 그대로)
            for col, row in lob.tiles:
                renderer.fill_tile(grid, col, row, faint, inset=2)

    def _draw_web_shots(self, renderer) -> None:
        """날아가는 거미줄 (2026-11-21 사용자: 뭘 쏘는지 어색함 → 작은 그물망을 던짐).
        일자: 입에서 작은 그물이 실 한 가닥을 끌며 곧게 날아감 (입 높이 그대로).
        넓은: 그물이 돌며 포물선으로 날아가 점점 벌어지고, 떨어진 자리에서 덮치듯 퍼짐 (바닥에 그림자)."""
        grid, s = self.grid, config.RENDER_SCALE
        net = str(config.SPIDER_IMAGE_DIR / "web_net.png")
        for shot in self.webs.shots:
            dx, dy = shot.direction
            ox, oy = shot.mouth_offset[0] * s, shot.mouth_offset[1] * s
            hx, hy = shot.head
            x, y = grid.tile_to_pixel(hx, hy)
            x, y = x + ox, y + oy
            mx, my = grid.tile_to_pixel(shot.start[0] - dx * 0.5, shot.start[1] - dy * 0.5)
            mx, my = mx + ox, my + oy  # 입
            self._draw_strand(renderer, mx, my, x - dx * 8 * s, y - dy * 8 * s, 0.75)  # 입에서 그물까지 실 한 가닥
            renderer.draw_image_rotated(net, x, y, 28 * s, 28 * s, shot.traveled * 140.0)
        for lob in self.webs.lobs:
            bx, by, height = lob.position
            gx, gy = grid.tile_to_pixel(bx - 0.5, by - 0.5)
            fade = 1 - lob.progress
            x = gx + lob.mouth_offset[0] * s * fade
            y = gy + lob.mouth_offset[1] * s * fade + height * grid.tile_size
            size = (18 + 30 * lob.progress) * s  # 날아가며 점점 벌어짐
            renderer.fill_shade(gx - size / 3, gy - 2 * s, gx + size / 3, gy + 1 * s, 0.3)  # 바닥 그림자
            renderer.draw_image_rotated(net, x, y, size, size * 0.8, lob.age * 300.0)

    @staticmethod
    def _draw_strand(renderer, x0: float, y0: float, x1: float, y1: float, alpha: float) -> None:
        """가는 반투명 실 (원본 1 픽셀 굵기): 화면 픽셀 단위로 점을 찍어 잇는다."""
        s = config.RENDER_SCALE
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / s))
        for i in range(n + 1):
            t = i / n
            x, y = round((x0 + (x1 - x0) * t) / s) * s, round((y0 + (y1 - y0) * t) / s) * s
            renderer.fill_mist(x, y, x + s, y + s, alpha)

    def _draw_effect(self, renderer, effect: SpriteEffect) -> None:
        """이펙트 프레임 가운데를 터진 점(칸 좌표)의 픽셀 위치에 맞춰 그린다."""
        spec, grid = effect.spec, self.grid
        x = grid.origin_x + effect.x * grid.tile_size
        y = grid.origin_y + effect.y * grid.tile_size
        size = spec["frame_size"]
        tiles = spec.get("draw_tiles")  # 범위 칸 수에 맞춰 그릴 때 (없으면 원본 × RENDER_SCALE)
        draw = tiles * grid.tile_size if tiles else size * config.RENDER_SCALE
        renderer.draw_sheet_frame(str(spec["path"]), effect.frame_index, spec["columns"], size, size, x, y, draw, draw)

    def _update_hp_lag(self, dt: float) -> None:
        """HUD 잔상: 체력이 줄면 잃은 만큼이 밝게 남았다가 HUD_HP_LAG_HOLD 뒤 줄어들어 따라옴. 회복하면 바로 맞춤."""
        hp = self.player.hp
        if self.hp_lag is None or hp >= self.hp_lag:
            self.hp_lag = float(hp)
            return
        if self.hp_lag_hold > 0.0:
            self.hp_lag_hold -= dt
            return
        self.hp_lag = max(float(hp), self.hp_lag - config.HUD_HP_LAG_SPEED * self.player.max_hp * dt)

    def note_player_hurt(self) -> None:
        self.hp_lag_hold = config.HUD_HP_LAG_HOLD

    def _hud_piece(self, renderer, name: str, pos: tuple[int, int]) -> tuple[float, float, float, float] | None:
        """HUD 조각 하나를 화면 왼쪽 위 기준 pos 에 그리고, 안쪽 칸(채울 자리)을 화면 좌표 (왼, 아래, 오른, 위)로 돌려준다."""
        meta = _hud_meta().get(name)
        if meta is None:
            return None
        w, h = meta["size"]
        left, top = pos[0], config.SCREEN_HEIGHT - pos[1]
        renderer.draw_image_centered(str(config.HUD_DIR / f"{name}.png"), left + w / 2, top - h / 2,
                                     scale=1 / config.RENDER_SCALE)
        l, t, r, b = meta["inner"]
        return left + l, top - b - 1, left + r + 1, top - t

    @staticmethod
    def _fill_bar(renderer, inner, ratio: float, colors) -> None:
        """막대 채우기: 그늘(아래 1/3) / 바탕 / 윗줄 빛 (픽셀풍으로 단을 끊음)."""
        x0, y0, x1, y1 = inner
        x = x0 + (x1 - x0) * max(0.0, min(1.0, ratio))
        if x <= x0:
            return
        shade, base, *light = colors
        renderer.fill_rect(x0, y0, x, y1, base)
        renderer.fill_rect(x0, y0, x, y0 + max(1, (y1 - y0) // 3), shade)
        if light:
            renderer.fill_rect(x0, y1 - 2, x, y1, light[0])

    def chest_in_reach(self) -> Chest | None:
        """주인공 바로 옆(상하좌우) 칸의 꺼낼 것이 남은 상자. 바라보는 쪽을 먼저."""
        col, row = self.player.col, self.player.row
        fx, fy = self.player.facing.value
        order = [(fx, fy)] + [d for d in ((0, 1), (0, -1), (1, 0), (-1, 0)) if d != (fx, fy)]
        for dx, dy in order:
            chest = next((c for c in self.chests if (c.col, c.row) == (col + dx, row + dy) and c.has_loot), None)
            if chest is not None:
                return chest
        return None

    def _update_chests(self, dt: float, input_state: InputState) -> None:
        """G: 옆 상자를 엶 → 아이템이 차례로 튀어나와 주인공에게 날아가 가방으로 (가방에는 바로 들어감, 2026-12-04)."""
        self.fx_clock += dt
        for chest in self.chests:
            chest.update(dt)
        if input_state.was_pressed(Action.INTERACT) and self.player.state in ("idle", "walk"):
            chest = self.chest_in_reach()
            if chest is not None:
                first = not chest.opened
                taken = chest.open(self.player.inventory, self.chest_rng)
                self.sounds.emit("chest_open" if first else "loot_pickup", chest.col, chest.row)
                for k, item in enumerate(taken):
                    self.loot_fx.append({"item": item, "col": chest.col, "row": chest.row, "age": -k * config.CHEST_LOOT_DELAY
                                         - (config.CHEST_OPEN_TIME if first else 0.0), "side": (k - (len(taken) - 1) / 2)})
                if chest.contents:  # 가방이 가득 차 못 넣은 것은 상자에 남음
                    self.loot_fx.append({"item": None, "col": chest.col, "row": chest.row, "age": 0.0, "side": 0.0})
                self.player.sync_runes()
        for fx in self.loot_fx:
            before = fx["age"]
            fx["age"] += dt
            if fx["item"] is not None and before < config.CHEST_LOOT_RISE + config.CHEST_LOOT_FLY <= fx["age"]:
                self.sounds.emit("loot_pickup")  # 가방에 쏙
        self.loot_fx = [f for f in self.loot_fx if f["age"] < config.CHEST_LABEL_TIME]

    def _draw_chest(self, renderer, chest: Chest) -> None:
        """상자: 닫힘·열림 그림 (칸 아래 가운데에 발을 맞춤). 여는 순간 덜컹 튀어 오름, 꺼낼 것이 있으면 옆에 설 때 위에 G."""
        s = config.RENDER_SCALE
        x, y = self.grid.tile_to_pixel(chest.col, chest.row)
        bottom = y - self.grid.tile_size / 2
        hop = 0.0
        if chest.opened and chest.age < config.CHEST_OPEN_TIME:
            t = chest.age / config.CHEST_OPEN_TIME
            hop = math.sin(t * math.pi) * 3 * s
        state = "open" if chest.opened else "closed"
        path = str(config.CHEST_IMAGE_DIR / f"{chest.kind}_{state}.png")
        size = config.LOGICAL_TILE_SIZE
        renderer.draw_sprite_frame(path, 0, size, size, x, bottom + hop, size * s, size * s)
        if chest.has_loot and self.chest_in_reach() is chest:
            bob = round(math.sin(self.fx_clock * 5) * 2) * s
            renderer.draw_image_centered(str(config.INVENTORY_IMAGE_DIR / "text" / "key_g.png"), x,
                                         bottom + (size + 8) * s + bob, scale=1 / s)

    def _draw_loot(self, renderer) -> None:
        """상자에서 나온 아이템: 튀어 올라 잠깐 떠 있다가 주인공에게 날아가 작아지며 들어감. 위에는 아이템 이름이 떠오름."""
        s = config.RENDER_SCALE
        pcol, prow = self.player.mover.visual_position
        px, py = self.grid.tile_to_pixel(pcol, prow + 0.6)
        text_dir = config.INVENTORY_IMAGE_DIR / "text"
        labels = 0
        for fx in self.loot_fx:
            age = fx["age"]
            if age < 0:
                continue
            cx, cy = self.grid.tile_to_pixel(fx["col"], fx["row"])
            item = fx["item"]
            if item is None:  # 가방이 가득 참
                renderer.draw_image_centered(str(text_dir / "bag_full.png"), cx, cy + 60 * s / 2 + age * 20, scale=1 / s)
                continue
            rise, fly = config.CHEST_LOOT_RISE, config.CHEST_LOOT_FLY
            sx, sy = cx + fx["side"] * 14 * s, cy + 22 * s
            if age < rise:  # 튀어 오름 (살짝 넘쳤다 가라앉음)
                t = age / rise
                x, y, scale = sx, cy + (sy - cy) * min(1.0, t * 1.6) + math.sin(min(1.0, t * 1.6) * math.pi) * 8 * s, 1.0
            elif age < rise + fly:  # 주인공에게 빨려 들어감
                t = (age - rise) / fly
                e = t * t
                x, y, scale = sx + (px - sx) * e, sy + (py - sy) * e, 1.0 - 0.7 * e
            else:
                x = None
            if x is not None:
                _draw_loot_icon(renderer, item, x, y, scale)
            label_age = age
            if label_age < config.CHEST_LABEL_TIME:  # 이름 (차례로 쌓아 위로)
                fade_y = label_age * 18
                ly = cy + (44 + labels * 13) * s + fade_y
                key = item.kind if isinstance(item, Potion) else (f"rune_{item.kind}" if isinstance(item, Rune)
                                                                   else f"sword_{item.weapon}")
                name = str(text_dir / f"name_{key}.png")
                count = str(text_dir / f"loot_x{item.count}.png") if isinstance(item, Potion) and item.count > 1 else None
                nw = renderer.image_size(name)[0]
                cw = renderer.image_size(count)[0] + 4 if count else 0
                left = cx - (nw + cw) / 2  # 이름과 개수를 한 줄로 가운데에
                renderer.draw_image_centered(name, left + nw / 2, ly, scale=1 / s)
                if count:
                    renderer.draw_image_centered(count, left + nw + 4 + (cw - 4) / 2, ly, scale=1 / s)
                labels += 1

    def _potion_effects(self) -> None:
        """포션 (2026-12-04): 마시기 시작하면 '퐁·꿀꺽', 다 마시면 반짝이는 회복 소리, 찬 체력은 초록 숫자로 (잇달아 들어오면 합침)."""
        player = self.player
        if player.drink_started:
            player.drink_started = False
            self.sounds.emit("potion_drink")
        if player.potion_drunk is not None and player.potion_drunk != "potion_barrier":
            self.sounds.emit("potion_heal")
        if player.barrier_raised:
            self.sounds.emit("barrier_up")  # 방벽이 생김 (2026-12-04)
        if player.barrier_broken:
            self.sounds.emit("barrier_break")  # 공격을 막고 깨짐
            self.shake.start(**config.BARRIER_BREAK_SHAKE)
        for amount in player.heal_events:
            if self.heal_popups and self.heal_popups[-1][1] < config.HEAL_POPUP_MERGE:
                self.heal_popups[-1][0] += amount
            else:
                self.heal_popups.append([amount, 0.0])

    def _plasma_zap_sounds(self) -> None:
        """찌릿찌릿 도트 피해가 들어간 상대마다 '지직' (2026-12-04 사용자: 도트를 입을 때도 찌릿찌릿 소리)."""
        for target in [*self.dummies, *self.monsters]:
            if target.charge.just_zapped:
                self.sounds.emit("plasma_zap", *_target_center(target))

    def _update_drain(self, dt: float) -> None:
        """검은 번개 (2026-12-04): 감전 중인 상대가 흡수당한 체력을 주인공에게 — 상대 몸에서 주인공에게 흘러가는 생명 알갱이와 회복 숫자."""
        for target in [*self.dummies, *self.monsters]:
            amount = target.charge.take_drain()
            if amount <= 0:
                continue
            healed = self.player.heal(amount)  # 회복 숫자는 heal_events 로 _potion_effects 가 띄움
            col, row = _target_center(target)
            for _ in range(3):
                self.drain_motes.append([col + self.rng_fx.uniform(-0.3, 0.3), row + self.rng_fx.uniform(-0.2, 0.4), 0.0,
                                         self.rng_fx.uniform(-1.0, 1.0)])
        for bolt in self.plasma_bolts:
            bolt[2] += dt
        self.plasma_bolts = [b for b in self.plasma_bolts if b[2] < config.PLASMA_BOLT_TIME]
        for p in self.plasma_sparks:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= 0.9 ** (dt * 60)
            p[3] = p[3] * 0.9 ** (dt * 60) - 9.0 * dt  # 떨어짐
            p[4] += dt
        self.plasma_sparks = [p for p in self.plasma_sparks if p[4] < p[5]]
        for scorch in self.plasma_scorches:
            scorch[2] += dt
        self.plasma_scorches = [c for c in self.plasma_scorches if c[2] < config.PLASMA_SCORCH_TIME]
        for mote in self.drain_motes:
            mote[2] += dt
        self.drain_motes = [m for m in self.drain_motes if m[2] < config.DRAIN_MOTE_TIME]
        for popup in self.heal_popups:
            popup[1] += dt
        self.heal_popups = [p for p in self.heal_popups if p[1] < config.DAMAGE_POPUP_TIME]

    def _draw_plasma_bolts(self, renderer) -> None:
        """플라즈마 큰 번개 (2026-12-04, 같은 날 사용자: 더 임팩트 있게): 화면이 한순간 어두워졌다 하얗게 번쩍이고,
        굵은 번개가 세 번 다시 내리치며(칠 때마다 모양이 바뀜) 갈래가 뻗고, 꽂힌 자리에서 충격파 고리 두 겹·불티가 터진다."""
        s = config.RENDER_SCALE
        w, h = renderer.screen_width, renderer.screen_height
        if self.plasma_bolts:  # 화면: 어두워짐 → 흰 번쩍 → 분홍 잔광
            age = min(b[2] for b in self.plasma_bolts)
            if age < 0.03:
                renderer.fill_shade(0, 0, w, h, 0.55)
            elif age < 0.1:
                renderer.fill_mist(0, 0, w, h, 0.6 * (1 - (age - 0.03) / 0.07))
            if age < 0.35:
                renderer.fill_plasma(0, 0, w, h, 0.14 * (1 - age / 0.35))
        for col, row, age, seed in self.plasma_bolts:
            t = age / config.PLASMA_BOLT_TIME
            fade = 1.0 - t
            x0, y0 = self.grid.tile_to_pixel(col - 0.5, row - 0.5)
            stroke = next((k for k, (a0, a1) in enumerate(PLASMA_STROKES) if a0 <= age < a1), None)
            rng = random.Random(int(seed) * 7 + (stroke if stroke is not None else int(age / 0.05)))
            points = [(x0, y0)]
            y = y0
            top = h + 40
            while y < top:
                y = min(top, y + rng.uniform(16, 30) * s / 2)
                spread = (y - y0) / max(1.0, top - y0)
                points.append((x0 + rng.uniform(-16, 16) * s * (0.4 + spread), y))
            branches = []
            for _ in range(5):
                k = rng.randrange(1, max(2, len(points) - 1))
                bx, by = points[k]
                side = rng.choice((-1, 1))
                mid = (bx + side * rng.uniform(14, 30) * s, by - rng.uniform(8, 22) * s)
                end = (mid[0] + side * rng.uniform(8, 22) * s, mid[1] - rng.uniform(6, 18) * s)
                branches.append([(bx, by), mid, end])
            for line, width, glow in ((points, 18 * s, 0.22), (points, 10 * s, 0.4), *((b, 5 * s, 0.3) for b in branches)):
                _thick_line(renderer, line, width, lambda l, b, r, tp, a=glow * fade: renderer.fill_plasma(l, b, r, tp, a))
            if stroke is not None:  # 내리치는 순간: 굵은 흰 심 + 갈래
                _thick_line(renderer, points, 4 * s, lambda l, b, r, tp: renderer.fill_rect(l, b, r, tp, config.PLASMA_COOL))
                _thick_line(renderer, points, 2 * s, lambda l, b, r, tp: renderer.fill_rect(l, b, r, tp, config.PLASMA_CORE))
                for b in branches:
                    _thick_line(renderer, b, s, lambda l, bt, r, tp: renderer.fill_rect(l, bt, r, tp, config.PLASMA_CORE))
                for r, a in ((26, 0.18), (17, 0.25), (9, 0.45)):  # 꽂힌 자리 둥근 섬광 (겹쳐 가운데가 밝게)
                    _disc(renderer, x0, y0 - 6 * s, r * s, s, lambda l, b, rt, tp, a=a: renderer.fill_mist(l, b, rt, tp, a))
            for delay, grow, thick in ((0.0, 56, 2), (0.08, 36, 1)):  # 충격파 고리 두 겹 (바닥에 납작하게)
                rt = (age - delay) / (config.PLASMA_BOLT_TIME - delay)
                if 0.0 <= rt < 1.0:
                    radius = (8 + grow * rt ** 0.6) * s
                    n = 40
                    for k in range(n):
                        a = k / n * 2 * math.pi
                        px, py = x0 + math.cos(a) * radius, y0 - 20 * s + math.sin(a) * radius * 0.42
                        size = thick * s
                        renderer.fill_plasma(px - size, py - size, px + size, py + size, 0.95 * (1 - rt))
        for x, y, vx, vy, age, life in self.plasma_sparks:  # 사방으로 튀는 불티 (짧은 꼬리)
            px, py = self.grid.tile_to_pixel(x - 0.5, y - 0.5)
            tail = 0.03
            qx, qy = self.grid.tile_to_pixel(x - vx * tail - 0.5, y - vy * tail - 0.5)
            colour = config.PLASMA_CORE if age < life * 0.4 else config.PLASMA_COOL
            _thick_line(renderer, [(qx, qy), (px, py)], s, lambda l, b, r, tp, c=colour: renderer.fill_rect(l, b, r, tp, c))

    def _draw_plasma_scorch(self, renderer) -> None:
        """큰 번개가 꽂힌 바닥: 그을린 자국과 갈라진 분홍 금이 잠시 남았다가 옅어짐 (인물보다 먼저, 바닥에)."""
        s = config.RENDER_SCALE
        for col, row, age, seed in self.plasma_scorches:
            fade = 1.0 - age / config.PLASMA_SCORCH_TIME
            x0, y0 = self.grid.tile_to_pixel(col - 0.5, row - 0.5)
            cy = y0 - 20 * s
            for k in range(3):  # 겹친 타원으로 가운데가 짙게
                rx, ry = (22 - 6 * k) * s, (9 - 2.5 * k) * s
                renderer.fill_shade(x0 - rx, cy - ry, x0 + rx, cy + ry, 0.18 * fade)
            rng = random.Random(int(seed))
            glow = max(0.0, 1.0 - age / (config.PLASMA_SCORCH_TIME * 0.6))
            for _ in range(6):  # 갈라진 금 (식으며 사라짐)
                a = rng.uniform(0, 2 * math.pi)
                pts = [(x0, cy)]
                for step in range(4):
                    a += rng.uniform(-0.6, 0.6)
                    px, py = pts[-1]
                    pts.append((px + math.cos(a) * 6 * s, py + math.sin(a) * 2.6 * s))
                _thick_line(renderer, pts, s, lambda l, b, r, tp, g=glow: renderer.fill_plasma(l, b, r, tp, 0.85 * g))

    def _draw_drain(self, renderer) -> None:
        """흡수한 생명 알갱이 (상대 → 주인공, 휘어 날아가며 빨려 듦)와 주인공 머리 위 회복 숫자."""
        grid = self.grid
        s = config.RENDER_SCALE
        pcol, prow = self.player.mover.visual_position
        target = (pcol + 0.5, prow + 0.9)  # 주인공 가슴 (연속 칸 좌표)
        head, mid, tail = config.DRAIN_MOTE_COLORS
        for col, row, age, bend in self.drain_motes:
            for k, (lag, colour, size) in enumerate(((0.0, head, 2), (0.06, mid, 2), (0.12, tail, 1))):
                t = max(0.0, age - lag) / config.DRAIN_MOTE_TIME
                e = t * t * (3 - 2 * t)  # 천천히 떠나 빨려 듦
                dx, dy = target[0] - col, target[1] - row
                side = math.sin(math.pi * e) * bend * 0.8  # 옆으로 휘어 날아감
                x = col + dx * e - dy * side * 0.3
                y = row + dy * e + dx * side * 0.3 + math.sin(math.pi * e) * 0.6
                px, py = grid.tile_to_pixel(x - 0.5, y - 0.5)
                renderer.fill_rect(px, py, px + size * s, py + size * s, colour)
        x, y = grid.tile_to_pixel(pcol, prow)
        for amount, age in self.heal_popups:
            rise = age / config.DAMAGE_POPUP_TIME * config.DAMAGE_POPUP_RISE * grid.tile_size
            renderer.draw_text(x - 8 * s, y + 30 * s + rise, f"+{amount}", config.COLOR_HEAL_TEXT)

    def _draw_hud(self, renderer) -> None:
        """왼쪽 위 HUD: 쇠·청동 틀(PixelLab) — 둥근 초상, 체력 막대(맞으면 잃은 만큼 밝은 잔상, 안에 체력 숫자), 그 아래 패링 게이지.
        틀 그림이 없으면 예전 단색 막대 (2026-12-01 사용자: HP 바 UI 를 게임 스타일에 맞게)."""
        top = config.SCREEN_HEIGHT  # 화면에 고정 (카메라와 무관)
        player = self.player
        ratio = player.hp / player.max_hp
        self._hud_piece(renderer, "portrait", config.HUD_PORTRAIT_POS)
        hp_inner = self._hud_piece(renderer, "hp", config.HUD_HP_POS)
        gauge_inner = self._hud_piece(renderer, "gauge", config.HUD_GAUGE_POS)
        if hp_inner is None or gauge_inner is None:  # 틀이 없으면 예전 막대
            renderer.draw_text(16, top - 24, "HP", config.COLOR_TEXT_DIM)
            renderer.fill_rect(48, top - 32, 248, top - 18, config.COLOR_BAR_BACK)
            renderer.fill_rect(48, top - 32, 48 + 200 * ratio, top - 18, config.COLOR_PLAYER_HP)
            renderer.fill_rect(48, top - 40, 248, top - 34, config.COLOR_BAR_BACK)
            renderer.fill_rect(48, top - 40, 48 + 200 * player.posture.value, top - 34, config.COLOR_POSTURE)
        else:
            lag = (self.hp_lag if self.hp_lag is not None else player.hp) / player.max_hp
            if lag > ratio:
                self._fill_bar(renderer, hp_inner, lag, (config.COLOR_HUD_HP_LAG, config.COLOR_HUD_HP_LAG))
            low = ratio < 0.3 and int(self.time * 4) % 2 == 0
            self._fill_bar(renderer, hp_inner, ratio, config.COLOR_HUD_HP_LOW if low else config.COLOR_HUD_HP)
            self._fill_bar(renderer, gauge_inner, player.posture.value, config.COLOR_HUD_GAUGE)
            x0, y0, x1, y1 = hp_inner  # 체력 숫자는 막대 안 가운데 (2026-12-01 사용자: 밖에 나와 있음)
            renderer.draw_text_centered((x0 + x1) / 2, (y0 + y1) / 2, f"{player.hp} / {player.max_hp}",
                                        config.COLOR_HUD_HP_TEXT, config.HUD_HP_TEXT_SIZE, shadow=config.COLOR_HUD_TEXT_SHADOW)
        # 고른 검 속성 글자는 지움 (2026-12-01 사용자 요청)


PLASMA_STROKES = ((0.0, 0.08), (0.12, 0.18), (0.24, 0.29))  # 큰 번개가 다시 내리치는 순간 (초, 칠 때마다 모양이 바뀜)


def _draw_loot_icon(renderer, item, x: float, y: float, scale: float) -> None:
    """상자에서 나온 아이템 아이콘 (인벤 그림을 작게)."""
    base = 1 / config.RENDER_SCALE
    if isinstance(item, Potion):
        renderer.draw_image_centered(str(config.ITEM_IMAGE_DIR / f"{item.kind}.png"), x, y, scale=base * 0.55 * scale)
    elif isinstance(item, Rune):
        renderer.draw_image_centered(str(config.INVENTORY_IMAGE_DIR / f"rune_{item.kind}.png"), x, y,
                                     scale=base * 0.5 * scale)
    else:
        w, h, _ = config.INVENTORY_SWORD_IMAGE
        k = 2 * scale
        renderer.draw_image_rotated(str(config.PLAYER_IMAGE_DIR / "weapons" / f"{item.weapon}.png"), x, y, w * k, h * k, 60)


def _target_alive(target) -> bool:
    """맞힐 수 있는 상대인지 (허수아비는 쓰러져 있지 않음, 몬스터는 살아 있음)."""
    return getattr(target, "alive", True) and not getattr(target, "is_down", False)


def _target_center(target) -> tuple[float, float]:
    """상대 몸 가운데 (연속 칸 좌표). 허수아비는 칸 가운데 조금 위."""
    return target.center if hasattr(target, "center") else (target.col + 0.5, target.row + 0.7)


def _disc(renderer, cx: float, cy: float, radius: float, step: float, fill) -> None:
    """둥근 판을 가로 띠로 채운다 (step 높이씩). fill(left, bottom, right, top)."""
    y = -radius
    while y < radius:
        half = math.sqrt(max(0.0, radius * radius - (y + step / 2) ** 2))
        fill(cx - half, cy + y, cx + half, cy + y + step)
        y += step


def _thick_line(renderer, points, width: float, fill) -> None:
    """꺾은선을 width 굵기로 (작은 네모를 이어 찍음). fill(left, bottom, right, top)."""
    half = width / 2
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, half)))
        for k in range(n + 1):
            x, y = x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n
            fill(x - half, y - half, x + half, y + half)
