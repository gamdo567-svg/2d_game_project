"""스테이지 방 문 그리기 (2026-11-30). 장면(FieldScene)이 바닥 층에서 부른다. pico2d 는 import 하지 않는다.

문(`<` 이전 방, `>` 다음 방)은 바깥 벽 줄에 낸 바닥 칸이다 (맵 바탕 그림에서는 벽이 끊긴 통로로 그려짐).
- 열린 문: 통로가 바깥쪽으로 갈수록 어두워지고(어둠 띠를 겹침), 바닥에 들어가는 쪽을 가리키는 옅은 빛 화살표가 천천히 깜빡인다.
- 닫힌 문 (마지막 방, 몬스터가 남아 있음): 통로를 쇠창살이 막는다.
"""
from __future__ import annotations

import math

from game import config

BAR, BAR_HI, BAR_DARK = (58, 56, 62), (132, 128, 136), (26, 24, 28)


def door_side(tile_map, col: int, row: int) -> tuple[int, int]:
    """문이 방 바깥으로 열린 쪽 (dx, dy): 바깥 벽 줄에 있으면 그쪽, 아니면 이웃 중 벽이 아닌 쪽의 반대."""
    if row == tile_map.rows - 1:
        return 0, 1
    if row == 0:
        return 0, -1
    if col == 0:
        return -1, 0
    if col == tile_map.cols - 1:
        return 1, 0
    for dx, dy in ((0, 1), (0, -1), (-1, 0), (1, 0)):
        if not tile_map.is_wall(col - dx, row - dy):
            return dx, dy
    return 0, 1


def draw_doors(renderer, grid, scene) -> None:
    tile_map = scene.tile_map
    for col, row in tile_map.back_doors:
        _draw_door(renderer, grid, tile_map, col, row, scene.time, locked=False)
    for col, row in tile_map.next_doors:
        _draw_door(renderer, grid, tile_map, col, row, scene.time, locked=scene.exit_locked)


def _draw_door(renderer, grid, tile_map, col: int, row: int, time: float, locked: bool) -> None:
    s = config.RENDER_SCALE
    t = grid.tile_size
    left, bottom, right, top = grid.tile_to_pixel_rect(col, row)
    dx, dy = door_side(tile_map, col, row)
    steps = 6
    for k in range(steps):  # 바깥쪽으로 갈수록 어두운 통로
        a = 0.12 + 0.12 * k
        f0, f1 = k / steps, (k + 1) / steps
        if dy:
            y0 = bottom + (f0 if dy > 0 else 1 - f1) * t
            renderer.fill_shade(left, y0, right, y0 + t / steps, a)
        else:
            x0 = left + (f0 if dx > 0 else 1 - f1) * t
            renderer.fill_shade(x0, bottom, x0 + t / steps, top, a)
    cx, cy = (left + right) / 2, (bottom + top) / 2
    if locked:  # 쇠창살: 세로 창살 다섯 + 가로 띠 둘
        for i in range(5):
            x = left + (i + 0.5) * t / 5
            renderer.fill_rect(x - 2 * s, bottom, x + 1 * s, top, BAR_DARK)
            renderer.fill_rect(x - 1 * s, bottom, x + 1 * s, top, BAR)
            renderer.fill_rect(x - 1 * s, bottom, x, top, BAR_HI)
        for fy in (0.3, 0.75):
            y = bottom + fy * t
            renderer.fill_rect(left, y - 2 * s, right, y + 1 * s, BAR_DARK)
            renderer.fill_rect(left, y - 1 * s, right, y + 1 * s, BAR)
        return
    # 들어가는 쪽을 가리키는 옅은 빛 화살표 (천천히 깜빡임)
    glow = 0.25 + 0.2 * (0.5 + 0.5 * math.sin(time * 3.0))
    for i in range(3):
        size = (7 - i * 2) * s
        ox, oy = dx * (i * 5 - 4) * s, dy * (i * 5 - 4) * s
        tipx, tipy = cx + ox + dx * size * 0.6, cy + oy + dy * size * 0.6
        px, py = -dy, dx  # 화살표 날개 방향
        for sign in (-1, 1):
            renderer.draw_line(tipx, tipy, tipx - dx * size + px * size * sign, tipy - dy * size + py * size * sign,
                               (255, 236, 190))
        renderer.fill_mist(tipx - 2 * s, tipy - 2 * s, tipx + 2 * s, tipy + 2 * s, glow * (1 - i * 0.25))
