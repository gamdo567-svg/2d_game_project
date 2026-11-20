"""정면 2타 끝 반동 (2026-11-20 사용자: 측면은 마지막에 반동이 있는데 정면·후면은 끝 프레임이 적어 디테일이 없음).

원래 정면 2타(remake_raw/attack_front_final_68.png 2행, v9)의 1~8 장은 그대로 두고, 끝 자세(8번째)에서 pixminimax 8장으로
"쳐올린 뒤 몸이 살짝 내려앉았다 튀어 오르고 망토가 크게 휘날렸다 감기며 자리 잡음" 을 그려(ft5 사용, ft42 는 망토가 덜 감김)
9·10 번째로 붙인다 (f4 망토가 휘날림 · f8 자리 잡음).
~~1~6 + ft5 f2·f4·f6·f8~~ → 7·8 을 새 그림으로 바꿔 원래 그림과 달라졌음 (같은 날 사용자: 반동만 붙여 달랬는데 다른 그림을 만듦). 칼은 게임이 그리므로 파란 칼은 칼 자리 어림·지우기에만 쓰인다.
출력: player_import/remake_raw/attack_front2_ext_68.png (칸 0 = 서 있기, 1~10).
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IMPORT = os.path.normpath(os.path.join(HERE, '..', 'player_import'))
sys.path.insert(0, IMPORT)
import build_parry_front as pf  # noqa: E402

RAW = os.path.join(IMPORT, 'remake_raw')
# ~~f4 · f6 · f8~~ → f2 · f6 · f8 (같은 날 사용자: 후반에 너무 움찔거림): f4 는 후드가 옆으로 3 픽셀 쏠려 발은 그대로인데 윗몸만 튐.
# f2 → f6 → f8 은 반동으로 2 픽셀 내려앉았다 돌아오고 옆으로는 1 픽셀 안.
TAIL = ['f2', 'f6', 'f8']  # 칸 9·10·11


def main():
    palette = pf.game_palette()
    src = Image.open(os.path.join(RAW, 'attack_front_final_68.png')).convert('RGBA')
    cells = [src.crop((k * 68, 68, (k + 1) * 68, 136)) for k in range(9)]  # 칸 0 + 원래 1~8 그대로
    cells += [pf.snap(Image.open(os.path.join(HERE, 'ft5', f'{n}.png')).convert('RGBA'), palette) for n in TAIL]
    sheet = Image.new('RGBA', (68 * len(cells), 68), (0, 0, 0, 0))
    for k, c in enumerate(cells):
        sheet.alpha_composite(c, (k * 68, 0))
    sheet.save(os.path.join(RAW, 'attack_front2_ext_68.png'))
    print('front hit 2 ext', len(cells) - 1)


if __name__ == '__main__':
    main()
