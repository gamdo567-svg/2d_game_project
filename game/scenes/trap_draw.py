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
    track = set(scene.tile_map.rails) | set(scene.tile_map.teslas)
    for col, row in track:  # 테슬라 코일 레일 (위아래로 이어지면 세로 레일)
        x, y = grid.tile_to_pixel(col, row)
        vertical = (col, row + 1) in track or (col, row - 1) in track
        renderer.draw_image_centered(str(IMG / ("rail_v.png" if vertical else "rail_h.png")), x, y)
    for pair in scene.tesla_pairs:  # 번개 줄이 지금 덮는 칸(하늘색)과 다가가는 다음 줄(옅게)
        k = round(pair.pos)
        ahead = k + pair.dir if pair.pause <= 0.0 else k
        if pair.line() is not None:
            _warn(renderer, grid, pair.line_tiles(k), "jump_only", 0.6, inset=10)
        if ahead != k and pair.lo <= ahead <= pair.hi:
            near = 1.0 - min(1.0, abs(ahead - pair.pos))
            _warn(renderer, grid, pair.line_tiles(ahead), "jump_only", 0.15 + 0.3 * near, inset=14)
        if not pair.horizontal:  # 세로 번개는 바닥을 타고 흐르므로 인물 뒤
            _draw_arc(renderer, grid, pair)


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
        for which, (_, row) in enumerate(pair.coil_tiles):
            actors.append((row, lambda r, g, p=pair, i=which: _draw_coil(r, g, p, i)))
        if pair.horizontal:  # 가로 번개는 그 줄의 인물 발 앞을 지나감 (세로 번개는 바닥 층에서 그림)
            actors.append((pair.pos - 0.1, lambda r, g, p=pair: _draw_arc(r, g, p)))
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


def _coil_base(grid, col: float, row: float) -> tuple[float, float]:
    """코일 카트 그림의 아래 가운데 (화면 좌표). col·row 는 칸 왼쪽 아래 기준 실수 (움직이는 중)."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    x = grid.origin_x + (col + 0.5) * grid.tile_size
    return x, grid.origin_y + row * grid.tile_size - spec["sink"] * s


def _soft_glow(renderer, x: float, y: float, r: float, alpha: float) -> None:
    """둥근 빛: 작아지는 사각형을 겹쳐 가운데가 밝고 가장자리가 옅게 (네모 상자로 안 보이게)."""
    for k in range(4):
        w = r * (1.0 - k * 0.22)
        h = w * (1.0 - 0.35 * (3 - k) / 3)
        renderer.fill_glow(x - w, y - h, x + w, y + h, alpha / 4)
        renderer.fill_glow(x - h, y - w, x + h, y + w, alpha / 4)


def _torus(grid, pair, which: int) -> tuple[float, float]:
    """코일 꼭대기 고리 (방전이 나가는 곳, 화면 좌표)."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    col, row = pair.coil_tiles[which]
    x, bottom = _coil_base(grid, col, row)
    return x, bottom + spec["top"] * s


def _ground(grid, pair, which: int) -> tuple[float, float]:
    """방전이 내리꽂히는 바닥 자리: 코일에서 짝 쪽으로 조금 나간 바닥 (번개 줄의 끝)."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    t = grid.tile_size
    col, row = pair.coil_tiles[which]
    x, _ = _coil_base(grid, col, row)
    toward = 1 if which == 0 else -1  # a(0) 는 왼쪽·아래, 짝은 오른쪽·위
    if pair.horizontal:
        return x + toward * spec["ground_reach"] * t, grid.origin_y + row * t + spec["sag_floor"] * s
    reach = spec["ground_reach"] if which == 1 else 1.0  # 아래 코일은 몸이 가리는 뒤쪽을 지나 한 칸 위 바닥으로
    return x, grid.origin_y + (row + toward * reach) * t + spec["sag_floor"] * s


def _cart_frame(pair) -> int:
    """레일 위를 간 거리만큼 바퀴가 돈다."""
    spec = config.TRAP_TESLA_SPRITE
    travel = pair.pos * spec["tile_px"]
    return int(travel / spec["px_per_cycle"] * spec["frames"]) % spec["frames"]


def _draw_coil(renderer, grid, pair, which: int) -> None:
    """레일 위 카트에 얹힌 테슬라 코일 (PixelLab 코일 + 계산 카트). 위아래로 가면 앞에서 본 카트, 좌우로 가면 옆에서 본 카트,
    간 거리만큼 바퀴가 돈다. 꼭대기 고리가 빛나며 잔 번개가 튀고, 고리에서 짝 쪽 바닥으로 방전이 내리꽂힌다."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    w, h = spec["frame"]
    col, row = pair.coil_tiles[which]
    x, bottom = _coil_base(grid, col, row)
    sheet = "tesla_front.png" if pair.horizontal else "tesla_side.png"
    travel = pair.pos * spec["tile_px"]
    bob = s if travel % spec["tie_px"] < 1.5 and 0.0 < travel % spec["tie_px"] else 0  # 침목을 넘을 때마다 덜컹
    renderer.draw_sprite_frame(str(IMG / sheet), _cart_frame(pair), w, h, x, bottom + bob, w * s, h * s)
    rng = random.Random(int(pair.time * 25) * 13 + which * 7)
    tx, ty = _torus(grid, pair, which)
    near_end = min(abs(pair.pos - pair.lo), abs(pair.pos - pair.hi)) < 0.4  # 돌아서는 끝에서 세짐
    _soft_glow(renderer, tx, ty, (6 if near_end else 5) * s, 0.6)
    for _ in range(4 if near_end else 2):  # 고리 둘레 잔 번개
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(4, 9) * s
        pts = _bolt(rng, tx, ty, tx + math.cos(a) * d, ty + math.sin(a) * d * 0.6, 0.0, 2 * s, depth=2)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            renderer.draw_line(ax, ay, bx, by, (200, 238, 255))
    gx, gy = _ground(grid, pair, which)  # 고리 → 바닥으로 내리꽂는 방전
    hot = pair.line() is not None
    # 고리 → 바닥: 고리에서 짝 쪽으로 거의 수평으로 뻗어 나가다 점점 휘어 바닥에 내려앉는 곡선 (2차 베지어)
    if pair.horizontal:
        cx, cy = tx + (gx - tx) * 0.75, ty + 3 * s
    else:  # 짝이 위·아래면 몸통과 겹치지 않게 옆으로 부풀었다 내려앉음
        side = 1 if which == 0 else -1
        cx, cy = tx + side * 0.6 * grid.tile_size, (ty + gy) / 2
    curve = []
    for i in range(7):
        u = i / 6
        curve.append(((1 - u) ** 2 * tx + 2 * (1 - u) * u * cx + u * u * gx,
                      (1 - u) ** 2 * ty + 2 * (1 - u) * u * cy + u * u * gy))
    for (ax, ay), (bx, by) in zip(curve, curve[1:]):
        _draw_bolt(renderer, rng, ax, ay, bx, by, 0.0, 2.5 * s, hot, main=True, depth=2)
    _soft_glow(renderer, gx, gy, 6 * s, 0.5)
    for _ in range(3):  # 바닥에 닿은 자리에서 불티
        a = rng.uniform(0.2, math.pi - 0.2)
        d = rng.uniform(4, 10) * s
        renderer.draw_line(gx, gy, gx + math.cos(a) * d, gy + math.sin(a) * d * 0.5, (220, 245, 255))


def _bolt(rng, x0: float, y0: float, x1: float, y1: float, sag: float, rough: float, depth: int = 5) -> list:
    """두 점 사이 번개 점들: 가운데가 바닥 쪽으로 sag 만큼 처지고, 반씩 나눌 때마다 작아지는 꺾임 (큰 꺾임 안 작은 꺾임).
    rough 는 줄과 직각 방향으로 흔드는 크기."""
    pts = [(x0, y0), (x1, y1)]
    length = math.hypot(x1 - x0, y1 - y0) or 1.0
    nx, ny = -(y1 - y0) / length, (x1 - x0) / length  # 줄과 직각
    amp = rough
    for _ in range(depth):
        out = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            k = rng.uniform(-amp, amp)
            out.append(((ax + bx) / 2 + nx * k, (ay + by) / 2 + ny * k))
            out.append((bx, by))
        pts = out
        amp *= 0.55
    n = len(pts) - 1
    return [(px, py - sag * math.sin(math.pi * i / n)) for i, (px, py) in enumerate(pts)]


def _draw_bolt(renderer, rng, x0, y0, x1, y1, sag, rough, hot: bool, main: bool, depth: int = 5) -> list:
    """번개 한 가닥: 흰 심 2 픽셀 + 점마다 작은 푸른 번짐 (main), 곁가닥은 하늘색 1 픽셀."""
    s = config.RENDER_SCALE
    pts = _bolt(rng, x0, y0, x1, y1, sag, rough, depth)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        if main:
            g = (4 if hot else 3) * s
            renderer.fill_glow(ax - g, ay - g, ax + g, ay + g, 0.14 if hot else 0.1)
            renderer.draw_line(ax, ay, bx, by, (255, 255, 255))
            vertical = abs(bx - ax) < abs(by - ay)
            ox, oy = (1, 0) if vertical else (0, 1)  # 심을 2 픽셀로
            renderer.draw_line(ax + ox, ay + oy, bx + ox, by + oy, (255, 255, 255) if hot else (190, 235, 255))
        else:
            renderer.draw_line(ax, ay, bx, by, (150, 215, 255))
    return pts


def _draw_arc(renderer, grid, pair) -> None:
    """바닥을 타고 기어가는 번개 (점프로 넘는 하단 공격): 두 코일이 내리꽂은 바닥 자리 사이를 바닥에 붙어 흐름.
    0.04초마다 모양이 바뀌고, 번개 줄이 칸 가운데를 지나는 동안(맞는 때) 더 굵고 밝게."""
    s = config.RENDER_SCALE
    x0, y0 = _ground(grid, pair, 0)
    x1, y1 = _ground(grid, pair, 1)
    rng = random.Random(int(pair.time * 25) * 31 + pair.a[0])
    hot = pair.line() is not None
    if pair.horizontal:  # 번개 아래 바닥 빛 (얇게)
        renderer.fill_glow(x0, y0 - 2 * s, x1, y0 + 3 * s, 0.22 if hot else 0.12)
    else:
        renderer.fill_glow(x0 - 3 * s, y0, x0 + 3 * s, y1, 0.22 if hot else 0.12)
    for k in range(3 if hot else 2):
        _draw_bolt(renderer, rng, x0, y0, x1, y1, rng.uniform(-2, 2) * s, (5 if k == 0 else 8) * s, hot, main=k == 0)
