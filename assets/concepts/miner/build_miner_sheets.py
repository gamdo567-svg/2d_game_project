"""녹슨 곡괭이꾼 그림 시트 만들기 (2026-11-30, PixelLab 캐릭터 dfaa7044…).

PixelLab 에서 내려받은 프레임(assets/concepts/miner/pixellab/dl/<state>/animations/<이름>/<방향>/frame_NNN.png)을
동작·방향별 가로 시트로 이어 붙인다. 시작 자세를 지정해 만든 동작은 캔버스 크기가 제각각이라, 첫 장(= 시작 자세)이
keys/ 의 그 자세 그림(96 캔버스, 발 밑 80 줄 근처)과 겹치는 자리를 찾아 출력 프레임(SIZE×SIZE)에 같은 발 자리로 옮긴다.
왼쪽(west)은 게임이 east 를 뒤집어 쓴다.

계획은 sheet_plan.json: {"시트 이름": [[애니메이션 이름 틀("{view}" 자리), 시작 자세 키 이름 틀, 고를 장 번호 목록 또는 null], ...]}
출력: assets/images/miner/<시트>_<south|east|north>.png (+ 감전용 _black, _white)
실행: python assets/concepts/miner/build_miner_sheets.py
"""
import json
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(HERE, 'pixellab', 'dl')
KEYS = os.path.join(HERE, 'pixellab', 'keys')
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'miner'))
SIZE = 128
KEY_SIZE = 96
KEY_OFFSET = ((SIZE - KEY_SIZE) // 2, SIZE - KEY_SIZE - 8)  # 키 그림(96)을 출력 프레임에 놓는 자리 → 발 밑 줄 = 80 + 24 = 104
VIEWS = ('south', 'east', 'north')
PLAN = json.load(open(os.path.join(HERE, 'sheet_plan.json'), encoding='utf-8'))
# 애니메이션마다 맞출 기준 (계획에 나온 짝): 다른 동작의 장을 기준으로 삼을 때 그 동작을 먼저 맞추려고 씀
PLAN_KEYS = {anim.format(view=v): key.format(view=v) for parts in PLAN.values() for anim, key, _ in parts
             for v in ('south', 'east', 'north')}


# 방향마다 고른 실제 애니메이션 (잘 나온 것으로): 이름 → 다른 이름, 또는 "key:<키 그림>" (한 장짜리 정지 그림)
ALIAS = {
    "idle_south": "key:idle96_south",  # 템플릿이 정면에서 곡괭이를 빼먹어 기본 자세 한 장
    # 정면·후면 (2026-11-30 사용자: 앞을 보면 앞으로 내려찍어야 함): 앞 바닥에 박는 자세를 끝으로 다시 그린 판.
    # 정면은 다시 (같은 날 사용자: 곡괭이가 측면으로 찍힘): 곡괭이 머리를 보는 사람 쪽으로 고친 박힌 자세(inpaint)를 끝으로
    "slam_south": "fslam2_south",
    "slam_north": "fslam_north",
    "release_south": "frelease2_south",
    "release_north": "frelease_north",
    "sweep_south": "fsweep_south",  # 허리 높이로 앞을 가로지름 (머리 위로 넘어가는 가운데 두 장은 뺌)
    "sweep_north": "fsweep_north",
    # 당기기 (같은 날 사용자: 끙끙대는 모션이 천박함 → 진짜 광부처럼): 자루를 비틀어 헐겁게(pull) → 무릎을 굽혀 체중을 싣고 젖힘(heave)
    # 정면: PixelLab 의 비트는 장은 곡괭이가 옆으로 눕고 몸이 떠서 안 씀 → 박힌 자세(내려찍기 끝 장)를 계산으로 흔듦 (shear)
    "pull_south": "fslam2_south",
    "pull_east": "pull3_east",
    "pull_north": "pull3_north",  # 일곱 장까지 박힌 채
    "heave_south": "heave2_south",  # 박힌 자세 → 뒤로 젖힌 자세 (곡괭이 머리를 고친 Front_Pull). 중간 장은 곡괭이가 옆으로 누워 끝 장만 씀
    "heave_east": "pull2_east",
    "heave_north": "pull3_north",
    # 끙끙대기 16장 (같은 날 사용자: 디테일 부족 → 동작 단계 늘리기): 다시 잡기(pa) → 젖혀 버팀(pb) → 숨 고르기(pc) → 다시 쥐기(pd).
    # 핵심 자세 Pull_Regrip·Pull_Breath (정면은 곡괭이 머리를 inpaint 로 고침) 사이를 PixelLab 이 그림. 젖히는 사이 장은 곡괭이를
    # 머리 위로 뽑아 들어 빼고 끝 장만 씀. 후면은 다시 잡기 자세가 안 나와 예전 비틀기(pull3_north)를 씀.
    "pa_south": "p1_south", "pb_south": "p2_south", "pc_south": "p3_south", "pd_south": "p4_south",
    # 측면 숨 고르기는 곡괭이 너머로 걸어 나갔다 돌아와 (같은 날 사용자: 제자리걸음·버벅임) 빼고, 다시 잡기를 거꾸로 돌려 원래 자세로
    "pa_east": "p1_east", "pb_east": "p2_east", "pc_east": "p1_east", "pd_east": "p1_east",
    "pa_north": "pull3_north", "pb_north": "pull3_north", "pc_north": "p3_north", "pd_north": "p4_north",
    # 휘두르기 마무리 (같은 날 사용자: 제자리걸음) — 내딛는 장(step)은 몸이 옆으로 걸어갔다 미끄러져 돌아와 빼고,
    # step 자리에는 각 동작의 첫 장(= 휘두른 자세)만, recov 는 끝 두 장(제자리에서 곡괭이를 세움)만 씀.
    # 휘두르기 18장 (같은 날 사용자: 준비·마무리 장 늘리기): 빼기 → 깊게 비틀기(coil) → 휘두름 → 맞는 순간 → 끌려 내딛기(step) → 다시 세움(recov)
    "step_south": "step2_south", "recov_south": "recover2_south",  # 정면 내딛기 자세는 좌우로 뒤집어 휘두른 쪽(오른쪽)에 맞춤
    "step_east": "recover_east", "recov_east": "recover_east",  # 측면은 내딛고 다시 세우는 8장이 한 동작
    "recov_north": "recover_north",
}
# 방향별로 맞출 기준을 바꿈 ("flip:" = 그 그림을 좌우로 뒤집어 기준으로)
KEY_OVERRIDE = {
    "pb_north": "anim:slam_north:6", "pc_north": "anim:slam_north:6",
    "pc_east": "anim:slam_east:6", "pd_east": "anim:slam_east:6",
    "step_north": "flip:anim:sweep_north:6",  # 후면 끝 장은 뒤집어 씀 (휘두른 쪽)
    "recov_east": "anim:sweep_east:6",
}


def find_anim(name: str) -> str:
    """내려받은 묶음에서 그 이름의 애니메이션 폴더 (상태 폴더와 상관없이)."""
    for state in os.listdir(DL):
        folder = os.path.join(DL, state, 'animations')
        if os.path.isdir(folder):
            for anim in os.listdir(folder):
                if anim == name:
                    return os.path.join(folder, anim)
    raise FileNotFoundError(name)


# PixelLab 이 휘두름 궤적(흰·하늘색 띠)을 그려 넣은 동작 중, 궤적이 필요 없는 것 (내딛기·마무리): 그 픽셀을 지움
STRIP_TRAIL = {"step2_south", "step_north", "recover_east"}


def strip_trail(im: Image.Image) -> Image.Image:
    """흰·하늘색 궤적 픽셀을 지움 (몸·곡괭이의 갈색·회색은 이보다 어둡고 붉음)."""
    im = im.copy()
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and ((r > 175 and g > 175 and b > 175) or (b > r + 18 and b > 140)):
                px[x, y] = (0, 0, 0, 0)
    return im


def frames_of(name: str) -> list[Image.Image]:
    frames = _frames_of(name)
    if ALIAS.get(name, name) in STRIP_TRAIL:
        frames = [strip_trail(f) for f in frames]
    return frames


def _frames_of(name: str) -> list[Image.Image]:
    name = ALIAS.get(name, name)
    if name.startswith('key:'):
        im = Image.open(os.path.join(KEYS, name[4:] + '.png')).convert('RGBA')
        canvas = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
        canvas.paste(im, KEY_OFFSET, im)
        return [canvas]
    try:
        folder = find_anim(name)
        sub = os.path.join(folder, os.listdir(folder)[0])
    except FileNotFoundError:  # 템플릿 동작: <이름>/<방향>/ (세 방향이 한 묶음)
        base, view = name.rsplit('_', 1)
        sub = os.path.join(find_anim(base), view)
    names = sorted(n for n in os.listdir(sub) if n.endswith('.png'))
    return [Image.open(os.path.join(sub, n)).convert('RGBA') for n in names]


def _center(im: Image.Image) -> tuple[float, float]:
    l, t, r, b = im.getbbox()
    return (l + r) / 2, (t + b) / 2


def align(first: Image.Image, ref: Image.Image, reach: int = 10) -> tuple[int, int]:
    """first 의 (0,0) 을 ref 캔버스의 어디에 두면 두 그림이 가장 잘 겹치는지 (불투명 픽셀 색 차이가 가장 적은 자리).
    두 그림 가운데를 맞춘 자리에서 ±reach 만 찾는다."""
    fp, rp = first.load(), ref.load()
    pts = [(x, y) for y in range(0, first.height, 2) for x in range(0, first.width, 2) if fp[x, y][3] > 0]
    (fx, fy), (rx, ry) = _center(first), _center(ref)
    cx, cy = round(rx - fx), round(ry - fy)
    best, best_score = (cx, cy), None
    for oy in range(cy - reach, cy + reach + 1):
        for ox in range(cx - reach, cx + reach + 1):
            score = 0
            for x, y in pts:
                kx, ky = x + ox, y + oy
                if 0 <= kx < ref.width and 0 <= ky < ref.height and rp[kx, ky][3] > 0:
                    a, b = fp[x, y], rp[kx, ky]
                    score += abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
                else:
                    score += 400
            if best_score is None or score < best_score:
                best, best_score = (ox, oy), score
    return best


_placed_cache: dict[str, list[Image.Image]] = {}


def reference(key: str) -> Image.Image:
    if key.startswith('flip:'):
        return reference(key[5:]).transpose(Image.FLIP_LEFT_RIGHT)
    return _reference(key)


def _reference(key: str) -> Image.Image:
    """맞출 기준 그림 (출력 캔버스 좌표): keys/ 의 96 그림 이름, 또는 "anim:<애니메이션>:<장>" (이미 맞춘 다른 동작의 장)."""
    if key.startswith('anim:'):
        _, anim, index = key.split(':')
        return placed(anim, PLAN_KEYS[anim])[int(index)]
    im = Image.open(os.path.join(KEYS, key + '.png')).convert('RGBA')
    canvas = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(im, KEY_OFFSET, im)
    return canvas


def placed(anim: str, key: str) -> list[Image.Image]:
    """애니메이션의 장들을 출력 캔버스(SIZE)에 맞춰 놓은 것 (첫 장을 기준 그림에 겹침)."""
    if anim in _placed_cache:
        return _placed_cache[anim]
    key = KEY_OVERRIDE.get(anim, key)
    frames = frames_of(anim)
    if ALIAS.get(anim, '').startswith('key:'):
        _placed_cache[anim] = frames  # 이미 출력 캔버스에 놓인 정지 그림
        return frames
    ox, oy = align(frames[0], reference(key))
    out = []
    for im in frames:
        canvas = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
        canvas.paste(im, (ox, oy), im)  # 음수 자리도 됨 (넘친 부분은 잘림)
        out.append(canvas)
    _placed_cache[anim] = out
    return out


# 장마다 곡괭이 끝을 첫 장 자리에 고정하는 시트. 당기기에 썼다가 뺌 (2026-11-30 사용자: 끙끙댈 때 몸이 너무 벗어남 —
# PixelLab 이 장마다 곡괭이 끝을 조금씩 다른 자리에 그려, 끝을 맞추면 몸 전체가 옆으로 밀렸음). 한 동작 안의 장은 그린 자리 그대로.
PIN_SHEETS: set[str] = set()


def pick_tip(im: Image.Image, view: str) -> tuple[int, int]:
    """박힌 곡괭이 끝 (그림 좌표): 정면·후면은 가장 아래 점, 측면은 아래쪽에서 몸 가운데(64)에서 가장 먼 점."""
    a = im.getchannel('A').load()
    pts = [(x, y) for y in range(im.height) for x in range(im.width) if a[x, y] > 0]
    if view == 'east':
        return max(pts, key=lambda p: p[1] + 1.5 * abs(p[0] - SIZE // 2))
    return max(pts, key=lambda p: (p[1], -abs(p[0] - SIZE // 2)))


def pin(frames: list[Image.Image], view: str) -> list[Image.Image]:
    tx, ty = pick_tip(frames[0], view)
    out = []
    for im in frames:
        x, y = pick_tip(im, view)
        canvas = Image.new('RGBA', im.size, (0, 0, 0, 0))
        canvas.paste(im, (tx - x, ty - y), im)
        out.append(canvas)
    return out


SHEAR_PIVOT = 100  # 이 줄 아래(발목·발·박힌 곡괭이 끝)는 움직이지 않음


def shear(im: Image.Image, dx: int) -> Image.Image:
    """윗몸을 옆으로 기울임: 맨 위 줄은 dx 픽셀, SHEAR_PIVOT 줄은 0 으로 줄마다 고르게 (자루를 좌우로 흔드는 장).
    2026-11-30 사용자: 끙끙댈 때 몸이 벗어나고 곡괭이 모양이 이상함 → PixelLab 장 대신 박힌 자세 한 장을 계산으로 흔듦."""
    top = im.getbbox()[1]
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    for y in range(im.height):
        shift = round(dx * (SHEAR_PIVOT - y) / max(1, SHEAR_PIVOT - top)) if y < SHEAR_PIVOT else 0
        row = im.crop((0, y, im.width, y + 1))
        out.paste(row, (shift, y), row)
    return out


def silhouette(sheet: Image.Image, color: tuple[int, int, int]) -> Image.Image:
    a = sheet.getchannel('A')
    flat = Image.new('RGBA', sheet.size, color + (255,))
    flat.putalpha(a)
    return flat


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for sheet_name, parts in PLAN.items():
        for view in VIEWS:
            frames: list[Image.Image] = []
            for anim, key, picks in parts:
                got = placed(anim.format(view=view), key.format(view=view))
                if isinstance(picks, dict):
                    picks = picks[view]
                if picks is None:
                    frames += got
                else:  # 장 번호, 또는 "6f" = 6 번 장을 좌우로 뒤집음 (몸 가운데 = 캔버스 가운데)
                    for pk in picks:
                        if isinstance(pk, str) and pk.endswith('f'):
                            frames.append(got[int(pk[:-1])].transpose(Image.FLIP_LEFT_RIGHT))
                        elif isinstance(pk, str) and 's' in pk:  # "6s+2" = 6 번 장의 윗몸을 2 픽셀 기울임 (발·곡괭이 끝은 그대로)
                            i, dx = pk.split('s')
                            frames.append(shear(got[int(i)], int(dx)))
                        else:
                            frames.append(got[pk])
            if sheet_name in PIN_SHEETS:
                frames = pin(frames, view)
            sheet = Image.new('RGBA', (SIZE * len(frames), SIZE), (0, 0, 0, 0))
            for i, im in enumerate(frames):
                sheet.alpha_composite(im, (SIZE * i, 0))
            base = os.path.join(OUT, f'{sheet_name}_{view}')
            sheet.save(base + '.png')
            silhouette(sheet, (12, 10, 14)).save(base + '_black.png')
            silhouette(sheet, (255, 255, 255)).save(base + '_white.png')
            print(sheet_name, view, len(frames))


if __name__ == '__main__':
    main()
