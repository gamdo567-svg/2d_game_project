"""무너진 방패병 테스트 (pico2d 없이): 정면 방어·느린 회전·찌르기 패링·방패 돌진(옆 튕김·벽 충돌 기절)·
충격파(회피 무적으로 못 넘고 점프로 넘음, 세 번 연속 점프)·남는 판정 없음·막힌 곳에서 멈추지 않음·맵 글자."""
import random
import unittest

from game import config
from game.combat.enemy_attack import AVOIDED, HIT, PARRIED, EnemyAttack
from game.combat.shockwave import Shockwave
from game.combat.strike import Strike
from game.enemies.sentinel import REST as S_REST
from game.enemies.sentinel import (CHARGE, CHARGING, DEAD, RECOVER, REGAIN, REST, SLAM, SLAMMING, THRUST, TURN,
                                   WALL_STUN, WINDUP, Sentinel, rotate_toward)
from game.input.input_state import Action, InputState
from game.player.player import Player
from game.scenes.field_scene import FieldScene
from game.world.grid import Grid
from game.world.tile_map import TileMap

DT = 1 / 120


def open_room(cols=20, rows=14):
    return lambda c, r: not (0 < c < cols - 1 and 0 < r < rows - 1)


def make(col=8, row=5, facing=(0, -1), is_wall=None):
    sn = Sentinel(col, row, is_wall or open_room(), rng=random.Random(0))
    sn.state, sn.state_left = REST, 0.0
    sn.facing = facing
    return sn


def placer(sn, player_tile, is_wall=None):
    wall = is_wall or open_room()

    def can_place(c, r):
        return all(not wall(*t) and t != player_tile for t in sn.body_tiles(c, r))
    return can_place


def run(sn, seconds, player_tile, can_place=None, until=None):
    can_place = can_place or placer(sn, player_tile)
    out = []
    for _ in range(int(seconds / DT)):
        sn.update(DT, player_tile, can_place)
        out += sn.attacks
        if until and until(sn):
            break
    return out


def room_scene(lines: list[str]):
    """글자 맵으로 장면 (P = 주인공, H = 방패병). 방패병은 깨어 있게."""
    text = "\n".join(lines)
    scene = FieldScene(Grid(len(lines[0]), len(lines), 64), TileMap.from_text(text))
    sn = scene.sentinels[0]
    sn.state, sn.state_left = REST, 0.0
    sn.rng = random.Random(0)
    scene.aggro.target = sn
    return scene, sn


def add_strike(scene, strike: Strike):
    """다음 장면 갱신에서 주인공이 이 공격을 낸 것처럼."""
    original = scene.player.update

    def update(dt, inp):
        original(dt, inp)
        scene.player.strikes = [strike]
        scene.player.update = original
    scene.player.update = update


class GuardTest(unittest.TestCase):
    def test_front_blocked_side_and_back_hit(self):
        sn = make(8, 5, facing=(0, -1))  # 아래(화면 앞)를 봄
        self.assertTrue(sn.blocks((8, 4)))  # 바로 앞
        self.assertTrue(sn.blocks((9, 3)))  # 앞 대각선
        self.assertFalse(sn.blocks((9, 5)))  # 옆
        self.assertFalse(sn.blocks((7, 6)))  # 옆 (윗칸)
        self.assertFalse(sn.blocks((8, 7)))  # 뒤

    def test_guard_direction_matches_view(self):
        """방어 방향 = 그림이 바라보는 방향 (view 와 같은 facing 을 씀)."""
        sn = make(8, 5)
        fronts = {"south": (8, 3), "north": (8, 8), "east": (10, 5), "west": (6, 6)}
        for facing in ((0, -1), (0, 1), (1, 0), (-1, 0)):
            sn.facing = facing
            for view, tile in fronts.items():
                self.assertEqual(sn.blocks(tile), view == sn.view, (facing, view))

    def test_scene_front_attack_no_damage_side_attack_damages(self):
        lines = ["#" * 12] + ["#" + "." * 10 + "#"] * 8 + ["#" * 12]
        lines[3] = "#....H.P...#"
        scene, sn = room_scene(lines)
        sn.facing = (1, 0)  # 주인공 쪽 (오른쪽)
        sn.state_left = 99.0
        inp = InputState()
        px, py = scene.player.col, scene.player.row
        add_strike(scene, Strike(px, py, (-1, 0), 2, 10, 3))
        scene.update(DT, inp)
        self.assertEqual(sn.hp, config.SENTINEL_MAX_HP)  # 정면: 막힘
        self.assertTrue(any(p.amount == config.SENTINEL_GUARD_POPUP for p in sn.popups))
        sn.facing = (0, 1)  # 위를 봄 → 주인공은 옆
        add_strike(scene, Strike(px, py, (-1, 0), 2, 10, 3))
        scene.update(DT, inp)
        self.assertEqual(sn.hp, config.SENTINEL_MAX_HP - 10)
        sn.facing = (-1, 0)  # 등을 보임
        add_strike(scene, Strike(px, py, (-1, 0), 2, 10, 3))
        scene.update(DT, inp)
        self.assertEqual(sn.hp, config.SENTINEL_MAX_HP - 20)

    def test_no_burn_or_charge_when_blocked(self):
        lines = ["#" * 12] + ["#" + "." * 10 + "#"] * 8 + ["#" * 12]
        lines[3] = "#....H.P...#"
        scene, sn = room_scene(lines)
        sn.facing, sn.state_left = (1, 0), 99.0
        add_strike(scene, Strike(scene.player.col, scene.player.row, (-1, 0), 2, 10, 3, element=config.BURN_ELEMENT))
        scene.update(DT, InputState())
        self.assertEqual(sn.burn.time_left, 0.0)


class TurnTest(unittest.TestCase):
    def test_rotate_toward(self):
        self.assertEqual(rotate_toward((0, -1), (1, 0)), (1, 0))
        self.assertEqual(rotate_toward((0, -1), (0, 1), lateral=-1), (-1, 0))  # 반대쪽: 주인공이 오른쪽(-)
        self.assertIn(rotate_toward((0, -1), (0, 1)), ((1, 0), (-1, 0)))

    def test_slow_turn_lets_player_hit_back(self):
        """뒤로 돌아가면 반대쪽까지 옆을 거쳐 두 번 돌아야 한다: 그동안 등을 칠 수 있다."""
        sn = make(8, 5, facing=(0, -1))
        behind = (8, 9)  # 등 뒤 (멀리)
        run(sn, config.SENTINEL_TURN_TIME * 0.9, behind)
        self.assertEqual(sn.state, TURN)
        self.assertEqual(sn.facing, (0, -1))
        self.assertFalse(sn.blocks((8, 7)))  # 아직 등이 열림
        run(sn, config.SENTINEL_TURN_TIME * 0.2, behind)
        self.assertIn(sn.facing, ((1, 0), (-1, 0)))  # 옆까지만
        run(sn, config.SENTINEL_TURN_TIME + 0.05, behind)
        self.assertEqual(sn.facing, (0, 1))
        self.assertGreaterEqual(config.SENTINEL_TURN_TIME * 2, 1.0)  # 한 바퀴 반 도는 데 1초 이상 (뒤 잡기 기회)

    def test_walks_only_forward(self):
        sn = make(8, 5, facing=(0, -1))
        run(sn, 3.0, (8, 1))  # 정면 아래 멀리 (돌진 조건이 되면 돌진할 수 있으니 대기를 걸어 둠)
        self.assertEqual(sn.col, 8)
        self.assertLess(sn.row, 5)


class ThrustTest(unittest.TestCase):
    def test_thrust_red_parryable_in_lane(self):
        sn = make(8, 5, facing=(1, 0))
        sn.slam_cooldown = 99.0
        attacks = run(sn, 1.0, (10, 5), until=lambda s: s.attacks)
        self.assertEqual(sn.pattern, THRUST)
        self.assertEqual(attacks[0].tiles, frozenset({(8, 5), (9, 5), (10, 5), (11, 5)}))  # 1 × n: 발 칸 + 앞 3칸 (2026-12-01)  # 발 칸 줄 앞 3칸
        self.assertTrue(attacks[0].parryable)

    def test_thrust_area_same_when_player_moves_up(self):
        """주인공이 윗줄로 가도 찌르기 범위는 늘 발 칸 줄 (2026-11-21 사용자: 위로 가면 히트박스가 달라짐)."""
        sn = make(8, 5, facing=(1, 0))
        self.assertFalse(sn.reaches_thrust((9, 6)))
        sn._start_thrust((9, 6))
        self.assertEqual(sn.target_tiles, frozenset({(8, 5), (9, 5), (10, 5), (11, 5)}))
        for facing, tiles in (((0, 1), {(8, 7), (8, 8), (8, 9)}), ((0, -1), {(8, 4), (8, 3), (8, 2)}),
                              ((-1, 0), {(7, 5), (6, 5), (5, 5)})):
            sn.facing = facing
            sn._start_thrust((0, 0))
            self.assertEqual(sn.target_tiles, frozenset(tiles) | ({(8, 5), (8, 6)} if facing[0] == 0 else {(8, 5)}), facing)

    def test_parried_fills_posture_no_stagger(self):
        grid = Grid(20, 14, 64)
        player = Player(grid, 10, 5)
        sn = make(8, 5, facing=(1, 0))
        sn.slam_cooldown = 99.0
        inp = InputState()
        result = None
        for _ in range(int(1.5 / DT)):
            sn.update(DT, (10, 5), placer(sn, (10, 5)))
            if sn.state == WINDUP and sn.state_left < 0.1 and player.state != "parry":
                inp.press(Action.PARRY)
            player.update(DT, inp)
            inp.begin_frame()
            for attack in sn.attacks:
                result = player.receive_attack(attack)
                if result == PARRIED:
                    sn.on_parried()
            if result:
                break
        self.assertEqual(result, PARRIED)
        self.assertAlmostEqual(sn.posture.value, config.POSTURE_PARRIED_GAIN)
        self.assertEqual(sn.state, RECOVER)  # 경직 없음 (몬스터형)


def corridor(length=14, wall_left=False, wall_right=False):
    """가로 통로: 방패병(H)이 왼쪽, 주인공(P)이 오른쪽."""
    lines = ["#" * (length + 2)]
    for row in range(5):
        lines.append("#" + "." * length + "#")
    lines.append("#" * (length + 2))
    return lines


class ChargeTest(unittest.TestCase):
    def charge_scene(self, lines):
        scene, sn = room_scene(lines)
        sn.facing = (1, 0)
        sn.slam_cooldown = 99.0
        return scene, sn

    def test_charge_unparryable_and_knocks_aside(self):
        lines = corridor()
        lines[3] = "#..H.....P.....#"  # 같은 줄 (발 칸) → 아래로 튕김
        scene, sn = self.charge_scene(lines)
        self.assertTrue(sn.can_charge((scene.player.col, scene.player.row)))
        inp = InputState()
        start_hp, start_row = scene.player.hp, scene.player.row
        pressed = False
        for _ in range(int(3.0 / DT)):
            if sn.state == CHARGING and not pressed:
                inp.press(Action.PARRY)  # 패링해도 막지 못함
                pressed = True
            scene.update(DT, inp)
            inp.begin_frame()
            if sn.charge_hit:
                break
        for _ in range(int(0.4 / DT)):
            scene.update(DT, inp)
        self.assertLess(scene.player.hp, start_hp)
        self.assertEqual(scene.player.row, start_row + config.SENTINEL_CHARGE["knock"])  # 가운데 줄: 방패 쪽(위)으로
        self.assertNotIn((scene.player.col, scene.player.row), sn.tiles)

    def test_upper_lane_knocked_up(self):
        lines = corridor()
        lines[2] = "#........P.....#"
        lines[3] = "#..H...........#"
        scene, sn = self.charge_scene(lines)
        inp = InputState()
        row0 = scene.player.row
        for _ in range(int(3.0 / DT)):
            scene.update(DT, inp)
        self.assertEqual(scene.player.row, row0 + 1)  # 위로 (벽까지 한 칸뿐)

    def test_center_line_vertical_goes_shield_side_or_open_side(self):
        """위로 돌진 (몸 1칸 너비라 늘 가운데): 방패를 든 왼쪽, 막혀 있으면 오른쪽."""
        for left_wall in (False, True):
            lines = ["#" * 7] + ["#.....#"] * 10 + ["#" * 7]
            lines[2] = "#..P..#"
            lines[9] = "#..H..#"
            if left_wall:
                lines = [ln[:1] + "#" + ln[2:] if 0 < i < len(lines) - 1 else ln for i, ln in enumerate(lines)]
                lines = [ln[:2] + "#" + ln[3:] if 0 < i < len(lines) - 1 and ln[2] == "." else ln
                         for i, ln in enumerate(lines)]
            scene, sn = room_scene(lines)
            sn.facing, sn.slam_cooldown = (0, 1), 99.0
            col0 = scene.player.col
            self.assertTrue(sn.can_charge((col0, scene.player.row)))
            inp = InputState()
            for _ in range(int(3.0 / DT)):
                scene.update(DT, inp)
            self.assertEqual(scene.player.col < col0, not left_wall, left_wall)
            self.assertFalse(scene.tile_map.is_wall(scene.player.col, scene.player.row))

    def test_both_sides_blocked_damage_only_and_stops(self):
        # 아래는 벽, 위는 방패병 몸(윗칸)이 지나갈 길이라 튕길 자리가 없음 → 피해만, 방패병은 기절 없이 멈춤
        lines = ["#" * 16, "#..............#", "#..H.....P.....#", "#" * 16]
        scene, sn = room_scene(lines)
        sn.facing, sn.slam_cooldown = (1, 0), 99.0
        inp = InputState()
        col0, row0 = scene.player.col, scene.player.row
        states = set()
        for _ in range(int(4.0 / DT)):
            scene.update(DT, inp)
            states.add(sn.state)
        self.assertLess(scene.player.hp, scene.player.max_hp)
        self.assertNotIn(WALL_STUN, states)
        self.assertNotIn((scene.player.col, scene.player.row), sn.tiles)

    def test_charge_reaches_at_max_range(self):
        """돌진을 시작하는 가장 먼 거리에서도 주인공에게 닿는다 (예전: 7칸에서 시작해 6칸 가고 바로 앞에서 멈춤)."""
        spec = config.SENTINEL_CHARGE
        self.assertLessEqual(spec["max"], spec["tiles"])
        lines = corridor()
        lines[3] = "#." + "H" + "." * (spec["max"] - 1) + "P" + "." * (12 - spec["max"]) + "#"
        scene, sn = self.charge_scene(lines)
        self.assertEqual(sn.distance_to((scene.player.col, scene.player.row)), spec["max"])
        self.assertTrue(sn.can_charge((scene.player.col, scene.player.row)))
        inp = InputState()
        for _ in range(int(3.0 / DT)):
            scene.update(DT, inp)
        self.assertLess(scene.player.hp, scene.player.max_hp)

    def test_charge_area_three_wide_symmetric(self):
        for facing in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sn = make(8, 5, facing=facing)
            sn._start_charge()
            fx, _ = facing
            lanes = {t[1] if fx else t[0] for t in sn.target_tiles}
            center = sn.row if fx else sn.col
            self.assertEqual(lanes, {center - 1, center, center + 1}, facing)

    def test_side_lane_hit_pushed_out_of_swath(self):
        lines = ["#" * 16] + ["#" + "." * 14 + "#"] * 7 + ["#" * 16]
        lines[5] = "#..H...........#"
        lines[6] = "#........P.....#"  # 발 칸 줄 바로 아래 줄 (돌진 범위 옆 줄)
        scene, sn = room_scene(lines)
        sn.facing, sn.slam_cooldown, sn.charge_cooldown = (1, 0), 99.0, 0.0
        row0 = scene.player.row
        self.assertTrue(sn.can_charge((scene.player.col, row0)))
        inp = InputState()
        for _ in range(int(2.5 / DT)):
            scene.update(DT, inp)
        self.assertLess(scene.player.hp, scene.player.max_hp)
        self.assertLessEqual(scene.player.row, sn.row - 2)  # 범위(발 칸 줄 ±1) 밖 아래로

    def test_direction_fixed_while_charging(self):
        sn = make(3, 5, facing=(1, 0))
        sn.slam_cooldown = 99.0
        run(sn, 1.0, (8, 5), until=lambda s: s.state == CHARGING)
        run(sn, 0.3, (3, 1))  # 주인공이 옆으로 비켜도 방향은 그대로
        self.assertEqual(sn.charge_dir, (1, 0))
        self.assertEqual(sn.row, 5)
        self.assertGreater(sn.col, 3)


class WallCrashTest(unittest.TestCase):
    def setUp(self):
        self.wall = lambda c, r: not (0 < c < 13 and 0 < r < 13)  # 오른쪽 벽은 c = 13
        self.sn = make(7, 5, facing=(1, 0), is_wall=self.wall)  # 6칸 돌진이면 벽(13)에 닿음
        self.sn.slam_cooldown = 99.0

    def test_crash_stuns_and_drops_guard(self):
        sn = self.sn
        player = (9, 9)  # 몸 앞 반평면, 옆으로 멀어 돌진 길 밖 (lateral 을 넉넉히)
        sn.charge_cooldown = 0.0
        sn._start_charge()
        attacks = run(sn, 3.0, player, placer(sn, player, self.wall), until=lambda s: s.state == WALL_STUN)
        self.assertEqual(sn.state, WALL_STUN)
        self.assertEqual(sn.col, 12)  # 벽 바로 앞
        self.assertFalse(sn.guard_up)
        self.assertFalse(sn.blocks((13, 5)))
        self.assertEqual(sn.target_tiles, frozenset())
        self.assertEqual(attacks, [])
        self.assertGreater(sn.charge_cooldown, 0.0)
        later = run(sn, config.SENTINEL_WALL_STUN["stun"] * 0.9, player, placer(sn, player, self.wall))
        self.assertEqual(later, [])  # 기절 중 판정 없음
        run(sn, config.SENTINEL_WALL_STUN["stun"] * 0.2, player, placer(sn, player, self.wall))
        self.assertEqual(sn.state, REGAIN)
        self.assertFalse(sn.guard_up)
        run(sn, config.SENTINEL_WALL_STUN["regain"] + 0.02, player, placer(sn, player, self.wall))
        self.assertTrue(sn.guard_up)

    def test_no_charge_into_adjacent_wall(self):
        sn = make(12, 5, facing=(1, 0), is_wall=self.wall)
        self.assertFalse(sn.can_charge((12, 1)))
        sn = make(11, 5, facing=(1, 0), is_wall=self.wall)
        self.assertLess(len(sn.charge_path()), config.SENTINEL_CHARGE["min_path"])

    def test_basic_walk_into_wall_no_stun(self):
        sn = make(12, 5, facing=(1, 0), is_wall=self.wall)
        sn.slam_cooldown = 99.0
        states = {sn.state}
        for _ in range(int(4.0 / DT)):
            sn.update(DT, (12, 11), placer(sn, (12, 11), self.wall))
            states.add(sn.state)
        self.assertNotIn(WALL_STUN, states)


class ShockwaveTest(unittest.TestCase):
    def test_each_tile_once_and_walls_block(self):
        wall = lambda c, r: c == 7 and r != 0  # 세로 벽 (아래 끝만 열림)
        wave = Shockwave((5.5, 5.5), wall, speed=5.0, max_radius=6.0)
        seen = []
        while not wave.finished:
            seen += wave.update(DT)
        self.assertEqual(len(seen), len(set(seen)))
        self.assertIn((6, 5), seen)
        self.assertNotIn((8, 5), seen)  # 벽 너머
        self.assertNotIn((7, 5), seen)  # 벽 칸

    def test_dodge_invincibility_does_not_avoid_but_jump_does(self):
        grid = Grid(20, 14, 64)
        attack = EnemyAttack(frozenset((c, r) for c in range(1, 19) for r in range(1, 13)), 15,
                             parryable=False, dodgeable=False, jumpable=True)
        dodger = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.DODGE)
        dodger.update(DT, inp)
        dodger.update(DT, InputState())
        self.assertTrue(dodger.is_invincible)
        self.assertEqual(dodger.receive_attack(attack), HIT)
        jumper = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.JUMP)
        for _ in range(int(0.3 / DT)):
            jumper.update(DT, inp)
            inp.begin_frame()
        self.assertEqual(jumper.receive_attack(attack), AVOIDED)
        parrier = Player(grid, 5, 5)
        inp = InputState()
        inp.press(Action.PARRY)
        parrier.update(DT, inp)
        self.assertEqual(parrier.receive_attack(attack), HIT)

    def test_three_jumps_clear_three_rings(self):
        """세 번 내려찍기를 주인공이 고리가 오는 때에 맞춰 세 번 점프해 모두 넘는다 (정상 조작으로 가능한 간격)."""
        lines = ["#" * 16] + ["#" + "." * 14 + "#"] * 10 + ["#" * 16]
        lines[6] = "#....H..P......#"
        scene, sn = room_scene(lines)
        sn.facing = (0, 1)  # 옆을 보게 (찌르기·돌진 안 함)
        sn._start_slam()
        inp = InputState()
        tile = (scene.player.col, scene.player.row)
        hp0 = scene.player.hp
        jumps = 0
        for _ in range(int(5.0 / DT)):
            soon = [w.time_to(tile) for w in sn.shockwaves]
            if sn.state == WINDUP:  # 첫 고리: 찍는 순간 + 거리
                soon.append(sn.state_left + 2.5 / config.SENTINEL_SHOCKWAVE["speed"])
            elif sn.state == SLAMMING:
                soon.append(sn.state_left + 2.5 / config.SENTINEL_SHOCKWAVE["speed"])
            if any(t is not None and 0.28 <= t <= 0.31 for t in soon) and not inp.is_held(Action.JUMP):
                inp.press(Action.JUMP)
                jumps += 1
            elif inp.is_held(Action.JUMP):
                inp.release(Action.JUMP)
            scene.update(DT, inp)
            inp.begin_frame()
        self.assertEqual(scene.player.hp, hp0)
        self.assertGreaterEqual(jumps, 3)
        self.assertGreater(config.SENTINEL_SLAM["interval"], config.PLAYER_JUMP_DURATION)

    def test_standing_player_hit_by_each_ring(self):
        sn = make(5, 5, facing=(0, 1))
        sn._start_slam()
        hits = [a for a in run(sn, 5.0, (8, 5), can_place=lambda c, r: True) if (8, 5) in a.tiles]
        self.assertEqual(len(hits), config.SENTINEL_SLAM["count"])
        self.assertTrue(all(a.jumpable and not a.dodgeable and not a.parryable for a in hits))


class CleanupTest(unittest.TestCase):
    def test_death_clears_windup_but_rings_continue(self):
        sn = make(5, 5, facing=(0, 1))
        sn._start_slam()
        run(sn, config.SENTINEL_SLAM["windup"] + 0.05, (12, 5), can_place=lambda c, r: True)
        self.assertEqual(sn.state, SLAMMING)
        self.assertEqual(len(sn.shockwaves), 1)
        sn.take_hit(10_000, (1, 0))
        self.assertEqual(sn.state, DEAD)
        self.assertEqual(sn.target_tiles, frozenset())
        attacks = run(sn, 2.0, (12, 5), can_place=lambda c, r: True)
        self.assertTrue(attacks)  # 이미 나간 고리는 끝까지
        self.assertEqual(len(sn.shockwaves), 0)
        self.assertEqual(sum(1 for a in attacks if (9, 5) in a.tiles), 1)  # 남은 찍기는 취소 (고리 하나뿐)

    def test_posture_stun_mid_charge_stops_and_opens_guard(self):
        sn = make(3, 5, facing=(1, 0))
        sn.slam_cooldown = 99.0
        run(sn, 1.0, (9, 5), until=lambda s: s.state == CHARGING)
        sn.posture.value = 0.9
        sn.on_perfect_dodged()
        self.assertFalse(sn.guard_up)
        col = sn.col
        attacks = run(sn, 1.0, (9, 5))
        self.assertEqual(attacks, [])
        self.assertLessEqual(sn.col - col, 1)  # 걷던 한 칸만 마저

    def test_discharge_cancels_charge(self):
        sn = make(3, 5, facing=(1, 0))
        sn.slam_cooldown = 99.0
        run(sn, 1.0, (9, 5), until=lambda s: s.state == CHARGING)
        sn.add_charge()
        self.assertTrue(sn.discharge())
        self.assertEqual(sn.state, REST)


class RobustnessTest(unittest.TestCase):
    def test_narrow_corridor_with_monsters_never_stuck_or_crash_loop(self):
        """좁은 통로·다른 몬스터·닿지 않는 주인공: 돌진이 대기 시간마다 한 번을 넘지 않고, 한 상태에 영원히 머물지 않는다."""
        lines = ["#" * 20, "#..................#", "#.####.##########..#", "#.#H#..#.........P.#",
                 "#.#.#..#G.........#", "#..................#", "#" * 20]
        lines = [ln.ljust(20, "#")[:20] for ln in lines]
        scene, sn = room_scene(lines)
        inp = InputState()
        leash = config.AGGRO_LEASH
        config.AGGRO_LEASH = 99  # 닿지 않는 먼 주인공에게 끌린 채로 (어그로 풀림은 test_aggro)
        self.addCleanup(setattr, config, "AGGRO_LEASH", leash)
        crashes = charges = 0
        prev = sn.state
        longest, same_for = 0.0, 0.0
        seconds = 30.0
        for _ in range(int(seconds / DT)):
            scene.update(DT, inp)
            if sn.state != prev:
                crashes += sn.state == WALL_STUN
                charges += sn.state == CHARGING
                same_for = 0.0
            same_for += DT
            longest = max(longest, same_for)
            prev = sn.state
        self.assertLessEqual(charges, seconds / config.SENTINEL_CHARGE["cooldown"] + 1)
        self.assertLessEqual(crashes, charges)
        self.assertLess(longest, 6.0)

    def test_open_room_fight_runs(self):
        lines = ["#" * 18] + ["#" + "." * 16 + "#"] * 10 + ["#" * 18]
        lines[3] = "#..H.............#"
        lines[8] = "#...........P....#"
        scene, sn = room_scene(lines)
        inp = InputState()
        patterns = set()
        for _ in range(int(40.0 / DT)):
            scene.update(DT, inp)
            if sn.pattern:
                patterns.add(sn.pattern)
        self.assertTrue(patterns)  # 무언가 함


class SpriteTest(unittest.TestCase):
    def test_segment_frame(self):
        from game.enemies.sentinel import segment_frame
        segs = ((0.0, 0.5, 0, 3), (0.5, 1.0, 7, 4))
        self.assertEqual(segment_frame(segs, 0.0), 0)
        self.assertEqual(segment_frame(segs, 0.49), 3)
        self.assertEqual(segment_frame(segs, 0.51), 7)
        self.assertEqual(segment_frame(segs, 1.0), 4)

    def test_sheets_exist_and_cover_frames(self):
        from PIL import Image
        for name, anim in config.SENTINEL_ANIMS.items():
            top = max(max(f0, f1) for _, _, f0, f1 in anim["segments"])
            for view in ("south", "east", "north"):
                for suffix in ("", "_black", "_white"):
                    path = config.SENTINEL_IMAGE_DIR / f"{anim['sheet']}_{view}{suffix}.png"
                    with Image.open(path) as im:
                        self.assertEqual(im.height, config.SENTINEL_SPRITE_SIZE)
                        self.assertGreater(im.width // config.SENTINEL_SPRITE_SIZE, top, (name, view))

    def test_every_state_has_a_sheet(self):
        sn = make()
        for state in (S_REST, TURN, WINDUP, CHARGING, SLAMMING, RECOVER, WALL_STUN, REGAIN, DEAD):
            sn.state = state
            for pattern in (THRUST, CHARGE, SLAM):
                sn.pattern = pattern
                self.assertIsNotNone(sn.sprite_frame(), (state, pattern))

    def test_west_is_flipped_east(self):
        sn = make(facing=(-1, 0))
        path, _, flip = sn.sprite_frame()
        self.assertIn("_east", path)
        self.assertTrue(flip)


class MapTest(unittest.TestCase):
    def test_letter_h(self):
        m = TileMap.from_text("#####\n#...#\n#.H.#\n#####")
        self.assertEqual(m.sentinels, [(2, 1)])
        self.assertFalse(m.is_wall(2, 1))

    def test_field_map_has_sentinel(self):
        m = TileMap.load(config.FIELD_MAP_PATH)
        self.assertEqual(len(m.sentinels), 1)
        c, r = m.sentinels[0]
        self.assertFalse(m.is_wall(c, r + 1))


if __name__ == "__main__":
    unittest.main()
