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
            r = config.TRAP_BOULDER["width"] * grid.tile_size * 0.42
            renderer.fill_shade(px - r, py - r * 0.55, px + r, py - r * 0.25, 0.4)  # 바위 그림자
    for pair in scene.tesla_pairs:
        name, p = pair.phase
        if name == WARN2:
            _warn(renderer, grid, pair.tiles, "jump_only", p)
        elif name == ACTIVE:
            _warn(renderer, grid, pair.tiles, "jump_only", 1.0)


def _draw_hole(renderer, grid, boulder) -> None:
    """벽의 둥근 바위 구멍: 바위가 들어 있으면 바위 앞면이 조금 보이고, 떨 때 덜컹거림."""
    x, y = grid.tile_to_pixel(boulder.col, boulder.row)
    t = grid.tile_size
    renderer.fill_shade(x - t * 0.45, y - t * 0.45, x + t * 0.45, y + t * 0.45, 0.85)
    if boulder.state in (IDLE, RUMBLE):
        jx = (1 if int(boulder.time * 40) % 2 else -1) * 2 if boulder.state == RUMBLE else 0
        renderer.draw_image_centered(str(IMG / "boulder.png"), x + jx, y, scale=0.32)


def trap_actors(scene) -> list:
    """(정렬 행, 그리기 함수) 목록. 행이 클수록(위쪽·먼 쪽) 먼저 그린다."""
    actors = []
    for trap in scene.arrow_traps:
        for arrow in trap.arrows:
            actors.append((arrow.y - 0.5, lambda r, g, a=arrow: _draw_arrow(r, g, a)))
    for vent in scene.flame_vents:
        if vent.phase[0] == ACTIVE:
            for i, (col, row) in enumerate(vent.tiles):
                actors.append((row - 0.05, lambda r, g, v=vent, c=col, w=row, i=i: _draw_flame(r, g, v, c, w, i)))
        elif vent.phase[0] == WARN2:
            actors.append((vent.row - 0.5, lambda r, g, v=vent: _draw_vent_smoke(r, g, v)))
    for boulder in scene.boulder_traps:
        if boulder.state == ROLL:
            actors.append((boulder.center[1] - 1.0, lambda r, g, b=boulder: _draw_boulder(r, g, b)))
    for pair in scene.tesla_pairs:
        for col, row in (pair.a, pair.b):
            actors.append((row, lambda r, g, c=col, w=row, p=pair: _draw_pillar(r, g, c, w, p)))
        if pair.phase[0] == ACTIVE:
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


def _draw_flame(renderer, grid, vent, col: int, row: int, i: int) -> None:
    """불기둥: 칸마다 바닥에서 솟는 불 (분출구에서 멀수록 조금 작게, 처음과 끝에 사그라듦)."""
    s = config.RENDER_SCALE
    _, p = vent.phase
    grow = min(1.0, p / 0.12) * min(1.0, (1.0 - p) / 0.15 + 0.2)
    scale = grow * (1.35 - 0.12 * i)
    frame = int((vent.time * 16 + i * 3) % 8)
    x, _ = grid.tile_to_pixel(col, row)
    bottom = grid.origin_y + row * grid.tile_size + 2 * s
    w, h = round(32 * s * scale), round(48 * s * scale)
    if w > 0 and h > 0:
        renderer.draw_sprite_frame(str(IMG / "flame.png"), frame, 32, 48, x, bottom, w, h)


def _draw_vent_smoke(renderer, grid, vent) -> None:
    """예고: 쇠창살에서 연기가 새고 불티가 튐 (점점 세짐)."""
    s = config.RENDER_SCALE
    _, p = vent.phase
    x, y = grid.tile_to_pixel(vent.col, vent.row)
    dx, dy = vent.d
    rng = random.Random(int(vent.time * 20))
    for k in range(int(2 + p * 8)):
        d = rng.uniform(0.2, 0.9) * grid.tile_size
        ox = dx * d + rng.uniform(-10, 10) * s
        oy = dy * d + rng.uniform(-6, 10) * s
        if rng.random() < 0.4:
            renderer.fill_rect(x + ox, y + oy, x + ox + 2 * s, y + oy + 2 * s, (255, 170, 60))
        else:
            renderer.fill_shade(x + ox - 4 * s, y + oy - 3 * s, x + ox + 4 * s, y + oy + 3 * s, 0.25 + 0.2 * p)


def _draw_boulder(renderer, grid, boulder) -> None:
    s = config.RENDER_SCALE
    cx, cy = boulder.center
    x, y = grid.origin_x + cx * grid.tile_size, grid.origin_y + cy * grid.tile_size
    size = 96 * s
    spin = boulder.roll_angle * (-1 if boulder.d in ((1, 0), (0, -1)) else 1)
    bounce = abs(math.sin(boulder.time * 18)) * 3 * s
    renderer.draw_image_rotated(str(IMG / "boulder.png"), x, y + size * 0.22 + bounce, size, size, spin)


def _draw_pillar(renderer, grid, col: int, row: int, pair) -> None:
    s = config.RENDER_SCALE
    x, _ = grid.tile_to_pixel(col, row)
    bottom = grid.origin_y + row * grid.tile_size
    renderer.draw_sprite_frame(str(IMG / "tesla.png"), 0, 32, 64, x, bottom, 32 * s, 64 * s)
    name, p = pair.phase
    if name in (WARN2, ACTIVE):  # 기둥 꼭대기 구에서 스파크
        rng = random.Random(int(pair.time * 30) + col * 7)
        top = bottom + 58 * s
        for _ in range(int(2 + 6 * (p if name == WARN2 else 1.0))):
            a = rng.uniform(0, 2 * math.pi)
            d = rng.uniform(3, 9) * s
            renderer.draw_line(x, top, x + math.cos(a) * d, top + math.sin(a) * d, (180, 230, 255))
        renderer.fill_glow(x - 6 * s, top - 6 * s, x + 6 * s, top + 6 * s, 0.25 + 0.35 * p)


def _draw_arc(renderer, grid, pair) -> None:
    """번개 띠: 두 기둥 꼭대기 구 사이를 지그재그로 (0.04초마다 모양이 바뀜), 흰 심 + 하늘색 번짐, 몇 가닥."""
    s = config.RENDER_SCALE
    (ac, ar), (bc, br) = pair.a, pair.b
    x0, _ = grid.tile_to_pixel(ac, ar)
    x1, _ = grid.tile_to_pixel(bc, br)
    y0 = grid.origin_y + ar * grid.tile_size + 58 * s
    y1 = grid.origin_y + br * grid.tile_size + 58 * s
    rng = random.Random(int(pair.time * 25))
    for strand in range(3):
        n = 10
        pts = [(x0, y0)]
        for k in range(1, n):
            t = k / n
            jitter = (10 if strand == 0 else 16) * s * math.sin(math.pi * t)
            pts.append((x0 + (x1 - x0) * t + rng.uniform(-3, 3) * s, y0 + (y1 - y0) * t + rng.uniform(-1, 1) * jitter))
        pts.append((x1, y1))
        core = (255, 255, 255) if strand == 0 else (150, 220, 255)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            renderer.draw_line(ax, ay, bx, by, core)
            if strand == 0:
                renderer.draw_line(ax, ay + s, bx, by + s, (120, 200, 255))
                renderer.draw_line(ax, ay - s, bx, by - s, (120, 200, 255))
    for col, row in pair.tiles:  # 칸마다 번쩍이는 빛
        x, y = grid.tile_to_pixel(col, row)
        renderer.fill_glow(x - 14 * s, y - 6 * s, x + 14 * s, y + 6 * s, 0.25)
