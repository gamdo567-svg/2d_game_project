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


def draw_trap_floor(renderer, grid, scene) -> None:
    s = config.RENDER_SCALE
    for trap in scene.arrow_traps:
        if trap.warning:  # 앞길 옅은 빨강 (패링 가능)
            _warn(renderer, grid, trap.path, "trap", trap.warn_progress * 0.6, inset=12)
    for vent in scene.flame_vents:
        name, p = vent.phase
        if name == WARN2:
            _warn(renderer, grid, vent.tiles, "trap", p)
        elif name == ACTIVE:  # 뿜는 동안은 옅게 (불기둥이 보이게)
            _warn(renderer, grid, vent.tiles, "trap", 0.15, inset=14)
    for boulder in scene.boulder_traps:
        if boulder.state == RUMBLE:
            _warn(renderer, grid, boulder.path_area(), "trap",
                  1.0 - boulder.state_left / config.TRAP_BOULDER["rumble"])
        elif boulder.rocks:  # 길은 옅게, 바위마다 곧 지나갈 앞쪽 몇 줄만 진하게 (계속 굴러와 길 전체가 늘 진하면 시끄러움)
            _warn(renderer, grid, boulder.path_area(), "trap", 0.15, inset=14)
        area = boulder.path_area()
        for rock in boulder.rocks:
            k0 = math.floor(rock.pos) + 1
            ahead = {boulder._tile(lane, k) for lane in boulder.lanes()
                     for k in range(k0, k0 + config.TRAP_BOULDER_AHEAD + 1)} & area
            _warn(renderer, grid, ahead, "trap", 1.0, inset=10)
        for rock in boulder.rocks:
            cx, cy = rock.center
            px, py = grid.origin_x + cx * grid.tile_size, grid.origin_y + cy * grid.tile_size
            r = config.TRAP_BOULDER["width"] * grid.tile_size * 0.42 * _emerge_scale(rock)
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


def draw_trap_projectiles(renderer, grid, scene) -> None:
    """벽보다 아래 층에 그리는 것 (2026-11-30 사용자: 불·화살이 벽을 뚫고 보임 → 벽이 더 위): 불줄기·날아가는 화살.
    장면이 이것을 그린 뒤 벽 칸을 바탕 그림으로 다시 덮고(draw_trap_walls 전에), 그 위에 인물을 그린다."""
    for vent in scene.flame_vents:
        if vent.phase[0] in (ACTIVE, WARN2):
            _draw_flame_jet(renderer, grid, vent)
    for trap in scene.arrow_traps:
        for arrow in trap.arrows:
            _draw_arrow(renderer, grid, arrow)


def _mount_image(kind: str, d) -> tuple[str, bool]:
    """벽에 박힌 함정 그림과 좌우 뒤집기: 아래로 쏘면 정면 벽돌 면 그림, 옆으로 쏘면 옆벽 윗면 그림(왼쪽은 뒤집음),
    위로 쏘면 아래쪽 벽 윗면 그림 (같은 날 사용자: 정면 그림을 옆·뒤에도 붙여 안 어울림)."""
    if d == (0, -1):
        return f"{kind}.png", False
    if d == (0, 1):
        return f"{kind}_back.png", False
    return f"{kind}_side.png", d == (-1, 0)


def _draw_side_mount(renderer, grid, kind: str, dx: int, x: float, y: float) -> None:
    """옆벽 함정 (PixelLab 그림, 오른쪽을 향함 / 왼쪽은 뒤집은 그림): 그림에서 주둥이 쪽 visible 픽셀만 잘라,
    벽 가장자리에서 protrude 픽셀 바닥 쪽으로 나오게 그린다 → 뒤쪽은 벽 속에 묻혀 벽에서 뻗어 나온 것처럼 보임."""
    spec = config.TRAP_SIDE_MOUNT[kind]
    s = config.RENDER_SCALE
    w, h = spec["size"]
    vis = spec["visible"]
    edge = x + dx * grid.tile_size / 2
    mouth = edge + dx * spec["protrude"] * s
    cx = mouth - dx * vis * s / 2
    name = f"{kind}_side.png" if dx > 0 else f"{kind}_side_left.png"
    left = w - vis if dx > 0 else 0
    renderer.draw_image_part(str(IMG / name), left, 0, vis, h, cx, y + spec["lift"] * s, vis * s, h * s)


def draw_trap_walls(renderer, grid, scene) -> None:
    """벽 칸을 다시 덮은 뒤 벽 위에 그리는 것: 화살 구멍·불길 분출구(방향에 맞는 그림), 예고 때 구멍 번쩍임, 바위 굴."""
    s = config.RENDER_SCALE
    for kind, traps in (("slit", scene.arrow_traps), ("grate", scene.flame_vents)):
        for trap in traps:
            x, y = grid.tile_to_pixel(trap.col, trap.row)
            if trap.d[0] != 0:  # 옆벽: 벽 옆면에서 바닥 쪽으로 튀어나온 부분만 (같은 날 사용자: 벽 위에 올려진 느낌)
                _draw_side_mount(renderer, grid, kind, trap.d[0], x, y)
                continue
            name, flip = _mount_image(kind, trap.d)
            renderer.draw_sprite_frame(str(IMG / name), 0, 32, 32, x, y - 16 * s, 32 * s, 32 * s, flip_horizontal=flip)
    for trap in scene.arrow_traps:
        if trap.warning and int(trap.warn_progress * 10) % 2 == 0:  # 예고: 구멍이 번쩍
            x, y = grid.tile_to_pixel(trap.col, trap.row)
            dx, dy = trap.d
            hx, hy = x + dx * 13 * s, y + dy * 13 * s + (3 * s if trap.d == (0, -1) else 0)
            renderer.fill_glow(hx - 3 * s, hy - 3 * s, hx + 3 * s, hy + 3 * s, 0.5)
    for boulder in scene.boulder_traps:
        _draw_hole(renderer, grid, boulder)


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
    for boulder in scene.boulder_traps:
        for rock in boulder.rocks:
            actors.append((rock.center[1] - 1.0, lambda r, g, b=rock: _draw_boulder(r, g, b)))
    for pair in scene.tesla_pairs:
        (ac, ar), (bc, br) = pair.coil_tiles
        if not (scene.on_screen(ac, ar, 2) or scene.on_screen(bc, br, 2)
                or scene.on_screen((ac + bc) / 2, (ar + br) / 2, max(abs(bc - ac), abs(br - ar)) / 2 + 2)):
            continue  # 화면 밖 코일·번개 (2026-12-04 큰 미로)
        for which, (_, row) in enumerate(pair.coil_tiles):
            actors.append((row, lambda r, g, p=pair, i=which: _draw_coil(r, g, p, i)))
        if pair.horizontal:  # 가로 번개는 그 줄의 인물 발 앞을 지나감 (세로 번개는 바닥 층에서 그림)
            actors.append((pair.pos - 0.1, lambda r, g, p=pair: _draw_arc(r, g, p)))
    return actors


def _draw_arrow(renderer, grid, arrow) -> None:
    """화살 (PixelLab 쇠뇌 화살 28×8 × RENDER_SCALE, 같은 날 사용자: 흰 줄 잔상·큰 화살이 안 어울림):
    허리 높이로 날고, 바닥에는 작은 그림자, 뒤로 같은 그림이 옅게 두 번 남아 빠르게 날아가는 느낌."""
    s = config.RENDER_SCALE
    x, y = grid.origin_x + arrow.x * grid.tile_size, grid.origin_y + arrow.y * grid.tile_size
    floor = y - 0.3 * grid.tile_size
    lift = 10 * s  # 허리 높이
    dx, dy = arrow.d
    w, h = (28 * s, 8 * s)
    sw, sh = (12 * s, 2 * s) if dx else (2 * s, 9 * s)  # 그림자 (가로로 날면 가로로 길게)
    renderer.fill_shade(x - sw, floor - sh, x + sw, floor + sh, 0.3)
    for k, opacity in ((2, 0.18), (1, 0.38)):  # 잔상
        back = k * 9 * s
        renderer.draw_image_rotated(str(IMG / "arrow.png"), x - dx * back, y + lift - dy * back, w, h,
                                    ANGLE[arrow.d], opacity=opacity)
    renderer.draw_image_rotated(str(IMG / "arrow.png"), x, y + lift, w, h, ANGLE[arrow.d])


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


def _ball(grid, pair, which: int) -> tuple[float, float]:
    """번개가 나가는 밑동 방전 구 (화면 좌표). 가로로 이어지면 짝 쪽 막대 끝 구, 세로로 이어지면 받침 앞 가운데 구."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    col, row = pair.coil_tiles[which]
    x, bottom = _coil_base(grid, col, row)
    bx, by = spec["ball"]
    if pair.horizontal:
        x += (bx if which == 0 else -bx) * s  # a(0) 는 왼쪽 코일 → 오른쪽 구
    return x, bottom + by * s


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
    bx, by = _ball(grid, pair, which)  # 밑동 방전 구가 빛남
    _soft_glow(renderer, bx, by, (6 if pair.line() is not None else 5) * s, 0.6)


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
    """두 코일의 밑동 방전 구 사이에 늘 이어진 번개 띠 (점프로 넘는 하단 공격, 2026-11-30 사용자: 고리에서 떨어지는 방전이 어색):
    가로면 살짝 처지며 곧게, 세로면 바닥 위를 곧게. 흰 심 2 픽셀 + 곁가닥, 0.04초마다 모양이 바뀜, 바닥에 옅은 빛.
    번개 줄이 칸 가운데를 지나는 동안(맞는 때) 더 굵고 밝게."""
    spec = config.TRAP_TESLA_SPRITE
    s = config.RENDER_SCALE
    x0, y0 = _ball(grid, pair, 0)
    x1, y1 = _ball(grid, pair, 1)
    rng = random.Random(int(pair.time * 25) * 31 + pair.a[0])
    hot = pair.line() is not None
    sag = spec["sag"] * s if pair.horizontal else 0.0
    if pair.horizontal:  # 번개 아래 바닥 빛 (얇게)
        floor = min(y0, y1) - spec["ball"][1] * s + spec["glow_floor"] * s
        renderer.fill_glow(x0, floor - 2 * s, x1, floor + 3 * s, 0.2 if hot else 0.1)
    for k in range(4 if hot else 3):  # 흰 심 두 가닥(서로 꼬임) + 하늘색 곁가닥
        _draw_bolt(renderer, rng, x0, y0, x1, y1, sag + rng.uniform(-1.5, 1.5) * s, (4 if k < 2 else 7) * s, hot,
                   main=k < 2)


# ---------------------------------------------------------------------------
# 함정 3차 (2026-12-04): 무너지는 바닥·톱날 홈·천장 블록 그림자는 바닥 층, 톱날·천장 블록은 인물과 줄 순서대로
def draw_traps3_floor(renderer, grid, scene) -> None:
    s = config.RENDER_SCALE
    t = grid.tile_size
    d = config.TRAP_IMAGE_DIR
    for floor in scene.crumbles:
        if not scene.on_screen(floor.col, floor.row):
            continue
        x, y = grid.tile_to_pixel(floor.col, floor.row)
        # 바닥 위에 겹치는 투명한 그림만 (같은 날 사용자: 판석 텍스처가 일반 바닥과 이질적)
        if floor.state == "intact":
            renderer.draw_image_centered(str(d / "crumble_crack.png"), x, y)  # 가는 금 (무너질 곳 힌트)
        elif floor.state == "cracking":  # 굵은 금이 번지며 덜덜 떨리고 어두워짐
            jitter = (1 if int(floor.progress * 30) % 2 else -1) * s * min(1.0, floor.progress * 2)
            renderer.fill_shade(x - t / 2, y - t / 2, x + t / 2, y + t / 2, 0.3 * floor.progress)
            renderer.draw_image_centered(str(d / "crumble_crack2.png"), x + jitter, y)
        else:
            opacity = 1.0 - floor.progress if floor.state == "mending" else 1.0  # 메우는 중: 구멍이 옅어짐
            renderer.draw_image_centered(str(d / "crumble_pit.png"), x, y, opacity=opacity)
    for saw in scene.saws:
        track = saw.track
        if not (scene.on_screen(*track[0], 2) or scene.on_screen(*track[-1], 2)
                or scene.on_screen(*track[len(track) // 2], len(track) / 2 + 2)):
            continue
        (c0, r0), (c1, r1) = track[0], track[-1]
        x0, y0 = grid.tile_to_pixel(c0, r0)
        x1, y1 = grid.tile_to_pixel(c1, r1)
        half = 2 * s  # 홈 반폭
        if saw.horizontal:
            renderer.fill_shade(x0 - t / 2 + s, y0 - half, x1 + t / 2 - s, y0 + half, 0.75)
            renderer.fill_rect(x0 - t / 2 + s, y0 - half - s, x1 + t / 2 - s, y0 - half, (150, 120, 88))  # 홈 아래 턱 빛
        else:
            renderer.fill_shade(x0 - half, y0 - t / 2 + s, x0 + half, y1 + t / 2 - s, 0.75)
            renderer.fill_rect(x0 + half, y0 - t / 2 + s, x0 + half + s, y1 + t / 2 - s, (150, 120, 88))
    for crusher in scene.crushers:
        if not scene.on_screen(crusher.col, crusher.row, 2):
            continue
        x, y = grid.tile_to_pixel(crusher.col, crusher.row)
        k = 1.0 - crusher.height  # 내려올수록 그림자가 짙고 커짐, 예고 중에도 짙어짐
        size = t * (0.55 + 0.4 * max(k, crusher.warn_level * 0.6))
        alpha = 0.25 + 0.45 * max(k, crusher.warn_level)
        renderer.fill_shade(x - size / 2, y - size / 2.6, x + size / 2, y + size / 2.6, alpha)
        if crusher.warn_level > 0.0 and crusher.height > 0.0:  # 예고: 칸 테두리가 붉게 깜빡임
            if int(crusher.warn_level * 8) % 2 == 0:
                for left, bottom, right, top in ((x - t / 2, y - t / 2, x + t / 2, y - t / 2 + s),
                                                 (x - t / 2, y + t / 2 - s, x + t / 2, y + t / 2),
                                                 (x - t / 2, y - t / 2, x - t / 2 + s, y + t / 2),
                                                 (x + t / 2 - s, y - t / 2, x + t / 2, y + t / 2)):
                    renderer.fill_rect(left, bottom, right, top, (200, 60, 40))


def traps3_actors(scene) -> list:
    actors = []
    for saw in scene.saws:
        cx, cy = saw.center
        if scene.on_screen(cx, cy):
            actors.append((cy - 0.5, lambda r, g, sw=saw: _draw_saw(r, g, sw)))
    for crusher in scene.crushers:
        if scene.on_screen(crusher.col, crusher.row, 2):
            actors.append((crusher.row - 0.02, lambda r, g, c=crusher: _draw_crusher(r, g, c)))
    return actors


def _draw_saw(renderer, grid, saw) -> None:
    """톱날: 홈에 반쯤 묻혀 빙글빙글 (PixelLab 강철 톱날을 돌림)."""
    s = config.RENDER_SCALE
    cx, cy = saw.center
    x, y = grid.origin_x + cx * grid.tile_size, grid.origin_y + cy * grid.tile_size
    size = 26 * s
    renderer.draw_image_rotated(str(config.TRAP_IMAGE_DIR / "saw.png"), x, y + 3 * s, size, size, -saw.spin)


def _draw_crusher(renderer, grid, crusher) -> None:
    """천장 블록: 칸 위로 lift 칸 떠 있다가 내려찍힘. 위로는 사슬, 예고 중에는 덜컹임."""
    s = config.RENDER_SCALE
    t = grid.tile_size
    x, _ = grid.tile_to_pixel(crusher.col, crusher.row)
    bottom = grid.origin_y + crusher.row * t
    lift = crusher.height * config.TRAP_CRUSHER["lift"] * t
    shake = 0.0
    if crusher.warn_level > 0.0 and crusher.height >= 1.0:
        shake = (1 if int(crusher.warn_level * 24) % 2 else -1) * s * (0.5 + crusher.warn_level)
    size = 48 * s
    block_bottom = bottom + lift - 6 * s
    top = block_bottom + size
    renderer.fill_rect(x - s, top - 4 * s, x + s, top + 0.8 * t, (40, 30, 28))  # 사슬 (위 벽을 넘어 길게 뻗지 않게 짧게)
    renderer.draw_image_centered(str(config.TRAP_IMAGE_DIR / "crusher.png"), x + shake, block_bottom + size / 2)
