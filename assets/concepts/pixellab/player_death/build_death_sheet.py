"""주인공 쓰러지는 동작 시트 (2026-12-04 사용자 결정: 쓰러짐 + YOU DIED 판).

PixelLab `animate_image_pixminimax`: 서 있는 그림(enchant_pose/idle_<방향>_64.png 를 68 칸에 (1, 3) 자리로 놓은 idle_<방향>_68.png)
→ 8장 (휘청 → 무릎을 꿇음 → 앞으로 엎어져 누움).
- 정면(south)·측면(east)은 2차(<방향>_fall_v2): 1차는 쓰러지며 후드 밑 얼굴이 드러나 (주인공은 상안면을 그림자로 가림)
  "후드가 늘 얼굴을 가림" 을 넣어 다시.
- 후면(north)은 1차(north_fall_v1): 무릎 꿇을 때 PixelLab 이 맨살 팔을 그려 살색을 어두운 소매 색으로 칠함.
몸 색은 게임 주인공 색 중 가장 가까운 색으로 맞춤 (패링 정면·검 입히기와 같음).
출력: assets/images/player/dead/{front,side,back}.png (68×68 장 8개, 발은 아래에서 9 줄 위 = config.PLAYER_DEATH_FOOT)
실행: python assets/concepts/pixellab/player_death/build_death_sheet.py
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'player_import'))
import build_parry_front as pf  # noqa: E402

OUT = os.path.join(ROOT, 'assets', 'images', 'player', 'dead')
VIEWS = {'front': 'south_fall_v2', 'side': 'east_fall_v2', 'back': 'north_fall_v1'}
FRAMES = range(1, 9)  # f0 = 넣은 서 있는 그림
SIZE = 68
# 후면 맨살 팔 → 소매 색 (build_enchant_pose.SKIN_TO_SLEEVE 와 같은 짝)
SKIN_TO_SLEEVE = {(254, 165, 118): (61, 43, 45), (144, 84, 73): (42, 28, 32), (147, 103, 95): (52, 34, 39)}


def sleeve(frame):
    """후면: 살색(맞춘 뒤 밝은 살색 두 단계 포함) → 소매 색. 뒷모습에는 밝은 색이 살색뿐이라 밝기로 가름."""
    px = frame.load()
    for y in range(frame.height):
        for x in range(frame.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            if (r, g, b) in SKIN_TO_SLEEVE:
                px[x, y] = SKIN_TO_SLEEVE[(r, g, b)] + (a,)
            elif r >= 180:
                px[x, y] = (61, 43, 45, a) if r >= 220 else (42, 28, 32, a)
    return frame


def main():
    os.makedirs(OUT, exist_ok=True)
    palette = pf.game_palette()
    for view, folder in VIEWS.items():
        sheet = Image.new('RGBA', (SIZE * len(FRAMES), SIZE), (0, 0, 0, 0))
        for k, i in enumerate(FRAMES):
            frame = Image.open(os.path.join(HERE, folder, f'f{i}.png')).convert('RGBA')
            frame = pf.snap(frame, palette)
            if view == 'back':
                frame = sleeve(frame)
            sheet.alpha_composite(frame, (k * SIZE, 0))
        sheet.save(os.path.join(OUT, f'{view}.png'))
        print(view, sheet.size)


if __name__ == '__main__':
    main()
