"""무너진 방패병 그림 시트 만들기 (2026-11-21, PixelLab 캐릭터 40b98090…).

PixelLab 에서 내려받은 프레임(assets/concepts/sentinel/pixellab/dl/<state>/animations/<이름>/<방향>/frame_NNN.png,
96×96)을 동작·방향별 가로 시트로 이어 붙인다. 왼쪽(west)은 게임이 east 를 뒤집어 쓴다 (왼손 방패라 east 그림이
방패를 몸 앞 가장자리에 세워 방어 방향과 맞음).

동작 (config.SENTINEL_ANIMS 와 같은 이름):
- idle 4, walk 8, thrust 8, crash 8, death 8: PixelLab 동작 그대로
- dormant 1 / wake: 무릎 꿇는 동작(kneel)의 마지막 장 / 그것을 거꾸로 (일어섬)
- regain: crash 를 거꾸로 (방패를 다시 세움)
- slam: 서 있는 그림 → 방패를 머리 위로 (raise) → 바닥에 내려찍음 (smash)
- charge: 서 있는 그림 → 돌진 자세 (준비), 돌진 자세 (달림, 게임이 위아래로 흔듦), 돌진 자세 → 서 있는 그림 (멈춤)
- 감전용: 각 시트의 검은 그림자(_black)·흰 그림(_white) 판 (골렘처럼 번갈아 번쩍임)
출력: assets/images/sentinel/<동작>_<south|east|north>.png (+ _black, _white)
실행: python assets/concepts/sentinel/build_sentinel_sheets.py
"""
import json
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(HERE, 'pixellab', 'dl')
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'sentinel'))
SIZE = 96
VIEWS = ('south', 'east', 'north')
FOOT_ROW = 75  # 발 밑 줄 (config.SENTINEL_SPRITE_FOOT_MARGIN = 96 - 75 - 0)
PLAN = json.load(open(os.path.join(HERE, 'sheet_plan.json'), encoding='utf-8'))


def load(state: str, anim: str, view: str) -> list[Image.Image]:
    """프레임들. 시작·끝 자세로 만든 동작은 캔버스가 96 이 아니라서, 첫 장(시작 자세 = 어떤 상태의 서 있는 그림)이
    그 그림과 겹치는 자리를 찾아 96×96 에 맞춰 옮긴다 (발 자리가 다른 동작과 같게)."""
    folder = os.path.join(DL, state, 'animations', anim, view)
    names = sorted(n for n in os.listdir(folder) if n.endswith('.png'))
    frames = [Image.open(os.path.join(folder, n)).convert('RGBA') for n in names]
    if frames[0].size == (SIZE, SIZE):
        return frames
    ox, oy = _align(frames[0], view)
    out = []
    for im in frames:
        canvas = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
        canvas.paste(im, (ox, oy), im)
        out.append(canvas)
    return out


def _align(first: Image.Image, view: str) -> tuple[int, int]:
    """first 를 96 캔버스의 (ox, oy) 에 놓았을 때 어떤 상태의 서 있는 그림과 가장 잘 겹치는 자리."""
    refs = [rotation(st, view) for st in sorted(os.listdir(DL)) if os.path.isdir(os.path.join(DL, st, 'rotations'))]
    fa = first.getchannel('A').load()
    w, h = first.size
    best, best_score = (0, 0), None
    pts = [(x, y) for y in range(0, h, 2) for x in range(0, w, 2) if fa[x, y] > 0]
    for ref in refs:
        ra = ref.getchannel('A').load()
        rp = ref.load()
        fp = first.load()
        for oy in range(SIZE - h - 6, 7):
            for ox in range(SIZE - w - 6, 7):
                score = 0
                for x, y in pts:
                    X, Y = x + ox, y + oy
                    if not (0 <= X < SIZE and 0 <= Y < SIZE) or ra[X, Y] == 0:
                        score += 255
                    else:
                        score += sum(abs(a - b) for a, b in zip(fp[x, y][:3], rp[X, Y][:3])) // 3
                if best_score is None or score < best_score:
                    best, best_score = (ox, oy), score
    return best


def rotation(state: str, view: str) -> Image.Image:
    return Image.open(os.path.join(DL, state, 'rotations', f'{view}.png')).convert('RGBA')


def pick(spec, view: str) -> list[Image.Image]:
    """spec: [["anim", state, name, [프레임 번호...]] | ["rot", state] ...] 를 차례로 잇는다."""
    frames = []
    for part in spec:
        if part[0] == 'rot':
            frames.append(rotation(part[1], view))
            continue
        _, state, anim, idx = part
        src = load(state, anim.format(view=view), view)
        frames += [src[i] for i in (idx if idx else range(len(src)))]
    return frames


def strip_glow(im: Image.Image) -> None:
    """아주 밝은 흰빛(채도 낮고 밝음)과 노란 섬광 픽셀을 투명하게. 몸·방패는 그보다 어둡다."""
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            bright_white = min(r, g, b) >= 185
            yellow = r >= 160 and g >= 130 and r - b >= 60
            if bright_white or yellow:
                px[x, y] = (0, 0, 0, 0)
    for y in range(1, im.height - 1):  # 홀로 떨어진 점 (섬광 부스러기)
        for x in range(1, im.width - 1):
            if px[x, y][3] and not any(px[x + dx, y + dy][3] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy):
                px[x, y] = (0, 0, 0, 0)


def silhouette(im: Image.Image, color) -> Image.Image:
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    src, dst = im.load(), out.load()
    for y in range(im.height):
        for x in range(im.width):
            if src[x, y][3] > 0:
                dst[x, y] = color + (src[x, y][3],)
    return out


def save_sheet(frames, path):
    sheet = Image.new('RGBA', (SIZE * len(frames), SIZE), (0, 0, 0, 0))
    for i, im in enumerate(frames):
        sheet.alpha_composite(im, (SIZE * i, 0))
    sheet.save(path)
    return sheet


def main():
    os.makedirs(OUT, exist_ok=True)
    counts = {}
    for name, spec in PLAN.items():
        for view in VIEWS:
            frames = pick(spec, view)
            if name == 'slam':  # 내리꽂는 장 발밑에 PixelLab 이 남긴 얼룩 (먼지는 게임 이펙트가 그림) 지움
                for im in frames:
                    im.paste((0, 0, 0, 0), (0, FOOT_ROW + 2, SIZE, SIZE))
                for im in frames[9:12]:  # PixelLab 이 그려 넣은 흰 궤적·노란 섬광 (이펙트는 게임이 그림) 지움
                    strip_glow(im)
            counts[name] = len(frames)
            save_sheet(frames, os.path.join(OUT, f'{name}_{view}.png'))
            save_sheet([silhouette(f, (8, 8, 14)) for f in frames], os.path.join(OUT, f'{name}_{view}_black.png'))
            save_sheet([silhouette(f, (250, 252, 255)) for f in frames], os.path.join(OUT, f'{name}_{view}_white.png'))
    print('frames:', counts)


if __name__ == '__main__':
    main()
