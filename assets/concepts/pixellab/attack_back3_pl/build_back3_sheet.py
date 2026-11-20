"""후면 3타(찌르기) 다시 만들기 (2026-11-20 사용자: 2타처럼 3타도 후면을 PixelLab 으로).

2타와 같은 방법 (attack_back2_pl/build_back2_sheet.py):
- 시작 = 새 후면 2타의 끝 자세(m5/f8: 왼쪽 어깨 위로 쳐든 칼, 2타에서 바로 이어짐),
  끝 = 정면 3타 때 만든 주인공 상태 `Attack3_Thrust_Short` 의 뒷모습 (곧게 찌른 칼끝만 후드 위로).
- 사이 동작: pixminimax 8장, "내내 등을 보임" 을 못 박음. t5 는 몸을 옆으로 틀어 맨손이 보여 못 씀 → t42 사용
  (칼을 오른쪽 허리로 당겨 살짝 웅크린 채 버티다가 곧게 찌름).
- 장 고르기 (정면 3타와 같은 순서): 1 f1 · 2 f2 · 3 f4 · 4 f6 · 5 f7 (오른쪽 허리로 당겨 찌를 준비) · 6~8 f8 (찌름).
  찌르기라 잔상은 없음.
출력: player_import/remake_raw/attack_back3_pl_68.png (칸 0 = 서 있는 뒷모습, 1~8 = 위 순서).
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IMPORT = os.path.normpath(os.path.join(HERE, '..', 'player_import'))
sys.path.insert(0, IMPORT)
import build_parry_front as pf  # noqa: E402

POSE = os.path.normpath(os.path.join(HERE, '..', 'enchant_pose'))
RAW = os.path.join(IMPORT, 'remake_raw')
OFFSET = (1, 3)
PICK = ['f1', 'f2', 'f4', 'f6', 'f7', 'f8', 'f8', 'f8']


def main():
    palette = pf.game_palette()
    frames = [Image.open(os.path.join(POSE, 'idle_north_64.png')).convert('RGBA')]
    frames += [pf.snap(Image.open(os.path.join(HERE, 't42', f'{n}.png')).convert('RGBA'), palette) for n in PICK]
    sheet = Image.new('RGBA', (68 * len(frames), 68), (0, 0, 0, 0))
    for k, f in enumerate(frames):
        sheet.alpha_composite(f, (k * 68 + OFFSET[0], OFFSET[1]))
    sheet.save(os.path.join(RAW, 'attack_back3_pl_68.png'))
    print('back hit 3 sheet', len(frames) - 1)


if __name__ == '__main__':
    main()
