"""함정 2차 그리기 (2026-11-30): 화살 발사 벽·굴러오는 바위·불길 분출구·전기 기둥.

장면(FieldScene)이 부른다. renderer 메서드로만 그리고 pico2d 는 import 하지 않는다.
- draw_trap_floor: 바닥 층 — 압력판, 예고 칸(화살 길 옅은 빨강 · 불길·바위 길 노랑 · 번개 칸 하늘색), 벽에 박힌 구멍·쇠창살, 바위 그림자
- trap_actors: 인물과 함께 행(row) 순서로 그릴 것 — 날아가는 화살, 불기둥, 굴러오는 바위, 전기 기둥과 번개 띠
"""
from __future__ import annotations

import math
import random

from game import config
from game.combat.traps import ACTIVE, GONE, IDLE, ROLL, RUMBLE, WARN2
from game.enemies.golem import _lerp_color

IMG = config.TRAP_IMAGE_DIR
ANGLE = {(1, 0): 0.0, (0, 1): 90.0, (-1, 0): 180.0, (0, -1): -90.0}


def _warn(renderer, grid, tiles, kind: str, strength: float, inset: int = 4) -> None:
    faint, strong = config.COLOR_WARN[kind]
    color = _lerp_color(faint, strong, max(0.0, min(1.0, strength)))
    color = _lerp_color(config.COLOR_BACKGROUND, color, 0.55 + 0.45 * strength)
    for col, row in tiles:
        renderer.fill_tile(grid, col, row, color, inset=inset)


def _wall_mount(renderer, grid, name: str, col: int, row: int, opacity: float = 1.0) -> None:
    """벽 칸 앞면 가운데에 붙은 그림 (32×32)."""
    x, y = grid.tile_to_pixel(col, row)
    renderer.draw_image_centered(str(IMG / name), x, y, opacity=opacity)


def draw_trap_floor(renderer, grid, scene) -> None:
    player = (scene.player.col, scene.player.row)
    s = config.RENDER_SCALE
    for col, row in scene.plates:  # 압력판 (밟고 있거나 바위가 움직이는 동안 눌림)
        boulder = scene.plate_links.get((col, row))
        down = (col, row) == player or (boulder is not None and boulder.state in (RUMBLE, ROLL))
        x, y = grid.tile_to_pixel(col, row)
        renderer.draw_image_centered(str(IMG / ("plate_down.png" if down else "plate.png")), x, y)
    for trap in scene.arrow_traps:
        _wall_mount(renderer, grid, "slit.png", trap.col, trap.row)
        if trap.warning:  # 앞길 옅은 빨강 (패링 가능), 구멍이 번쩍
            _warn(renderer, grid, trap.path, "parryable", trap.warn_progress * 0.6, inset=12)
            x, y = grid.tile_to_pixel(trap.col, trap.row)
            if int(trap.warn_progress * 10) % 2 == 0:
                renderer.fill_glow(x - 4 * s, y - 6 * s, x + 4 * s, y + 6 * s, 0.35)
    for vent in scene.flame_vents:
        _wall_mount(renderer, grid, "grate.png", vent.col, vent.row)
        name, p = vent.phase
        if name == WARN2:
            _warn(renderer, grid, vent.tiles, "unparryable", p)
        elif name == ACTIVE:  # 뿜는 동안은 옅게 (불기둥이 보이게)
            _warn(renderer, grid, vent.tiles, "unparryable", 0.15, inset=14)
    for boulder in scene.boulder_traps:
        _draw_hole(renderer, grid, boulder)
        if boulder.state == RUMBLE:
            _warn(renderer, grid, boulder.path_area(), "unparryable",
                  1.0 - boulder.state_left / config.TRAP_BOULDER["rumble"])
        elif boulder.state == ROLL:
            _warn(renderer, grid, boulder.path_area(), "unparryable", 1.0, inset=10)
            cx, cy = boulder.center
            px, py = grid.origin_x + cx * grid.tile_size, grid.origin_y + cy * grid.tile_size
            r = config.TRAP_BOULDER["width"] * grid.tile_size * 0.42 * _emerge_scale(boulder)
            base = py - grid.tile_size * 0.5 + 9 * s  # 바위가 바닥을 디딘 자리 (그림의 아래 끝보다 조금 위)
            for k in range(6):  # 바닥 그림자: 위아래로 갈수록 좁아지는 띠를 겹쳐 둥글게, 바위 밑에 깔림
                w = math.sqrt(1.0 - (k / 6) ** 2)
                h = (1.0 - k / 6) * 12 * s
                renderer.fill_shade(px - r * w, base - h * 0.5, px + r * w, base + h * 0.5, 0.08)
    for pair in scene.tesla_pairs:
        name, p = pair.phase
        if name == WARN2:
            _warn(renderer, grid, pair.tiles, "jump_only", p)
        elif name == ACTIVE:  # 번개가 흐르는 동안은 옅게 (번개가 보이게)
            _warn(renderer, grid, pair.tiles, "jump_only", 0.2, inset=14)


def _draw_hole(renderer, grid, boulder) -> None:
    """벽의 바위 굴: 바위 폭(3칸)만큼 어두운 굴 입구, 안쪽 깊은 곳에 바위가 작게 보임 (멀리 있는 것처럼).
    예고 동안 바위가 덜컹거리며 입구 쪽으로 다가와 커지고, 입구에서 흙먼지가 떨어진다."""
    spec = config.TRAP_BOULDER_SPRITE
    s = config.RENDER_SCALE
    t = grid.tile_size
    x, y = grid.tile_to_pixel(boulder.col, boulder.row)
    dx, _ = boulder.d
    half = config.TRAP_BOULDER["width"] / 2 * t
    ox, oy = (t * 0.45, half) if dx else (half, t * 0.45)  # 굴 입구 반폭 (가로·세로)
    renderer.fill_shade(x - ox, y - oy, x + ox, y + oy, 0.75)
    renderer.fill_shade(x - ox + 6 * s, y - oy + 6 * s, x + ox - 6 * s, y + oy - 6 * s, 0.6)  # 안쪽은 더 어두움
    if boulder.state not in (IDLE, RUMBLE):
        return
    scale = spec["hole_scale"]
    jx = jy = 0.0
    if boulder.state == RUMBLE:
        p = 1.0 - boulder.state_left / config.TRAP_BOULDER["rumble"]
        scale += (spec["mouth_scale"] - spec["hole_scale"]) * p * p
        jx = (1 if int(boulder.time * 40) % 2 else -1) * (1 + 2 * p) * s
        jy = (1 if int(boulder.time * 33) % 2 else -1) * s
        rng = random.Random(int(boulder.time * 24))
        for _ in range(int(3 + 6 * p)):  # 입구 가장자리에서 흙먼지·돌가루가 떨어짐
            fx = x + rng.uniform(-ox, ox)
            fy = y + oy * 0.6 - rng.uniform(0, 1) * 14 * s
            renderer.fill_rect(fx, fy, fx + s, fy + s * 2, (150, 132, 110))
    size = round(spec["frame"] * s * scale)
    renderer.draw_sprite_frame(str(IMG / "boulder_rest.png"), 0, spec["frame"], spec["frame"],
                               x + jx, y - size * 0.5 + jy, size, size)


def _emerge_scale(boulder) -> float:
    """굴에서 막 나온 바위는 입구 크기에서 제 크기로 커진다 (굴 안 → 바깥, 원근)."""
    spec = config.TRAP_BOULDER_SPRITE
    if boulder.state != ROLL:
        return 1.0
    p = min(1.0, boulder.pos / max(1e-6, config.TRAP_BOULDER["speed"] * spec["emerge"]))
    return spec["mouth_scale"] + (1.0 - spec["mouth_scale"]) * p


def trap_actors(scene) -> list:
    """(정렬 행, 그리기 함수) 목록. 행이 클수록(위쪽·먼 쪽) 먼저 그린다."""
    actors = []
    for trap in scene.arrow_traps:
        for arrow in trap.arrows:
            actors.append((arrow.y - 0.5, lambda r, g, a=arrow: _draw_arrow(r, g, a)))
    for vent in scene.flame_vents:
        if vent.phase[0] in (ACTIVE, WARN2):  # 불줄기가 덮는 칸 중 가장 앞(아래) 줄보다 앞에 그림
            front = min([row for _, row in vent.tiles] + [vent.row])
            actors.append((front - 0.1, lambda r, g, v=vent: _draw_flame_jet(r, g, v)))
    for boulder in scene.boulder_traps:
        if boulder.state == ROLL:
            actors.append((boulder.center[1] - 1.0, lambda r, g, b=boulder: _draw_boulder(r, g, b)))
    for pair in scene.tesla_pairs:
        for col, row in (pair.a, pair.b):
            actors.append((row, lambda r, g, c=col, w=row, p=pair: _draw_pillar(r, g, c, w, p)))
        if pair.phase[0] in (ACTIVE, WARN2):  # 바닥 가까이 흐르는 번개: 그 줄의 인물보다 앞
            actors.append((min(pair.a[1], pair.b[1]) - 0.1, lambda r, g, p=pair: _draw_arc(r, g, p)))
    return actors


def _draw_arrow(renderer, grid, arrow) -> None:
    """화살 (1.5배) + 지나온 길에 흰 줄무늬 잔상 (빠르게 날아오는 게 보이게)."""
    s = config.RENDER_SCALE
    x, y = grid.origin_x + arrow.x * grid.tile_size, grid.origin_y + arrow.y * grid.tile_size
    y += 10 * s  # 허리 높이로 날아감
    dx, dy = arrow.d
    for k, color in ((1, (255, 250, 230)), (2, (220, 210, 190)), (3, (170, 160, 145))):
        back = k * 0.45 * grid.tile_size
        x0, y0 = x - dx * back, y - dy * back
        x1, y1 = x - dx * (back + 0.4 * grid.tile_size), y - dy * (back + 0.4 * grid.tile_size)
        renderer.draw_line(x0, y0, x1, y1, color)
        renderer.draw_line(x0 + dy * s, y0 + dx * s, x1 + dy * s, y1 + dx * s, color)
    renderer.draw_image_rotated(str(IMG / "arrow.png"), x, y, 36 * s, 11 * s, ANGLE[arrow.d])


def _draw_flame_jet(renderer, grid, vent) -> None:
    """불줄기 (PixelLab 이펙트): 벽의 쇠창살에서 열린 쪽으로 뿜어 나가 length 칸을 덮는다.
    예고 동안 창살에서 연기·불티가 새고 끝 무렵 불혀가 날름거리며, 뿜기 시작하면 분출구부터 순식간에 뻗고 끝에 사그라든다."""
    jet = config.TRAP_FLAME_JET
    s = config.RENDER_SCALE
    fw, fh = jet["frame"]
    nx, _ = jet["nozzle"]
    name, p = vent.phase
    x, y = grid.tile_to_pixel(vent.col, vent.row)
    dx, dy = vent.d
    frame = int(vent.time * jet["fps"]) % jet["frames"]
    if name == WARN2:
        _draw_vent_smoke(renderer, grid, vent)
        if p < 0.55:
            return
        lick = (p - 0.55) / 0.45  # 불혀가 창살 밖으로 날름
        visible = nx + round((10 + 14 * lick) * (0.6 + 0.4 * abs(math.sin(vent.time * 23))))
        opacity = 0.85
    else:
        grow = min(1.0, p * config.TRAP_FLAME["burn"] / jet["grow"])
        visible = nx + round((fw - nx) * grow)
        left = (1.0 - p) * config.TRAP_FLAME["burn"]
        opacity = min(1.0, left / jet["fade"])
    reach = (fw / 2 - nx) * s + jet["mouth"] * grid.tile_size  # 벽 칸 가운데 → 프레임 가운데
    renderer.draw_frame_rotated(str(IMG / "flame_jet.png"), frame, fw, fh, x + dx * reach, y + dy * reach, s,
                                ANGLE[vent.d], visible_width=visible, opacity=opacity)


def _draw_vent_smoke(renderer, grid, vent) -> None:
    """예고: 쇠창살에서 연기가 새고 불티가 튐 (점점 세짐)."""
    s = config.RENDER_SCALE
    _, p = vent.phase
    x, y = grid.tile_to_pixel(vent.col, vent.row)
    dx, dy = vent.d
    rng = random.Random(int(vent.time * 20))
    for _ in range(int(2 + p * 8)):
        d = rng.uniform(0.2, 0.9) * grid.tile_size
        ox = dx * d + rng.uniform(-10, 10) * s
        oy = dy * d + rng.uniform(-6, 10) * s
        if rng.random() < 0.4:
            renderer.fill_rect(x + ox, y + oy, x + ox + 2 * s, y + oy + 2 * s, (255, 170, 60))
        else:
            renderer.fill_shade(x + ox - 4 * s, y + oy - 3 * s, x + ox + 4 * s, y + oy + 3 * s, 0.25 + 0.2 * p)


def _draw_boulder(renderer, grid, boulder) -> None:
    """3D 로 계산한 바위가 굴러가는 방향으로 실제로 돌며 온다 (깎인 면이 위에서 앞으로 넘어옴).
    바닥을 디딘 자리(아래 끝)는 굴러가는 줄의 칸 아래 끝, 지나온 자리에 흙먼지."""
    spec = config.TRAP_BOULDER_SPRITE
    s = config.RENDER_SCALE
    cx, cy = boulder.center
    x, y = grid.origin_x + cx * grid.tile_size, grid.origin_y + cy * grid.tile_size
    dx, dy = boulder.d
    turn = boulder.roll_angle / 360.0 * spec["frames"]
    forward = boulder.d in ((0, -1), (1, 0))  # 그림을 만든 방향 (보는 사람 쪽 / 오른쪽)
    frame = int(turn if forward else -turn) % spec["frames"]
    sheet = "boulder_roll_v.png" if dy else "boulder_roll_h.png"
    rng = random.Random(int(boulder.time * 12))
    for k in range(1, 5):  # 지나온 자리에 흙먼지 (멀수록 옅고 큼)
        back = k * 0.45 * grid.tile_size
        size = (6 + 4 * k) * s
        jx = rng.uniform(-14, 14) * s
        mx = x - dx * back + (jx if dy else 0)
        my = y - grid.tile_size * 0.35 - dy * back + (jx * 0.4 if dx else 0)
        renderer.fill_mist(mx - size, my - size * 0.5, mx + size, my + size * 0.5, 0.16 * (1 - k / 5))
    size = round(spec["frame"] * s * _emerge_scale(boulder))
    bob = (1 if frame % 4 < 2 else 0) * s  # 깎인 면이 바닥을 디딜 때마다 살짝 덜컹
    renderer.draw_sprite_frame(str(IMG / sheet), frame, spec["frame"], spec["frame"],
                               x, y - grid.tile_size * 0.5 - 3 * s + bob, size, size)


def _orb(grid, col: int, row: int, flip: bool) -> tuple[float, float]:
    """전기 기둥 전극 구의 화면 좌표 (flip: 그림을 뒤집어 전극이 왼쪽)."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    w, _ = spec["size"]
    ox, oy = spec["orb"]
    x, _ = grid.tile_to_pixel(col, row)
    bottom = grid.origin_y + row * grid.tile_size - spec["sink"] * s
    off = (ox - w / 2) * s
    return x + (-off if flip else off), bottom + oy * s


def _draw_pillar(renderer, grid, col: int, row: int, pair) -> None:
    """전기 기둥 (PixelLab): 받침 옆 낮은 자리의 전극 구가 짝 기둥을 바라봄 (오른쪽 기둥은 뒤집음).
    예고 동안 전극 구가 점점 밝아지며 잔 스파크가 튐."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    w, h = spec["size"]
    x, _ = grid.tile_to_pixel(col, row)
    bottom = grid.origin_y + row * grid.tile_size - spec["sink"] * s
    flip = (col, row) == max(pair.a, pair.b)
    renderer.draw_sprite_frame(str(IMG / "tesla.png"), 0, w, h, x, bottom, w * s, h * s, flip_horizontal=flip)
    name, p = pair.phase
    if name not in (WARN2, ACTIVE):
        return
    strength = p if name == WARN2 else 1.0 - 0.6 * p
    ex, ey = _orb(grid, col, row, flip)
    r = (4 + 6 * strength) * s
    renderer.fill_glow(ex - r, ey - r, ex + r, ey + r, 0.25 + 0.4 * strength)
    rng = random.Random(int(pair.time * 30) + col * 7)
    for _ in range(int(2 + 5 * strength)):  # 전극 둘레 잔 스파크 (짧게 꺾인 선)
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(3, 7 + 5 * strength) * s
        mx, my = ex + math.cos(a) * d * 0.5 + rng.uniform(-2, 2) * s, ey + math.sin(a) * d * 0.5
        renderer.draw_line(ex, ey, mx, my, (200, 240, 255))
        renderer.draw_line(mx, my, ex + math.cos(a) * d, ey + math.sin(a) * d, (120, 200, 255))


def _bolt(rng, x0: float, y0: float, x1: float, y1: float, sag: float, rough: float, depth: int = 5) -> list:
    """두 점 사이 번개 점들: 가운데가 바닥 쪽으로 sag 만큼 처지고, 반씩 나눌 때마다 작아지는 꺾임 (큰 꺾임 안 작은 꺾임)."""
    pts = [(x0, y0), (x1, y1)]
    amp = rough
    for _ in range(depth):
        out = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            out.append(((ax + bx) / 2 + rng.uniform(-amp, amp) * 0.4, (ay + by) / 2 + rng.uniform(-amp, amp)))
            out.append((bx, by))
        pts = out
        amp *= 0.55
    n = len(pts) - 1
    return [(px, py - sag * math.sin(math.pi * i / n)) for i, (px, py) in enumerate(pts)]


def _draw_arc(renderer, grid, pair) -> None:
    """두 기둥의 낮은 전극 사이 번개 (점프로 넘는 하단 공격): 전극에서 바닥 가까이 처지며 흐르고 바닥에 불티가 튐.
    예고 끝 무렵에는 양쪽 전극에서 가는 선도 번개가 가운데로 더듬어 나오고, 이어지는 순간 굵은 번개 + 바닥 빛,
    뒤로는 잦아든다. 흰 심 2 픽셀 + 푸른 번짐, 0.04초마다 모양이 바뀜."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    name, p = pair.phase
    (ac, ar), (bc, br) = sorted((pair.a, pair.b))
    x0, y0 = _orb(grid, ac, ar, False)
    x1, y1 = _orb(grid, bc, br, True)
    floor = grid.origin_y + ar * grid.tile_size + spec["sag_floor"] * s
    sag = y0 - floor
    rng = random.Random(int(pair.time * 25) * 31 + ac)
    if name == WARN2:  # 선도 번개: 양쪽에서 가운데로 더듬어 나옴 (끝 40%)
        if p < 0.6:
            return
        reach = (p - 0.6) / 0.4 * 0.45
        for sx, sy, sign in ((x0, y0, 1), (x1, y1, -1)):
            ex = sx + sign * (x1 - x0) * reach
            pts = _bolt(rng, sx, sy, ex, sy - sag * reach * 1.2, 0.0, 5 * s, depth=3)
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                renderer.draw_line(ax, ay, bx, by, (170, 225, 255))
        return
    fresh = p < config.TRAP_TESLA["strike"] / config.TRAP_TESLA["arc"]  # 판정이 있는 순간: 굵고 밝게
    strands = 3 if fresh else (2 if p < 0.7 else 1)
    renderer.fill_glow(x0, floor - 6 * s, x1, floor + 10 * s, 0.45 if fresh else 0.22 * (1 - p))  # 번개 아래 바닥 빛
    for k in range(strands):
        pts = _bolt(rng, x0, y0, x1, y1, sag + rng.uniform(-3, 2) * s, (9 if k == 0 else 13) * s)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if k == 0:
                g = (4 if fresh else 3) * s  # 점마다 작은 번짐 (겹쳐서 번개를 따라 퍼진 빛)
                renderer.fill_glow(ax - g, ay - g, ax + g, ay + g, 0.14 if fresh else 0.09)
                renderer.draw_line(ax, ay, bx, by, (255, 255, 255))
                renderer.draw_line(ax, ay + 1, bx, by + 1, (255, 255, 255) if fresh else (190, 235, 255))
                renderer.draw_line(ax, ay + s + 1, bx, by + s + 1, (110, 190, 255))
                renderer.draw_line(ax, ay - s, bx, by - s, (110, 190, 255))
            else:
                renderer.draw_line(ax, ay, bx, by, (150, 215, 255))
        if k == 0:  # 바닥 가까이 닿은 자리에서 불티
            low = min(pts, key=lambda q: q[1])
            for _ in range(5 if fresh else 2):
                a = rng.uniform(0.2, math.pi - 0.2)
                d = rng.uniform(4, 12) * s
                renderer.draw_line(low[0], low[1], low[0] + math.cos(a) * d, low[1] + math.sin(a) * d * 0.6,
                                   (220, 245, 255))
