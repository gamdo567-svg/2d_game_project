"""굴러오는 바위 그림을 3D 로 계산해 만든다 (2026-11-30, 사용자: 바위 그림 퀄이 낮고 굴러가는 게 어색함).

바위 = 구를 여러 평면으로 깎은 돌덩이 (깎인 면이 납작한 면이 되어 돌처럼 보임). 게임처럼 비스듬히 내려다본 카메라로
광선을 쏘아 정확히 그리고, 바위를 굴러가는 방향으로 실제로 돌려 장마다 깎인 면·금·얼룩이 위에서 앞으로 넘어온다.
- boulder_roll_v.png: 보는 사람 쪽(아래)으로 굴러옴 16장 (반대로 재생하면 먼 쪽으로)
- boulder_roll_h.png: 오른쪽으로 굴러감 16장 (반대로 재생하면 왼쪽으로)
- boulder_rest.png: 구멍 안에 있는 바위 (돌지 않음) 1장
프레임 96×96 (원본 픽셀), 바위 지름 약 86. 빛은 왼쪽 위, 명암은 픽셀풍으로 단계를 끊음, 바깥 1픽셀 어두운 테두리.
numpy 없이 표준 math 만 쓴다.

실행: python assets/concepts/traps/build_boulder.py
"""
import math
import random
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "assets" / "images" / "traps"
F = 96          # 프레임 크기
R = 43.0        # 바위 반지름 (픽셀)
FRAMES = 16
ELEV = math.radians(55)  # 카메라가 바닥에서 내려다보는 각 (90 이면 바로 위)

RAMP = [(38, 31, 29), (61, 51, 46), (86, 73, 64), (112, 97, 84), (140, 124, 107), (170, 154, 133), (198, 184, 160)]
OUTLINE = (26, 20, 19)


def norm(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def mul(m, v):
    return tuple(dot(row, v) for row in m)


def mul_t(m, v):  # 전치 곱 (월드 → 재질)
    return tuple(m[0][i] * v[0] + m[1][i] * v[1] + m[2][i] * v[2] for i in range(3))


rng = random.Random(7)
PLANES = [norm((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))) for _ in range(24)]
DEPTHS = [rng.uniform(0.76, 0.90) for _ in range(24)]


def _crack():
    """짧은 금: 표면의 한 점(c)을 지나는 평면(n ⊥ c) 위에서 c 가까이만."""
    c = norm((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
    a = norm((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
    n = norm(tuple(ai - dot(a, c) * ci for ai, ci in zip(a, c)))
    return c, n, rng.uniform(0.80, 0.90), rng.uniform(0, 6.28)


CRACKS = [_crack() for _ in range(7)]
WAVES = [tuple(rng.gauss(0, 3.2) for _ in range(3)) for _ in range(6)]
PHASES = [rng.uniform(0, 6.28) for _ in range(6)]

# 카메라 기준 (월드: x 오른쪽, y 먼 쪽, z 위)
RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, math.sin(ELEV), math.cos(ELEV))          # 화면 위
TOWARD = (0.0, -math.cos(ELEV), math.sin(ELEV))     # 카메라 쪽
LIGHT = norm(tuple(-0.55 * r + 0.65 * u + 0.55 * t for r, u, t in zip(RIGHT, UP, TOWARD)))
D = tuple(-c for c in TOWARD)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return ((1, 0, 0), (0, c, -s), (0, s, c))


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))


def render(rot) -> Image.Image:
    """rot: 재질 → 월드 회전. 바위를 그린 RGBA 한 장."""
    planes = [mul(rot, n) for n in PLANES]
    img = Image.new("RGBA", (F, F))
    px = img.load()
    hits = [[False] * F for _ in range(F)]
    for y in range(F):
        for x in range(F):
            u = (x + 0.5 - F / 2) / R
            v = (F / 2 - (y + 0.5)) / R
            o = tuple(u * r + v * w + 2.0 * t for r, w, t in zip(RIGHT, UP, TOWARD))
            b = dot(o, D)
            disc = b * b - (dot(o, o) - 1.0)
            if disc <= 0:
                continue
            sq = math.sqrt(disc)
            t_in, t_out = -b - sq, -b + sq
            which, second, ok = -1, -1e9, True
            for i, (n, dep) in enumerate(zip(planes, DEPTHS)):
                on, dn = dot(o, n), dot(D, n)
                if abs(dn) < 1e-9:
                    if on > dep:
                        ok = False
                        break
                    continue
                t = (dep - on) / dn
                if dn < 0:
                    if t > t_in:
                        second, which, t_in = max(second, t_in), i, t
                    else:
                        second = max(second, t)
                else:
                    t_out = min(t_out, t)
            if not ok or t_in > t_out:
                continue
            hits[y][x] = True
            p = tuple(oc + t_in * dc for oc, dc in zip(o, D))
            nrm = planes[which] if which >= 0 else norm(p)
            mat = mul_t(rot, p)
            lam = max(0.0, dot(nrm, LIGHT))
            shade = 0.12 + 0.88 * lam
            shade -= 0.18 * min(1.0, max(0.0, -dot(p, UP) - 0.2))   # 아래쪽은 어두움
            shade += 0.10 * sum(math.sin(dot(mat, w) + ph) for w, ph in zip(WAVES, PHASES)) / 6
            if t_in - second < 0.02 and lam > 0.35:  # 깎인 면 모서리의 밝은 턱
                shade += 0.18
            q = [math.floor(c * 14) for c in mat]
            h = (q[0] * 73856093 ^ q[1] * 19349663 ^ q[2] * 83492791) & 1023
            shade += -0.08 if h < 50 else (0.08 if h > 1000 else 0.0)
            level = max(0, min(len(RAMP) - 1, int(shade * (len(RAMP) - 0.01))))
            color = RAMP[level]
            if dot(nrm, TOWARD) > 0.25:
                m = norm(mat)
                for c, n, reach, ph in CRACKS:
                    if dot(m, c) > reach and abs(dot(mat, n) + 0.045 * math.sin(13 * dot(m, norm(
                            tuple(c[(i + 1) % 3] * n[(i + 2) % 3] - c[(i + 2) % 3] * n[(i + 1) % 3] for i in range(3))))
                            + ph)) < 0.02:
                        color = RAMP[max(0, level - 3)]
                        break
            px[x, y] = (*color, 255)
    for y in range(F):  # 바깥 테두리 1픽셀
        for x in range(F):
            if hits[y][x]:
                continue
            if any(0 <= y + dy < F and 0 <= x + dx < F and hits[y + dy][x + dx]
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = (*OUTLINE, 255)
    return img


def strip(frames):
    sheet = Image.new("RGBA", (F * len(frames), F))
    for i, im in enumerate(frames):
        sheet.paste(im, (i * F, 0))
    return sheet


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    angles = [2 * math.pi * k / FRAMES for k in range(FRAMES)]
    # 보는 사람 쪽(-y)으로 굴러옴: x 축으로 + 회전 (꼭대기가 -y 로 넘어옴)
    strip([render(rot_x(a)) for a in angles]).save(OUT / "boulder_roll_v.png")
    # 오른쪽(+x)으로 굴러감: y 축으로 + 회전 (꼭대기가 +x 로 넘어감)
    strip([render(rot_y(a)) for a in angles]).save(OUT / "boulder_roll_h.png")
    render(((1, 0, 0), (0, 1, 0), (0, 0, 1))).save(OUT / "boulder_rest.png")
    print("saved", OUT)


if __name__ == "__main__":
    main()
