"""후면 2타(올려베기) 다시 만들기 (2026-11-20 사용자: 이제 2타 후면 동작 제대로 만들 차례 → PixelLab 새 핵심 자세 + 사이 동작).

예전 후면 2타는 몸이 거의 그대로이고 쳐올린 뒤 칼이 오른쪽 아래로 처져(정면은 왼쪽 어깨 위로 높이 듦) 잔상만 혼자 움직였다.
- 시작·끝 자세: 정면 2타(v9)를 만들 때 쓴 주인공 캐릭터 상태 `Attack2_Start_Pose`·`Attack2_End_Pose` 의 뒷모습(north, 64×64).
  시작 = 두 손으로 칼을 오른쪽 아래로 끌어 내림, 끝 = 두 손을 오른쪽 어깨 위로 들고 칼날이 머리 위를 지나 왼쪽 위로 (정면 끝 자세를 뒤에서 본 모습).
- 사이 동작: pixminimax 8장 (시작·끝 지정). 처음 두 번(s11, s29)은 몸을 옆으로 돌려 얼굴이 보여 못 씀 →
  "내내 등을 보이고 얼굴이 보이지 않음" 을 못 박아 다시 (s5·s42). 그런데 끝 자세가 오른쪽 어깨(화면 오른쪽)라 정면과 반대였다:
  정면 2타는 칼을 왼쪽 어깨 위로 들어 끝남 (칼 자리표 손 (61~63, 27) = 화면 오른쪽 위) → 뒤에서 보면 화면 왼쪽.
  그래서 끝 자세를 좌우로 뒤집어(end_north_mirror_64.png) 다시 그려 칼이 등 뒤를 오른쪽 아래 → 왼쪽 위로 비스듬히 가로지르게 (m5 사용).
- 장 고르기 (정면 2타와 같은 순서·박자): 1 f0 · 2 f1 · 3 f1 · 4 f2 (낮은 준비 → 들기 시작) · 5 f4 (칼을 곧게 세워 쳐올림) ·
  6 f5 (머리 위로) · 7 f7 · 8 f8 (쳐든 끝 자세). 5·6 장에는 정면 같은 장(4·5)의 잔상을 좌우로 뒤집어 몸 뒤에 넣는다
  (예전 후면 2타와 같은 방법, build_attack_back_v3.front_smear).
- 색: 파란 칼을 뺀 몸 픽셀을 게임 주인공 색 중 가장 가까운 색으로 (build_parry_front.snap).
출력: player_import/remake_raw/attack_back2_pl_68.png (칸 0 = 서 있는 뒷모습, 1~8 = 위 순서). export_to_game.py 가 읽는다.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IMPORT = os.path.normpath(os.path.join(HERE, '..', 'player_import'))
sys.path.insert(0, IMPORT)
import build_attack_back_v3 as v3  # noqa: E402
import build_parry_front as pf  # noqa: E402
import build_parry_back as pb  # noqa: E402  (파란 잔상 색)

POSE = os.path.normpath(os.path.join(HERE, '..', 'enchant_pose'))
RAW = os.path.join(IMPORT, 'remake_raw')
OFFSET = (1, 3)  # 64 그림을 68 칸에 놓는 자리 (입히기 자세와 같음)
# 5차 (같은 날 사용자: 측면에 비해 정면·후면이 동작도 부실하고 생동감·망토 움직임이 적음, 후면이 특히 어설픔):
# 같은 시작·끝 자세로 16장, "깊게 웅크림 → 앞으로 크게 내딛으며 몸을 비틀어 쳐올림 → 망토가 오른쪽으로 크게 날렸다 늦게 따라와 자리 잡음"
# 을 자세히 적어 다시 (d5 사용. d77 은 칼이 반대쪽으로 낮게 가 못 씀). 웅크리는 동안 몸이 3/4 로 틀어져 옆얼굴이 조금 보임.
# 장: f0 · f2 · f3 · f4 (웅크려 칼을 오른쪽 아래로 당김) · f5 (PixelLab 이 그린 큰 잔상과 함께 쳐올림) · f6 (칼을 머리 옆으로) ·
# f8 · f10 (쳐든 끝 자세, 망토가 펄럭이며 자리 잡음). 잔상은 PixelLab 것을 써 정면 잔상은 넣지 않음.
SOURCE = 'd5'
# 끝 세 장 ~~f6 · f8 · f10~~ → f7 · f12 · f15 (같은 날 사용자: 마지막에 목이 갑자기 꺾이듯 오른쪽으로 내려앉음): f6 은 머리가 옆을 보며
# 꼿꼿하다가 f7~f10 에서 후드가 갑자기 오른쪽으로 기울어 내려앉고 f12~f16 에서 서서히 바로 섬. 기운 채 끝나 다음 동작(꼿꼿한 후드)으로도 튐.
# f7 부터 기울어 f15 에서 바로 서게 해 목이 서서히 돌아오고 다음 동작과 이어짐 (옆얼굴이 보이던 f6 도 빠짐).
# 반동 (같은 날 사용자: 측면은 끝에 반동이 있는데 정면·후면은 끝 프레임이 적어 디테일이 없음): 8 → 10장, 쳐든 뒤 4장을
# 측면처럼 같은 간격으로 (망토가 날렸다 펄럭이며 자리 잡고 후드가 서서히 바로 섬).
# ~~f9 · f11 · f13 · f16~~ 원래 끝 세 장(f7 · f12 · f15)은 그대로 두고 그 사이에 같은 PixelLab 장 f9 · f13 만 끼움
# (같은 날 사용자: 반동만 붙여 달랬는데 다른 그림을 만듦). 후드는 다른 장처럼 서기 후드로 바꿔 끼움.
# 측면 기준 8장 (2026-11-21 사용자: 후면만 타이밍이 다름 — 측면·정면은 준비 2 → 쳐올림 2 → 반동 4 같은 간격인데 후면은 준비 4장 10장):
# 준비 f2 f4 (웅크려 칼을 당김) → 쳐올림 f5 (PixelLab 잔상) · f7 (정면 4번째 잔상을 뒤집어 넣음) → 반동 f9 f12 f13 f15.
PICK = ['f2', 'f4', 'f5', 'f7', 'f9', 'f12', 'f13', 'f15']
SMEAR = {4: 3}  # 4번째 장에 정면 2타(측면 기준 8장) 4번째 장의 머리 위 잔상을 뒤집어 넣음 (측면·정면처럼 쳐올림 두 장 모두 잔상)
ATTACK_FOOT_ROW = 64 - 8 - 1


def foot_row(im):
    a = im.getchannel('A')
    return max(y for y in range(im.height) if any(a.getpixel((x, y)) for x in range(im.width)))


def add_front_smear(cell, k, cb, foot):
    """정면 2타 k 번째 장의 잔상을 몸 가운데(cb)를 축으로 뒤집어 이 칸의 몸 뒤(빈 곳)에 파란 잔상으로."""
    front = Image.open(os.path.join(v3.GAME, 'sword_attack', 'front_2.png')).convert('RGBA')
    fw = front.width // 8
    f = front.crop((k * fw, 0, (k + 1) * fw, front.height))
    cf = v3.hood_centre_x(front.crop((0, 0, fw, front.height)))
    px, fpx = cell.load(), f.load()
    for y in range(f.height):
        for x in range(f.width):
            if v3.is_smear(fpx[x, y]):
                cx, cy = math.floor(cf + cb - x), y - ATTACK_FOOT_ROW + foot
                if 0 <= cx < cell.width and 0 <= cy < cell.height and px[cx, cy][3] == 0:
                    px[cx, cy] = pb.BLUE


def main():
    palette = pf.game_palette()
    idle = Image.open(os.path.join(POSE, 'idle_north_64.png')).convert('RGBA')
    frames = [idle] + [pf.snap(Image.open(os.path.join(HERE, SOURCE, f'{name}.png')).convert('RGBA'), palette) for name in PICK]
    sheet = Image.new('RGBA', (68 * len(frames), 68), (0, 0, 0, 0))
    first = Image.new('RGBA', (68, 68), (0, 0, 0, 0))
    first.alpha_composite(idle, OFFSET)
    cb, foot = v3.hood_centre_x(first), foot_row(first)
    for k, f in enumerate(frames):
        cell = Image.new('RGBA', (68, 68), (0, 0, 0, 0))
        cell.alpha_composite(f, OFFSET)
        if k in SMEAR:
            add_front_smear(cell, SMEAR[k], cb, foot)
        sheet.alpha_composite(cell, (k * 68, 0))
    sheet.save(os.path.join(RAW, 'attack_back2_pl_68.png'))
    print('back hit 2 sheet', len(frames) - 1)


if __name__ == '__main__':
    main()
