"""후면 3타(찌르기) 다시 만들기 (2026-11-20 사용자: 2타처럼 3타도 후면을 PixelLab 으로).

2타와 같은 방법 (attack_back2_pl/build_back2_sheet.py):
- 시작 = 새 후면 2타의 끝 자세(m5/f8: 왼쪽 어깨 위로 쳐든 칼, 2타에서 바로 이어짐),
  끝 = 정면 3타 때 만든 주인공 상태 `Attack3_Thrust_Short` 의 뒷모습 (곧게 찌른 칼끝만 후드 위로).
- 사이 동작: pixminimax 8장, "내내 등을 보임" 을 못 박음. t5 는 몸을 옆으로 틀어 맨손이 보여 못 씀 → t42 사용
  (칼을 오른쪽 허리로 당겨 살짝 웅크린 채 버티다가 곧게 찌름).
- 장 고르기 (정면 3타와 같은 순서): 1 f1 · 2 f2 · 3 f4 · 4 f6 · 5 f7 (오른쪽 허리로 당겨 찌를 준비) · 6~8 f8 (찌름).
  찌르기라 잔상은 없음.
~~장 고르기 위~~ → **5차 (2026-11-21 사용자: 측면·정면에 비해 동작이 너무 없고 찌르는 느낌이 약함, 측면·정면에서 크게 벗어나지 않게)**:
측면·정면처럼 "웅크려 칼을 뒤로 당김 → 내디디며 곧게 찌름" 이 되도록 핵심 자세 두 개를 새로 그림 (PixelLab 주인공 상태, 64칸):
`Attack3_Coil_64` (깊게 웅크려 두 손으로 칼을 오른쪽 허리 아래로 당김), `Attack3_Lunge_64` (한 발 내디뎌 두 팔을 곧게 뻗어 찌름,
칼날이 후드 위로 곧게, 망토가 양옆으로 퍼짐). 사이는 pixminimax 8장씩 두 번: a71 (2타 끝 자세 → 당김), b72 (당김 → 찌름).
장 고르기 (정면 3타와 같은 박자, 첫 장부터 칼을 내림): 1 a4 · 2 a5 · 3 a7 · 4 a8 (칼을 왼쪽 어깨에서 내려 오른쪽 허리로 당기며 웅크림) ·
5 b3 (한껏 웅크려 버팀) · 6 b5 (찌름, 칼날이 후드 위로) · 7 b6 · 8 b8 (망토가 양옆으로 퍼졌다 자리 잡음).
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
PICK = [('a71', 'f4'), ('a71', 'f5'), ('a71', 'f7'), ('a71', 'f8'), ('b72', 'f3'), ('b72', 'f5'), ('b72', 'f6'), ('b72', 'f8')]


def main():
    palette = pf.game_palette()
    frames = [Image.open(os.path.join(POSE, 'idle_north_64.png')).convert('RGBA')]
    frames += [pf.snap(Image.open(os.path.join(HERE, d, f'{n}.png')).convert('RGBA'), palette) for d, n in PICK]
    sheet = Image.new('RGBA', (68 * len(frames), 68), (0, 0, 0, 0))
    for k, f in enumerate(frames):
        sheet.alpha_composite(f, (k * 68 + OFFSET[0], OFFSET[1]))
    sheet.save(os.path.join(RAW, 'attack_back3_pl_68.png'))
    print('back hit 3 sheet', len(frames) - 1)


if __name__ == '__main__':
    main()
