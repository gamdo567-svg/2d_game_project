"""게임 전역 설정 값.

현재 수치 대부분은 초기 환경 구성용 임시값이다.
값을 바꾸면 docs/DECISIONS.md 의 관련 항목도 함께 갱신한다.
"""
from pathlib import Path

# ----- 경로 -----
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PLAYER_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "player"

# ----- 화면 (픽셀) -----
SCREEN_WIDTH = 1024
SCREEN_HEIGHT = 576

# ----- 칸(타일) -----
# 논리 칸 크기: 도트 원본(에셋) 기준 한 칸의 픽셀 크기. 게임 로직은 칸 좌표만 쓴다.
LOGICAL_TILE_SIZE = 32
# 화면 표시 배율. 이 값만 바꾸면 타일·주인공 표시 크기가 함께 바뀐다 (확대/축소).
# 도트가 흐려지지 않도록 정수 배율을 권장한다.
RENDER_SCALE = 2
RENDER_TILE_SIZE = LOGICAL_TILE_SIZE * RENDER_SCALE  # 64: 한 칸이 화면에 그려지는 크기(픽셀)

# 맵(월드) 크기 (칸). 표시 배율과 무관하다.
GRID_COLS = 32
GRID_ROWS = 18
# 한 화면에 보이는 칸 수 (참고용). 1024×576 / 64 = 16×9
VIEW_COLS = SCREEN_WIDTH / RENDER_TILE_SIZE
VIEW_ROWS = SCREEN_HEIGHT / RENDER_TILE_SIZE

# ----- 맵 -----
# 글자 맵 파일 (D-023): # 벽, . 바닥, P 주인공 시작 칸. 크기는 GRID_COLS × GRID_ROWS 와 같아야 한다.
MAP_DIR = PROJECT_ROOT / "assets" / "maps"
FIELD_MAP_PATH = MAP_DIR / "test_room.txt"
# 맵 바탕 그림 (2026-11-19 지하 미궁 타일): 맵 칸 수 × 32 픽셀 한 장. 바닥·벽(윗면 + 3/4 벽돌 앞면)·그늘을 미리 합친 것.
# assets/concepts/pixellab/labyrinth/build_map_bg.py 가 글자 맵에서 만든다. 없으면 예전처럼 단색 네모로 그린다.
MAP_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "maps"
# 효과음 (2026-12-01 사용자 결정: PixelLab 으로 생성, 몬스터·함정·주인공). 파일 assets/sounds/sfx/<이름>.wav
SOUND_DIR = PROJECT_ROOT / "assets" / "sounds" / "sfx"
# 공간 음향 (2026-12-04 사용자: 벽 뒤 소리는 3D 공간음향 느낌으로 약간 작게, [제안]): 벽 칸 하나마다 per_wall 배 (최소 floor 배),
# 양 끝 skip 칸 안의 벽은 셈하지 않음 (벽에 박힌 함정 소리). 좌우: pan_range 칸 옆이면 반대쪽을 pan_depth 만큼 줄임
SOUND_SPATIAL = {"per_wall": 0.55, "floor": 0.2, "skip": 0.75, "pan_range": 8.0, "pan_depth": 0.7}
SOUND_VOLUME = 0.7  # 전체 볼륨 0~1
SOUND_FULL_RANGE = 5.0  # 칸. 주인공에게서 이만큼 안은 제 크기
SOUND_MAX_RANGE = 14.0  # 칸. 이보다 멀면 안 들림 (사이는 거리에 비례해 작아짐)
SOUND_COOLDOWN = 0.08  # 초. 같은 소리가 이보다 짧은 간격으로는 겹쳐 울리지 않음
SOUND_CHANNELS = 32  # 동시에 울릴 수 있는 소리 수
# 소리마다 크기 (1 이 기본). 자주 나거나 긴 소리는 작게
SOUND_GAIN = {"boulder_roll": 0.55, "tesla_zap": 0.35, "miner_run": 0.6, "flame_warn": 0.5, "spike_up": 0.6,
              "axe_swing": 0.7, "arrow_fire": 0.8, "golem_laser_charge": 0.7, "land": 0.6, "jump": 0.6,
              "sword_swing1": 0.75, "sword_swing2": 0.75, "sword_thrust": 0.75, "miner_pull": 0.8,
              "burning_loop": 0.5, "enchant_fire": 0.8, "enchant_lightning": 0.8, "enchant_dark": 0.8,
              "plasma_zap": 0.45, "loot_pickup": 0.6}  # 찌릿찌릿은 1초마다 상대마다 나서 작게 (2026-12-04)
# 배경음 (2026-12-01 사용자 요청: 지하 미궁 앰비언트). PixelLab 음악을 반복 구간만 잘라 계속 반복 (assets/sounds/build_bgm.py)
BGM_PATH = PROJECT_ROOT / "assets" / "sounds" / "bgm" / "labyrinth.wav"
BGM_VOLUME = 0.35  # [임시값] 0~1. 효과음 밑에 깔리게
BGM_FADE_MS = 800  # 방을 옮겨 배경음이 켜지거나 꺼질 때 서서히
# 1스테이지 (2026-11-30 사용자 결정: 방 5개, 방마다 크기가 다름, 앞뒤로 오감, 마지막 방은 몬스터를 다 잡으면 출구가 열림)
STAGE1_MAPS = [MAP_DIR / f"stage1_{i}.txt" for i in range(0, 6)]  # 1-0 은 허수아비 하나뿐인 시험장 (2026-12-01)
STAGE1_NAMES = ["1-0", "1-1", "1-2", "1-3", "1-4", "1-5"]
STAGE1_SILENT_ROOMS = ("1-0",)  # 배경음을 틀지 않는 방 (2026-12-01 사용자: 1-0 시험장은 배경음 없이)
STAGE_FADE_TIME = 0.35  # 초. 문에 들어서면 이만큼 어두워졌다가 다음 방에서 이만큼 밝아짐
STAGE_BANNER_TIME = 2.0  # 초. 방에 들어서면 위에 방 이름이 뜨는 시간
STAGE_CLEAR_TIME = 6.0  # 초. STAGE CLEAR 를 보여 주는 시간
STAGE_BANNER_COLOR = (255, 232, 180)
STAGE_BANNER_SHADOW = (24, 20, 18)
STAGE_BANNER_TEXT_SIZE = 24
STAGE_BANNER_TOP = 72  # 픽셀. 화면 위에서 판 가운데까지
STAGE_BANNER_SLIDE = 0.3  # 초. 내려오고 올라가는 시간
STAGE_BANNER_RISE = 110  # 픽셀. 화면 밖 위에서 내려옴


def map_background_path(map_path) -> str:
    """글자 맵 파일에 짝지은 바탕 그림 경로 (test_room.txt → images/maps/test_room_bg.png)."""
    return str(MAP_IMAGE_DIR / f"{Path(map_path).stem}_bg.png")


# 솟은 벽 윗면 (2026-11-19 사용자: 한 칸 두께 벽은 윗면이 안 보임): 위가 바닥인 벽 칸은 윗면이 위 칸으로 이만큼(원본 픽셀) 솟는다.
# 그림 '<맵>_walltop.png' 는 맵 줄마다 이 높이의 띠 (맨 위 줄부터). 인물과 줄 순서대로 그려 벽 뒤에 선 인물의 발을 가린다.
MAP_WALL_OVERHANG = 12


# 벽 횃불 (2026-11-19 사용자: 횃불 일렁임): 맵 그림을 만들 때 자리를 '<맵>_torches.json' 으로 내보내고, 게임이 불꽃 그림(가로 여러 장)을
# 돌려 그리며 그 위에 따뜻한 빛 고리를 깜빡이듯 그린다. 바탕 그림의 빛은 그대로이고 고리만 흔들린다.
MAP_TORCH_SHEET = str(MAP_IMAGE_DIR / "torch.png")
MAP_TORCH_GLOW = str(MAP_IMAGE_DIR / "torch_glow.png")
MAP_TORCH_FPS = 10  # 불꽃 그림 넘기는 빠르기 (장/초)
MAP_TORCH_GLOW_BASE = 0.7  # 빛 고리 불투명도 가운데 값
MAP_TORCH_GLOW_SWING = 0.25  # 위아래로 흔들리는 폭 (두 사인파를 섞어 불규칙하게)


def map_torches_path(map_path) -> str:
    """글자 맵 파일에 짝지은 횃불 자리 파일 경로 (test_room.txt → images/maps/test_room_torches.json)."""
    return str(MAP_IMAGE_DIR / f"{Path(map_path).stem}_torches.json")


def map_walltop_path(map_path) -> str:
    """글자 맵 파일에 짝지은 솟은 벽 윗면 그림 경로 (test_room.txt → images/maps/test_room_walltop.png)."""
    return str(MAP_IMAGE_DIR / f"{Path(map_path).stem}_walltop.png")


# ----- 플레이어 그림 크기 -----
# 스프라이트 시트 원본 프레임 크기 (에셋 픽셀). 충돌은 논리적 칸 좌표로 처리한다.
PLAYER_SPRITE_WIDTH = 32
PLAYER_SPRITE_HEIGHT = 48
# 화면에 그리는 크기 (렌더링 픽셀) = 원본 × RENDER_SCALE
PLAYER_RENDER_WIDTH = PLAYER_SPRITE_WIDTH * RENDER_SCALE  # 64
PLAYER_RENDER_HEIGHT = PLAYER_SPRITE_HEIGHT * RENDER_SCALE  # 96

# ----- 플레이어 이동 -----
# [임시값] PRE-PRD 2.1 [제안] 초기값 후보. 실제 플레이 후 조정한다.
PLAYER_MOVE_SPEED = 4.0  # 칸/초 (한 칸 이동 시간 = 0.25초). 2026-11-17 사용자 요청으로 6 → 4 (골렘 예고 중 걸어서 쉽게 빠져나가서)
# 시작 위치 (칸 좌표). 맵 중앙 칸.
PLAYER_START_COL = GRID_COLS // 2
PLAYER_START_ROW = GRID_ROWS // 2

# ----- 플레이어 애니메이션 -----
# 스프라이트 시트: assets/images/player/<상태>/<front|back|side>.png 한 파일에 프레임을 가로로 이어 붙인다.
# 상태별 프레임 수 (방향마다 같음). 시트 가로 크기 = 프레임 수 × PLAYER_SPRITE_WIDTH
PLAYER_IDLE_FRAMES = 4  # 몸은 고정, 망토 끝만 흔들림
# 걷기: 예전 그림 유지 (2026-11-17 PixelLab 그림 두 가지와 비교한 뒤 사용자 결정: 픽셀 느낌에 더 잘 맞음)
PLAYER_WALK_FRAMES = 4  # 오른발 디딤 → 모음 → 왼발 디딤 → 모음
# [임시값] 프레임 하나를 보여 주는 시간(초). 실제 화면을 보며 조정한다.
PLAYER_IDLE_FRAME_DURATION = 0.2
PLAYER_WALK_FRAME_DURATION = 0.1

# ----- 플레이어 점프 / 패링 -----
# [임시값] 2026-11-10 사용자 승인.
# 패링은 애니메이션 없이 서 있는 그림을 쓴다 (공격 모션을 만들 때 함께 제작).
PLAYER_JUMP_DURATION = 0.7  # 초 (2026-11-17 착지 두 장을 넣으며 0.6 → 0.7, 공중 시간은 거의 그대로)
PLAYER_JUMP_HEIGHT = 1.0  # 칸. 그림만 띄우며 논리적 칸 위치는 그대로 (2026-11-10 높게 뛰도록 0.5 -> 1.0)
PLAYER_PARRY_DURATION = 0.4  # 초. 이 동안 이동 불가
PLAYER_PARRY_WINDOW = 0.15  # 초. 누른 순간부터 막기 판정
# 패링 쿨타임 (2026-11-21 사용자 결정): 패링 동작이 끝난 뒤 이 시간 동안 다시 패링할 수 없다. 그 패링이 성공했으면 쿨타임 없음
PLAYER_PARRY_COOLDOWN = 2.0  # 초
# 패링 그림 (2026-11-17 사용자 요청, 측면 → 2026-11-18 정면 추가, 후면은 아직 없음): PixelLab 그림을 공격과 같은 96×64 칸 5장으로 (칼 분리).
# 칼을 가슴 쪽으로 당김 → 위로 쳐올림(잔상) → 막기 자세 ×2 → 당김(복귀). 각 장이 끝나는 진행도 (막기 판정 0.15초 안에 막기 자세).
PLAYER_PARRY_FRAME_ENDS = (0.08, 0.18, 0.55, 0.85, 1.0)
# 방향별 칼 위치표 (손 x, 손 y, 각도, 몸 뒤). export_to_game.py 가 뽑은 값. 없는 방향은 서 있는 그림.
PLAYER_PARRY_SWORD = {
    "side": ((57, 28, 108, True), (60, 38, 60, False), (58, 35, 48, False), (58, 35, 48, False), (57, 28, 108, True)),
    # 정면 (2026-11-18): 측면을 기준으로 다시 그린 C안. 칼을 세워 당김 → 쳐올림 → 막기 ×2 → 당김 (측면과 같은 순서)
    "front": ((48, 35, 90, False), (51, 38, 60, False), (50, 36, 46, False), (50, 36, 46, False), (48, 35, 90, False)),
    # 후면 (2026-11-18): ChatGPT 핵심 자세(parry_back_kit). 칼은 몸 뒤(가려짐), 막기는 화면 왼쪽 위로 기움
    "back": ((56, 36, 90, True), (50, 35, 105, True), (46, 35, 126, True), (46, 35, 126, True), (56, 36, 90, True)),
}
# 점프 그림: 2026-11-17 PixelLab 으로 다시 그림 (사용자 결정: 정면 v7, 측면 v19, 후면 v14, 후드를 잡지 않음).
# 10프레임이 끝나는 진행도: 웅크림 → 깊게 웅크림 → 도약 → 공중 ×4 → 다리 폄 → 착지(깊게 웅크림) → 일어섬.
# 처음 PLAYER_JUMP_TAKEOFF_FRAMES 장이 끝나면 떠오르고, 마지막 PLAYER_JUMP_LANDING_FRAMES 장이 시작될 때 땅에 닿는다.
PLAYER_JUMP_FRAME_ENDS = (0.07, 0.15, 0.26, 0.37, 0.47, 0.57, 0.66, 0.76, 0.88, 1.0)
PLAYER_JUMP_TAKEOFF_FRAMES = 2
PLAYER_JUMP_LANDING_FRAMES = 2
# 점프 그림은 펄럭이는 망토가 잘리지 않게 가로 48, 공중에서 머리가 잘리지 않게 세로 56
PLAYER_JUMP_SPRITE_WIDTH = 48
PLAYER_JUMP_SPRITE_HEIGHT = 56  # 공중에서 머리가 잘리지 않게 위로 8줄 여유 (발 아래 기준으로 그림)
PLAYER_JUMP_FRAMES = len(PLAYER_JUMP_FRAME_ENDS)
# ----- 입력 기억 (조작감) -----
# 공격·점프·패링·회피를 지금 할 수 없는 순간(공격이 끝나기 직전, 경직, 착지 직전 등)에 눌러도
# 이 시간 동안 기억했다가 할 수 있게 되는 순간 실행한다. 2026-11-17 사용자 결정.
PLAYER_INPUT_BUFFER_TIME = 0.15  # 초

# ----- 플레이어 회피 -----
# [임시값] 2026-11-17 사용자 결정: Q, 누르고 있는 방향(없으면 바라보는 방향)으로 3칸을 0.25초에, 회피 중 내내 무적,
# 끝난 뒤 1초 동안 다시 쓸 수 없음. 도중에 벽·허수아비가 있으면 그 앞에서 멈춘다. 그림은 걷기 그림.
# (처음 5칸·0.25초 → 3칸·0.5초 → 느려서 3칸·0.25초. 모두 같은 날 사용자 요청)
PLAYER_DODGE_DISTANCE = 2  # 칸 (2026-11-17 사용자 요청으로 3 → 2)
PLAYER_DODGE_DURATION = 0.25  # 초
PLAYER_DODGE_COOLDOWN = 5.0  # 초 (회피가 끝난 뒤부터). 2026-11-17 사용자 요청으로 1 → 8, 2026-11-18 8 → 5
# 회피 그림 (2026-11-18): 핵심 자세는 ChatGPT, 사이는 PixelLab (assets/concepts/pixellab/player_import/dodge_kit/).
# 돌진 자세가 서 있는 그림보다 넓어 64×48 칸, 발 밑 가운데가 칸 아래 가운데. 왼쪽은 측면을 뒤집음.
# 0.25초 이동 동안 앞 PLAYER_DODGE_MOVE_FRAMES 장(웅크림 → 박차기 → 돌진), 도착한 뒤 나머지(미끄러짐 → 멈춤)를
# PLAYER_DODGE_TAIL_TIME 동안 더 보여 준다 (사용자 결정: 너무 빨라 스쳐 지나가서). 그림만이라 그동안 움직이거나
# 다른 행동을 하면 바로 끊긴다.
PLAYER_DODGE_SPRITE_WIDTH = 64
PLAYER_DODGE_SPRITE_HEIGHT = 48
PLAYER_DODGE_FRAMES = 8
PLAYER_DODGE_MOVE_FRAMES = 4
PLAYER_DODGE_TAIL_TIME = 0.3  # 초 (2026-11-18 사용자: 대시 뒤 너무 빨리 풀림 → 0.15 → 0.3, 미끄러짐·멈춤·일어섬 4장)
# 퍼펙트 회피 (2026-11-17 사용자 결정): 노란색 공격(패링 불가·회피 가능)이 터지기 이 시간 안에 그 범위 안에서 회피를 시작했으면
# 성공 → 회피 대기 시간을 없앤다. 타이밍은 넉넉하게.
PLAYER_PERFECT_DODGE_WINDOW = 0.4  # 초
PLAYER_PERFECT_TEXT_TIME = 0.6  # 초. 머리 위 "PERFECT" 표시
# 회피 잔상 (2026-11-18 사용자 요청): 회피하며 지나온 자리에 그림자 잔상이 남았다가 옅어지며 사라진다.
# ~~퍼펙트 회피일 때만~~ → 퍼펙트든 아니든 남는다 (같은 날 사용자 요청). 회피로 움직이는 동안 PLAYER_AFTERIMAGE_INTERVAL 초마다 남긴다.
PLAYER_AFTERIMAGE_INTERVAL = 0.05  # 초
PLAYER_AFTERIMAGE_TIME = 0.45  # 초. 잔상이 사라질 때까지
PLAYER_AFTERIMAGE_OPACITY = 0.8  # 처음 불투명도 (0~1), 사라질 때까지 0 으로 줄어든다

# ----- 플레이어 공격 (검 3단 콤보) -----
# [임시값] 2026-11-16 사용자 결정: 마우스 왼쪽 클릭, 제자리 공격, 공격 중 이동 불가,
# 3단 콤보(1타 사선 내려베기, 2타 올려베기, 3타 찌르기), 3타 후 약 1초 동안 공격 불가. 공격 판정은 몬스터 개발 때.
# 측면 공격: 2026-11-17 PixelLab 으로 다시 그림. 타마다 8프레임을 같은 간격으로 재생한다 (사용자 결정).
# 마지막 프레임은 마무리 자세이며, 다음 타로 이어질 때는 건너뛴다.
PLAYER_ATTACK_HITS = 3
PLAYER_ATTACK_FRAMES = 8
# 초, 타별. 2026-11-17 사용자 요청: 새 그림 기준 1.5배 느리게 (0.45, 0.45, 0.6) → 3타만 다시 1.2배 빠르게 0.9 → 0.75
PLAYER_ATTACK_DURATIONS = (0.675, 0.675, 0.75)
# 타별 프레임이 끝나는 진행도: 같은 간격 (선딜 = 판정 프레임 번호 / 8 × 한 타 시간)
PLAYER_ATTACK_FRAME_ENDS = tuple(
    tuple((i + 1) / PLAYER_ATTACK_FRAMES for i in range(PLAYER_ATTACK_FRAMES)) for _ in range(PLAYER_ATTACK_HITS)
)
# 타별·프레임별로 그림을 옮기는 양 (원본 픽셀, (앞쪽 +, 위쪽 +)). 칸 위치는 바뀌지 않는다.
# 모든 방향 그림에 몸 이동이 들어 있어 모두 0. 연출이 더 필요하면 여기서 조정한다.
PLAYER_ATTACK_FRAME_SHIFTS = tuple(((0, 0),) * PLAYER_ATTACK_FRAMES for _ in range(PLAYER_ATTACK_HITS))
# 공격 중에 클릭해 두면 이어지고, 한 타가 끝난 뒤 이 시간(초) 안에 클릭해도 다음 타로 이어진다.
PLAYER_ATTACK_COMBO_WINDOW = 0.3
# 걷는 중에 공격하면 걷던 칸을 평소 속도로 마저 가서 칸에 선 뒤 공격한다 (미끄러지며 공격하지 않게).
# 2026-11-18 사용자 요청: 칸을 0.05초 만에 재빨리 가던 것은 어색해 없앰.
# 공격 판정 (2026-11-17 사용자 결정, D-024): 칸 단위, 바라보는 방향으로 타별 칸 수, 휘두르는 프레임에 들어설 때 한 번.
PLAYER_ATTACK_REACH = (1, 1, 2)  # 1·2타 앞 1칸, 3타(찌르기) 앞 2칸
# 가로 칸 수 (2026-11-17 사용자 결정): 1·2타는 앞 1칸 × 가로 3칸, 3타는 앞 2칸 × 가로 1칸
PLAYER_ATTACK_WIDTH = (3, 3, 1)
# 판정 프레임 (0부터, 측면 8프레임 기준): 1타 ⑤ 내려벤 순간, 2타 ③ 아래에서 쳐올림, 3타 ⑤ 찌른 순간.
# 선딜: 1타 4/8 × 0.675 ≈ 0.34초, 2타 2/8 × 0.675 ≈ 0.17초, 3타 4/8 × 0.75 = 0.375초
PLAYER_ATTACK_HIT_FRAMES = (4, 2, 4)
PLAYER_ATTACK_DAMAGE = (10, 12, 20)  # [임시값] 타별 피해량
PLAYER_ATTACK_COOLDOWN = 1.0  # 초. 3타가 끝난 뒤 공격만 막는다 (이동·점프·패링은 가능)
# 공격 그림은 검과 찌르기가 몸 밖으로 나가므로 96×64 캔버스를 쓴다 (몸은 Idle 과 같은 32×48 크기, 가로 가운데).
PLAYER_ATTACK_SPRITE_WIDTH = 96
PLAYER_ATTACK_SPRITE_HEIGHT = 64
PLAYER_ATTACK_FOOT_MARGIN = 8  # 캔버스 맨 아래 줄과 발끝 사이의 빈 줄 수 (원본 픽셀)
# 칼은 몸 그림과 따로, 칼 그림 한 장을 위치·각도만 바꿔 겹쳐 그린다 (PRE-PRD 2.6 장비 분리, 무기 교체 가능).
# 타별·프레임별 (손 x, 손 y, 각도, 몸 뒤에 그리기). 손은 96×64 공격 캔버스의 픽셀(왼쪽 위 원점, y 아래로),
# 각도는 칼끝 방향(도, 오른쪽 0 / 위 90). 오른쪽을 볼 때 기준이며 왼쪽은 좌우 반전한다.
# 2026-11-17 PixelLab 측면 그림에서 export_to_game.py 가 뽑은 값 (assets/concepts/pixellab/player_import).
PLAYER_ATTACK_SWORD = (
    ((62, 37, 24, False), (61, 41, -22, False), (37, 27, 125, False), (39, 27, 127, False),
     (69, 46, -40, False), (69, 46, -33, False), (69, 46, -27, False), (67, 44, -30, False)),
    ((38, 41, -162, False), (39, 42, -164, False), (70, 38, -65, False), (54, 22, 110, True),
     (51, 16, 155, True), (51, 17, 155, True), (51, 19, 135, True), (51, 19, 135, True)),
    ((48, 40, 179, False), (40, 38, -180, False), (39, 38, 180, False), (41, 38, -179, False),
     (64, 36, 0, False), (64, 36, 0, False), (64, 36, 0, False), (65, 36, 0, False)),
)
# 정면(아래를 볼 때) 칼 위치표. 1·2·3타 모두 2026-11-17 PixelLab 그림(8프레임, export_to_game.py 가 뽑은 값.
# 2타 v9 와 3타 찌르기는 시작·끝 자세를 지정해 만듦). 다섯 번째 값은 칼 길이 비율:
# 3타는 칼이 보는 사람 쪽으로 기울어 짧아 보이게 그린다. 찌르는 6~8번째는 무기의 찌르기용 칼 그림
# (PLAYER_WEAPON_VIEW_ART)을 쓰고, 그 그림이 없는 무기는 이 표대로 옆모습 칼을 짧게 그린다. 후면은 보류 (사용자 결정).
PLAYER_ATTACK_SWORD_FRONT = (
    ((40, 37, 137, False), (45, 34, 126, False), (61, 32, 117, True), (66, 28, 113, False),
     (64, 38, -40, False), (50, 41, -146, False), (39, 43, -138, False), (38, 41, -135, False)),
    # 2타 측면 기준 8장 (2026-11-20 사용자: 쓸데없는 동작이 많음, 측면을 기준으로): 준비(원래 1·4) → 쳐올림(원래 5·6)
    # → 쳐든 채 자리 잡음 (원래 7·7·8·8, 칼을 세워 몸 앞에 = 사용자 C안). ~~PixelLab 반동(망토가 크게 휘날리며 몸이 틀어짐)~~ 은
    # 측면에 없는 동작이라 뺌 (2026-11-21 사용자 스크린샷).
    # 5~8 칼 반동 (2026-11-21 사용자: 측면 같은 검의 반동이 사라짐): 측면 2타처럼 손이 올라가며 칼이 뒤로 더 젖혀졌다(5·6) 조금 돌아와 멈춤(7·8).
    # 측면은 110° → 155° → 135°, 손 6 픽셀 위로. 정면은 손잡이가 얼굴을 가리지 않게 작게: 112° → 130° → 120°, 손 3 픽셀 위로.
    # (몸 그림은 그대로. export_to_game 은 같은 장을 두 번 써서 이 값을 못 만들어 여기서 직접 적음)
    ((40, 45, -129, False), (39, 44, -132, False), (58, 27, 62, False), (58, 24, 112, False),
     (58, 21, 130, False), (58, 21, 130, False), (58, 23, 120, False), (58, 23, 120, False)),
    ((39, 36, -129, False, 0.6), (38, 32, -52, False, 0.6), (38, 31, -55, False, 0.6), (39, 31, -59, False, 0.6),
     (40, 31, -61, False, 0.6), (48, 30, -90, False, 0.55), (48, 30, -90, False, 0.55), (48, 30, -90, False, 0.55)),
)
# 정면 타별 프레임 표와 그림 옮김 (같은 진행도에서 고른다). None = 측면과 같은 8프레임 같은 간격.
# 정면 1·2타는 크게 휘두르는 그림이 측면보다 늦게 나와(1타 6번째, 2타 5번째) 판정 시점에 그 그림이 시작되도록
# 준비 프레임을 빨리 넘긴다 (2026-11-17 사용자 지적: 정면 1타가 측면보다 느려 보임). 3타는 찌르는 6번째가 0.5 에.
PLAYER_ATTACK_FRAME_ENDS_FRONT = (
    # 타이밍 맞춤 (2026-11-20 사용자: 정면·측면·후면 공격 타이밍이 약간씩 안 맞음):
    # 1타 5번째(휘두르기 시작 잔상)가 0.4 부터 나와 측면·후면보다 약 0.07초 먼저 휘두르는 것처럼 보였다 → 0.44 부터 (벰 직전 잠깐)
    # 2타 6번째(머리 위 잔상)가 0.6 까지 남아 측면(0.5 에 잔상이 끝남)보다 약 0.07초 길었다 → 0.5 까지
    (0.1, 0.2, 0.3, 0.44, 0.5, 0.62, 0.81, 1.0),    # 1타: 들어 올림(빠르게) → 0.5 에 크게 내려벰
    # 2타: ~~칼 내림 4장(빠르게) → 0.25 쳐올림 → 어깨 위 → 반동 (10장)~~ 측면 기준 (같은 날 사용자: 쓸데없는 동작이 많음, 측면을 기준으로):
    # 측면처럼 8장 같은 간격 — 준비 2 → 쳐올림 잔상 2 (0.25~0.5, 측면·후면과 같은 때) → 반동 4
    (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0),
    # 3타: 칼 당김(길게) → 2~4번째는 거의 같은 자세라 빨리 넘김 → 찌르기 직전 → 0.5 에 두 손으로 찌름 → 멈춤
    # (2026-11-17 사용자 지적: 같은 간격이면 찌르기 직전에 약 0.22초 멈칫해 보임)
    (0.18, 0.25, 0.29, 0.33, 0.5, 0.7, 0.85, 1.0),
)
PLAYER_ATTACK_FRAME_SHIFTS_FRONT = (
    ((0, 0),) * 8,
    ((0, 0),) * 8,  # 2타 (측면 기준 8장, 2026-11-20)
    ((0, -6),) * 8,  # 3타: 발 아래로 길게 내민 칼이 잘리지 않게 시트에 6픽셀 올려 담은 것을 되돌림
)
# 후면(위를 볼 때) 칼 위치표 (2026-11-18): ChatGPT 8자세(assets/concepts/pixellab/player_import/attack_back_kit/)에서
# export_to_game.py 가 뽑은 값. 두 손이 몸 앞(보는 사람 반대쪽)이라 칼은 늘 몸 뒤에 그려 몸 밖으로 나온 부분만 보인다.
# 다섯째 값 0 = 칼이 몸에 완전히 가려지는 장 (그리지 않음: 서기, 1타 내려베는 잔상만 있는 장 등).
PLAYER_ATTACK_SWORD_BACK = (
    # 1타 (2026-11-18 사용자: PixelLab 후면은 허리·다리가 따로 놀고 어정쩡함): ChatGPT 가 정면 1타 8장을 "뒤에서 본 같은 순간"으로
    # 그린 그림(좌우로 뒤집어 씀). 왼쪽에 든 칼을 왼쪽 어깨 위로 → 5번째(판정)에 크게 내디디며 오른쪽 아래로 벰(초승달 잔상) → 낮게 마무리.
    # 좌우로 뒤집음 (같은 날 사용자: 칼을 꺼내 왼쪽으로 옮긴 뒤 왼쪽에서 오른쪽으로 베게, 바로 내려치지 않게)
    # 다시 (같은 날 사용자: 예전처럼 오른쪽에서 꺼낸 다음 왼쪽으로 옮겨 벰): 1·2 오른쪽 어깨에서 꺼내 듦 → 3·4 머리 위로 넘김
    # (PixelLab 사이 장) → 5 왼쪽 위 → 6 판정(잔상, 몸 뒤) → 7·8 오른쪽 아래 마무리
    ((55, 39, 42, True), (55, 33, 63, True), (54, 29, 79, True), (45, 29, 86, True),
     (38, 28, 111, True), (47, 27, -90, True, 0), (56, 43, -29, True), (54, 43, -29, True)),
    # 2·3타 (같은 날 사용자: 2·3타 진행): 1타와 같은 방법. ChatGPT 가 좌우 뒤집은 정면 8장을 뒤에서 본 모습으로 그림 → 8장 함께 화풍 입힘.
    # 2타: 오른쪽 아래로 늘어뜨림 → 5번째 쳐올리는 잔상(몸 뒤) → 왼쪽 어깨 위. 3타: 오른쪽 허리로 당김 → 6번째 찌른 칼날이 후드 위로 곧게.
    # 2타 3차 (2026-11-20 사용자: 측면·정면과 일관성): 정면 8장과 장마다 같은 그림 (발을 디딘 채 쳐올려 왼쪽 어깨에서 칼을 왼쪽으로)
    # 5 쳐올림(칼이 보임) → 6 칼을 쳐든 채 머리 위 잔상 (정면과 같은 순서, 같은 날 사용자 지적) → 7·8 멈춤
    # ~~(53, 42, -49) … (46, 17, -136)~~ 2타 4차 (같은 날 사용자: 2타 후면 동작 제대로): 몸이 거의 안 움직이고 쳐올린 칼이 오른쪽 아래로
    # 처졌었음 → PixelLab 시작(칼을 오른쪽 아래로)·끝(왼쪽 어깨 위로 쳐듦, 정면 끝 자세를 뒤에서 본 모습) + 사이 동작
    # (attack_back2_pl/build_back2_sheet.py). 1~4 오른쪽 아래 준비 → 5 등 뒤를 가로질러 왼쪽 위로 쳐올림(잔상) → 6 머리 위(잔상)
    # → 7·8 왼쪽 어깨 위로 쳐든 채 칼날이 후드 위로 (몸 앞).
    # 5차 (같은 날 사용자: 측면보다 동작·생동감·망토 움직임이 부실): 같은 시작·끝 자세로 16장을 더 크게 (깊게 웅크림 → 크게 내딛으며
    # 비틀어 쳐올림(PixelLab 큰 잔상) → 망토가 크게 날렸다 자리 잡음) 중 8장.
    # 측면 기준 8장 (2026-11-21 사용자: 후면만 타이밍이 다름): 준비 2 (웅크려 당김) → 쳐올림 2 (잔상) → 쳐든 채 망토가 자리 잡음 4
    # 5~8 칼 반동 (2026-11-21 사용자: 측면 같은 검의 반동): 정면과 같이 손이 올라가며 칼이 뒤(오른쪽 어깨 쪽)로 더 젖혀졌다 조금 돌아옴. 70° → 50° → 60°.
    ((61, 50, -37, True), (63, 44, -47, True), (33, 25, 118, True), (37, 20, 70, True),
     (37, 17, 50, True), (37, 17, 50, True), (37, 19, 60, True), (37, 19, 60, True)),
    # 3타 3차 (2026-11-20 사용자: 측면·정면 찌르기와 일관성): 정면 8장과 장마다 같은 그림 (똑바로 서서 오른쪽 허리로 당김 → 발 모으고 찌름)
    # ~~(49, 33, -51) … (47, 24, 90)~~ 3타 4차 (같은 날 사용자: 2타처럼 3타도): PixelLab 시작(2타 끝 자세)·끝(`Attack3_Thrust_Short` 뒷모습)
    # + 사이 동작 (attack_back3_pl/build_back3_sheet.py). 1~5 오른쪽 허리로 당겨 살짝 웅크림 → 6~8 곧게 찔러 칼끝만 후드 위로.
    # ~~(61, 36, 34) … (47, 27, 90)~~ 3타 5차 (2026-11-21 사용자: 측면·정면에 비해 동작이 없고 찌르는 느낌이 약함): PixelLab 새 핵심 자세
    # (깊게 웅크려 오른쪽 허리로 당김 / 한 발 내디뎌 곧게 찌름) + 사이 동작. 1~4 왼쪽 어깨에서 칼을 내려 오른쪽 허리로 당기며 웅크림 →
    # 5 한껏 웅크려 버팀 → 6~8 내디디며 찔러 칼날이 후드 위로, 망토가 양옆으로 퍼짐.
    ((59, 30, 80, True), (65, 41, 50, True), (63, 42, 32, True), (63, 42, 32, True),
     (65, 44, 10, True), (48, 21, 90, True), (48, 21, 90, True), (48, 21, 90, True)),
)
# 후면 타별 프레임 표 (None = 같은 간격).
# 1타는 정면 1타와 같은 표 (2026-11-18): 6번째 잔상 장이 0.5 에 시작 (머리 위로 넘기는 장이 늘어 판정 장이 6번째).
PLAYER_ATTACK_FRAME_ENDS_BACK = (
    (0.1, 0.2, 0.3, 0.4, 0.5, 0.62, 0.81, 1.0),
    # 2·3타도 정면과 같은 장 순서라 정면 표를 그대로 (2타 0.25 에 쳐올림, 3타 0.5 에 찌름)
    # 2타 6번째(머리 위 잔상)는 정면처럼 0.5 까지 (2026-11-20 타이밍 맞춤). 1타 5번째는 잔상 없는 들어 올림이라 그대로.
    (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0),  # 2타: 측면·정면처럼 8장 같은 간격 (2026-11-21 사용자: 후면만 타이밍이 다름)
    (0.18, 0.25, 0.29, 0.33, 0.5, 0.7, 0.85, 1.0),
)
# 후면 그림 옮김 (원본 픽셀, (오른쪽 +, 위쪽 +)). 흔들림 잡기 (2026-11-19 사용자: 픽셀을 잘못 그려 생기는 흔들림):
# 장마다 따로 그린 그림이라 발이 바닥 줄(55)에서 1~4 픽셀 뜨거나 묻히고, 몸이 그대로인 장끼리도 후드 가운데가 1~1.5 픽셀
# 좌우로 흔들렸다. 발을 바닥 줄에 붙이고, 같은 자세가 이어지는 장은 후드 가운데를 한 자리에 둔다 (그림은 그대로, 장 전체만 옮김).
PLAYER_ATTACK_FRAME_SHIFTS_BACK = (
    # 1타: 1~5 들어 올림 (후드 48), 7·8 낮은 마무리 (후드 50)
    ((0, 0), (0, 0), (-1, 0), (0, 0), (1, 0), (0, 0), (-1, 0), (1, 0)),
    # 2타: ~~3차 그림 다리 맞춤 (0, -1)…(-1, 0)~~ 4차(PixelLab, 같은 날)는 같은 발 자리라 옮기지 않음
    ((0, 0),) * 8,  # 측면 기준 8장 (2026-11-21)
    # 3타: ~~3차 그림 4·6·8번 발 1 픽셀~~ 4차(PixelLab, 같은 날)는 같은 발 자리라 옮기지 않음
    ((0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)),
)
# 두 손 잡기: 게임은 몸 → 칼 → 손 레이어(sword_attack/<방향>_N_hand.png) 순서로 그려 손이 칼을 쥔 모습이 된다.
# 칼이 몸 뒤인 프레임(네 번째 값 True)은 칼 → 몸 순서로 그린다 (2타에서 칼을 머리 뒤로 넘길 때).
# 칼 그림: assets/images/player/weapons/<무기>.png 한 장. 칼끝이 오른쪽(0도)을 향하고,
# 손(손잡이를 쥔 곳)이 그림 한가운데에 있다 → 그림 중심을 손에 두고 돌리면 된다.
PLAYER_SWORD_SPRITE_WIDTH = 56
PLAYER_SWORD_SPRITE_HEIGHT = 10
PLAYER_WEAPON = "old_sword"  # 시작 장비: 낡은 검 (2026-12-03 부터 인벤토리에서 바꿔 낌, SWORD_TYPES)

# ----- 검 속성 입히기 (2026-11-20 사용자 결정) -----
# 1·2·3 으로 속성을 고르고 E 로 입힌다. 두 손으로 검을 세우면 이펙트가 검날 아래에서 위로 차오르고, 다 차면 검에 남는다.
# 같은 속성으로 다시 E 를 누르면 풀린다. 지금은 그림만 (피해·추가 효과는 마법석 기획이 정해지면).
SWORD_ELEMENTS = ("fire", "lightning", "dark")
SWORD_ELEMENT_NAMES = {"fire": "불", "lightning": "전기", "dark": "어둠", "dark_flame": "다크플레임",
                       "dark_lightning": "검은 번개", "plasma": "플라즈마"}
SWORD_ELEMENT_COLORS = {"fire": (255, 140, 50), "lightning": (120, 200, 255), "dark": (170, 110, 220),
                        "dark_flame": (190, 120, 255), "dark_lightning": (176, 120, 255), "plasma": (255, 120, 210)}
# 마법 섞기 (2026-12-04 사용자 결정): 1·2·3 으로 고르지 않고, 룬 칸에 끼운 마법 룬들로 E 가 입히는 마법이 정해진다.
# 마법 룬 하나면 그 속성, 아래 짝이면 섞인 마법. 짝이 정해지지 않은 마법 룬끼리는 함께 끼울 수 없다 (사용자 결정).
RUNE_COMBOS = {frozenset(("fire", "dark")): "dark_flame",  # 불 + 어둠 = 다크플레임 (꺼지지 않는 검은 불)
               frozenset(("lightning", "dark")): "dark_lightning",  # 전기 + 어둠 = 검은 번개 (체력 흡수, 2026-12-04)
               frozenset(("fire", "lightning")): "plasma"}  # 불 + 전기 = 플라즈마 (찌릿찌릿 도트 → 납도하면 큰 번개, 2026-12-04)
MAGIC_PARTS = {"dark_flame": ("fire", "dark"), "dark_lightning": ("lightning", "dark"), "plasma": ("fire", "lightning")}  # 섞인 마법 → 재료 룬 (재료 룬을 빼면 검에서도 풀림)
# 인벤토리 (2026-12-03 사용자 요청: Tab 으로 열고, 마법은 룬으로 검에 장착. 룬 칸 3, 열려 있어도 게임은 계속, 마우스로 옮김)
# 칸 차지 (같은 날 사용자 요청: 타르코프처럼 아이템마다 차지하는 칸이 다름, 돌리기 없음): 가방은 10×6 칸,
# 룬은 2×2, 검은 1×4 (가로 × 세로). 아이템은 붙은 칸을 모두 차지하고, 다른 아이템과 겹치게 놓을 수 없다.
INVENTORY_BAG_COLS = 10
INVENTORY_BAG_ROWS = 6
INVENTORY_RUNE_SLOTS = 3
INVENTORY_ITEM_SIZE = {"rune": (2, 2), "sword": (1, 4), "potion": (1, 2)}  # (가로 칸, 세로 칸)
INVENTORY_START_RUNES = ("fire", "dark")  # 처음에 룬 칸 1·2 에 끼워 둠 (불 + 어둠 = 다크플레임, 2026-12-04)
INVENTORY_START_SWORDS = ("steel_sword", "rift_sword")  # 처음에 가방에 넣어 둠 (장착은 PLAYER_WEAPON)
# 회복 포션 (2026-12-04 사용자 결정): 인벤에서 오른쪽 클릭으로 마심, 1×2 칸에 같은 포션 5개까지 쌓임, 마시는 동작 0.5초
# (그동안 멈춰 섬, 맞으면 끊기고 포션은 그대로). 다 마신 순간 효과: heal 을 over 초에 걸쳐 (0 이면 즉시).
POTIONS = {
    "potion_small": {"name": "작은 회복 포션", "heal": 10, "over": 0.0,
                     "desc": ("붉은 약초를 달인 작은 병.", "마시면 체력 10 을 바로 회복.")},
    "potion_large": {"name": "재생 포션", "heal": 50, "over": 10.0,
                     "desc": ("푸른 이끼 진액이 든 둥근 병.", "마시면 10 초에 걸쳐 체력 50 을 천천히 회복.")},
    # 방벽 포션 (같은 날 사용자 결정): 마시면 몸 둘레에 둥근 방벽이 생겨 어떤 공격이든 한 번 막아 줌 (깨질 때까지 남음)
    "potion_barrier": {"name": "방벽 포션", "heal": 0, "over": 0.0, "barrier": True,
                       "desc": ("수정 병 안에서 옅은 빛이 일렁인다.", "마시면 둥근 방벽이 생겨 어떤 공격이든 한 번 막아 준다.")},
}
BARRIER_GRACE = 0.4  # 방벽이 깨진 뒤 이 시간 동안은 같은 공격의 나머지(여러 칸·여러 프레임)도 막음 (초)
BARRIER_RADIUS = (20, 28)  # 방벽 가로·세로 반지름 (원본 픽셀). 머리까지 감싸게
BARRIER_CENTER_Y = 24  # 방벽 가운데 높이 (발 밑에서 원본 픽셀)
BARRIER_POP_TIME = 0.25  # 생길 때 부풀어 오르는 시간 (초)
BARRIER_SHARD_COUNT = 26  # 깨질 때 튀는 조각 수
BARRIER_BREAK_SHAKE = {"amplitude": 4, "duration": 0.15, "frequency": 30}  # 깨질 때 짧은 화면 흔들림
BARRIER_COLORS = {"rim": (190, 245, 255), "rim_dim": (110, 200, 240), "spark": (250, 255, 255)}
POTION_STACK = 5  # 한 칸에 쌓이는 수
# 상자 (2026-12-04 사용자 결정): 옆에 서서 G 로 엶, 나무·철 2종, 내용물은 무작위로 튀어나와 가방에 자동으로 들어감.
# 맵 글자 w = 나무 상자, x = 철 상자 (지나갈 수 없음). 표: (가중치, 종류, 이름(없으면 무작위), 개수 최소, 최대)
CHEST_LOOT = {
    "wood": {"rolls": (1, 3), "guaranteed": None,
             "table": [(6, "potion", "potion_small", 1, 2), (2, "potion", "potion_large", 1, 1),
                       (1, "potion", "potion_barrier", 1, 1)]},
    "iron": {"rolls": (1, 2), "guaranteed": [(4, "rune", None, 1, 1), (1, "sword", None, 1, 1)],  # 룬·검 하나는 꼭
             "table": [(3, "potion", "potion_small", 1, 3), (2, "potion", "potion_large", 1, 1),
                       (2, "potion", "potion_barrier", 1, 1)]},
}
CHEST_SWORDS = ("steel_sword", "rift_sword")  # 철 상자에서 나올 수 있는 검
CHEST_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "chests"
CHEST_OPEN_TIME = 0.25  # 뚜껑이 열리며 덜컹하는 시간 (초)
CHEST_LOOT_DELAY = 0.12  # 열린 뒤 아이템이 튀어나오는 간격 (초, 여러 개면 차례로)
CHEST_LOOT_RISE = 0.45  # 아이템이 상자에서 튀어 올라 머무는 시간 (초)
CHEST_LOOT_FLY = 0.35  # 그다음 주인공에게 날아가 가방에 들어가는 시간 (초)
CHEST_LABEL_TIME = 1.8  # 위에 뜨는 아이템 이름이 보이는 시간 (초)
POTION_DRINK_TIME = 0.5  # 마시는 동작 (초)
INVENTORY_START_POTIONS = (("potion_small", 5), ("potion_large", 2), ("potion_barrier", 2))  # 처음에 가방에 (종류, 개수)
POTION_HAND = {  # 마시는 동안 손에 든 병: 원본 픽셀 (몸 그림 왼쪽 위 기준) 손 자리 → 입 자리, 측면은 오른쪽을 볼 때
    "front": ((20, 31), (16, 20)), "side": ((22, 30), (23, 20)), "back": ((22, 30), (21, 12))}
ITEM_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "items"
POTION_HAND_SIZE = {"potion_small": (5, 9), "potion_large": (7, 10), "potion_barrier": (5, 10)}  # 손에 든 병 그림 (원본 픽셀, 목이 위)
POTION_REGEN_COLORS = ((214, 255, 200), (120, 230, 120), (60, 150, 80))  # 회복 빛 알갱이: 밝음 → 식음
POTION_REGEN_SPARK_RATE = 22.0  # 천천히 회복하는 동안 몸에서 피어오르는 초록 빛 알갱이 (초당)
HEAL_POPUP_MERGE = 1.0  # 이 시간 안에 잇달아 찬 체력은 한 숫자로 (천천히 회복이면 1초마다 +5)
INVENTORY_START_BAG_RUNES = ("lightning", "vitality", "might", "guard")  # 처음에 가방에 (능력 룬 2026-12-04)
INVENTORY_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "inventory"
INVENTORY_WINDOW_SIZE = (760, 500)  # 화면 픽셀 (window.png 크기, 틀을 9 조각으로 늘려 만듦)
INVENTORY_WINDOW_TOP = 70  # 화면 위에서 창 위까지 (왼쪽 위 HUD 를 가리지 않게)
# 창 안 배치: 창 왼쪽 위를 원점으로 (오른쪽, 아래로) 픽셀. 칸 크기는 그림 크기와 같음
INVENTORY_LAYOUT = {
    "title_y": 30,
    "weapon": (62, 80), "weapon_size": (68, 188),
    "sockets": (158, 80), "socket_size": 61, "socket_pitch": 66, "magic_label": (140, 296),
    # 가방: 칸 사이 틈 없이 붙은 격자 (2026-12-04 사용자: 타르코프처럼). bag 은 첫 칸 안쪽 왼쪽 위,
    # 칸 하나 = 줄 1 + 안 slot_size, 둘레 청동 테 grid_border (bag_grid.png 는 bag 에서 줄 1 + 테만큼 바깥에 놓임)
    "bag": (242, 80), "slot_size": 45, "slot_pitch": 46, "grid_border": 3,
    "desc": (62, 372),
}
INVENTORY_SWORD_SCALE = 4  # 무기 칸·가방에 세워 그리는 칼 배율
INVENTORY_SWORD_IMAGE = (56, 10, 7)  # 칼 그림 너비·높이, 그림 가운데에서 칼 가운데까지 (칼은 18~52)
# 검 종류 (같은 날 사용자 결정: 외형 + 피해량, 3종. 공격 동작·속도는 같음). damage 는 평타 피해 배율 [임시값]
SWORD_TYPES = {
    "old_sword": {"name": "낡은 검", "damage": 1.0, "desc": ("녹이 슨 오래된 검.", "손에 익어 다루기 쉽다.")},
    "steel_sword": {"name": "강철 장검", "damage": 1.25, "desc": ("잘 벼린 강철 칼날.", "평타 피해 1.25 배.")},
    "rift_sword": {"name": "균열 검", "damage": 1.5,
                   "desc": ("미궁의 검은 돌을 깎은 검. 균열이 호박색으로 빛난다.", "평타 피해 1.5 배.")},
}
INVENTORY_COLORS = {"title": (236, 206, 150), "label": (196, 168, 120), "text": (214, 206, 192), "dim": (130, 124, 116),
                    "key_on": (246, 214, 120), "select": (240, 200, 96), "line": (96, 74, 50), "shadow": (16, 12, 10),
                    "item_edge": (120, 96, 66), "item_bg": (40, 36, 38)}
INVENTORY_DROP_ALPHA = 0.35  # 끄는 동안 놓을 자리 표시 (초록 = 놓을 수 있음, 빨강 = 없음)
RUNE_DESCRIPTIONS = {  # 룬에 마우스를 올리면 보이는 설명
    "fire": ("검에 불을 입힌다.", "맞은 적에 불이 붙어 서서히 타들어 간다. 많이 때릴수록 오래 탄다."),
    "lightning": ("검에 번개를 입힌다.", "때릴수록 적에게 전기가 쌓이고, E 로 번개를 끄면 쌓인 만큼 감전된다."),
    "dark": ("검에 어둠을 입힌다.", "3타까지 다 때리면 그림자 분신이 남아 평타를 함께 친다."),
    "vitality": ("새긴 쇠판. 끼워 두는 동안 몸이 단단해진다.", "최대 체력 50% 증가."),
    "might": ("새긴 쇠판. 끼워 두는 동안 칼끝에 힘이 실린다.", "평타 피해 1.5 배."),
    "guard": ("새긴 쇠판. 끼워 두는 동안 받아치는 손이 무거워진다.", "패링·퍼펙트 회피로 몬스터에게 쌓는 패링 게이지 1.5 배."),
}
# 능력 룬 (2026-12-04 사용자 결정): 마법 룬과 같은 룬 칸 3개에 끼우고, 끼워 둔 동안 늘 효과 (E 로 입히지 않음).
# 같은 룬을 여러 개 끼워도 겹치지 않음 (사용자 결정). 그림은 마법 룬(빛나는 돌판)과 달리 빛나지 않는 새긴 쇠판.
STAT_RUNES = {
    "vitality": {"name": "체력의 룬", "scale": 1.5},  # 최대 체력 × (체력은 비율 유지)
    "might": {"name": "공격의 룬", "scale": 1.5},  # 평타 피해 ×
    "guard": {"name": "패링의 룬", "scale": 1.5},  # 패링·퍼펙트 회피로 몬스터에게 쌓는 패링 게이지 ×
}
RUNE_KINDS = SWORD_ELEMENTS + tuple(STAT_RUNES)
STAT_RUNE_COLOR = (214, 196, 160)  # 능력 룬 이름 글자 (쇠·양피지 색)
# 더 역동적으로 (2026-11-20 사용자: 원소 부여가 심심함, 마지막에 칼을 한번 촥 휘두르게):
# 칼을 세움 → 이펙트가 빠르게 차오름 → 다 차는 순간 속성 폭발(game/player/enchant_fx.py) + 화면 흔들림 → 잠깐 멈춤
# → ~~1타 베기 동작으로 휘두름~~ 칼을 한번 털어 내림 (같은 날 사용자: 1타 재탕은 베는 느낌, 털어내는 느낌을 원함),
#   털어낼 때 칼날의 속성이 털어낸 쪽으로 흩뿌려짐. 피해 없음.
PLAYER_ENCHANT_DURATION = 2.2  # [임시값] 초. 입히는 동작 전체 (그동안 이동하지 않음). 힘 풀기를 넣어 1.5 → 1.8, 등에 꽂기 1.8 → 2.2
PLAYER_ENCHANT_RISE = (0.0818, 0.3068)  # [임시값] 동작 진행도 중 이펙트가 손잡이에서 칼끝까지 차오르는 구간 (0.18~0.675초)
PLAYER_ENCHANT_SHAKE = {"amplitude": 3, "duration": 0.18, "frequency": 24}  # 다 차는 순간 화면 흔들림
# 입히는 자세: 새 그림이 없는 방향은 패링 막기 자세(패링 그림 3번째 장)를 임시로 쓴다.
PLAYER_ENCHANT_POSE_FRAME = 2
# 입히는 자세 그림 (2026-11-20, PixelLab: 두 손으로 칼을 곧게 세움, player/enchant/<방향>.png·_hand.png, 96×64 × 6장).
# 장: 손을 꺼냄 → 칼을 허리 앞에 → 비스듬히 들어 올림 → 곧게 세움(이펙트가 차오르는 동안)
#     → 확 털어 내림(잔상) → 내려온 장 → 털어낸 끝 자세 (칼을 몸 옆 아래로) → 힘 풀기 4장
#     → 등에 다시 꽂기 5장 (같은 날 사용자 승인: 칼을 오른쪽 어깨 위로 넘겨 등에, 마지막 2장은 등 칼).
# 칼 위치표는 export_to_game.py 가 뽑은 값 (손 x, 손 y, 각도, 몸 뒤[, 칼 길이 비율 0 = 안 그림]).
# 털어 내리는 잔상 장은 큰 잔상에 칼이 가려 어림이 틀려(칼이 가로·위로 그려짐, 사용자 지적) PixelLab 그림대로 직접 적음.
PLAYER_ENCHANT_SWORD = {
    "side": ((63, 40, 0, False, 0), (48, 43, 0, False), (54, 39, 53, False), (57, 35, 90, False), (57, 40, -70, False),
             (56, 41, -45, False), (56, 41, -45, False), (55, 40, -45, False), (54, 40, -45, False), (54, 40, -45, False),
             (54, 40, -45, False), (56, 30, 68, False), (44, 26, 117, True), (42, 28, 137, True), (63, 40, 0, False, 0),
             (63, 40, 0, False, 0)),
    # 정면: 칼을 꺼내 왼쪽 위로 비스듬히 → 더 세움 → 얼굴 앞에 곧게 → 왼쪽 아래로 털어 내림 → 힘 풀기
    "front": ((44, 42, 144, False), (44, 42, 144, False), (45, 38, 118, False), (48, 35, 90, False), (38, 40, -135, False),
              (35, 41, -140, False), (34, 41, -135, False), (35, 41, -135, False), (36, 41, -133, False),
              (36, 41, -132, False), (36, 41, -132, False), (34, 38, -160, False), (35, 31, 108, False),
              (36, 28, 150, True), (63, 40, 0, False, 0), (63, 40, 0, False, 0)),
    # 후면: 칼이 몸 앞(보는 사람 반대쪽)이라 몸 뒤에 그려 가려지고 칼끝만 후드 위로, 털어 내리면 오른쪽 옆으로 나옴
    "back": ((48, 33, 90, True, 0), (53, 33, 120, True), (47, 31, 90, True), (48, 30, 90, True), (58, 38, -60, False),
             (62, 41, -46, False), (62, 41, -46, False), (61, 41, -46, False), (59, 42, -46, False), (58, 42, -51, False),
             (58, 42, -53, False), (56, 36, 20, False), (56, 31, 69, False), (54, 27, 90, True), (63, 40, 0, False, 0),
             (63, 40, 0, False, 0)),
}
# 장이 끝나는 진행도: 곧게 세운 장이 차오르는 구간(PLAYER_ENCHANT_RISE)을 덮게
# 털어낸 뒤 힘 풀기 4장 (같은 날 사용자: 털고 난 뒤 힘을 살짝 푸는 동작, 자연스럽게). 초로는 들어 올림 0.06씩, 털어 내림 0.93초,
# 끝 자세 1.25초까지, 힘 풀기 장마다 약 0.13초, 등에 꽂기 장마다 0.08초 (1.8 ~ 2.2초).
PLAYER_ENCHANT_FRAME_ENDS = (0.027, 0.055, 0.082, 0.423, 0.457, 0.497, 0.568, 0.627, 0.686, 0.745, 0.818,
                             0.855, 0.891, 0.927, 0.964, 1.0)
PLAYER_ENCHANT_SHEATHED_FROM = 14  # 이 장부터 칼은 등에 꽂혀 있음 (손의 칼 대신 등 칼을 그림)
# 끊기 (같은 날 사용자 승인): 속성이 입혀진 뒤(털어내기·힘 풀기·꽂기는 보여 주기용) 이동·공격·회피·패링·점프를 누르면
# 바로 끊고 그 행동을 한다. 입히기 전(차오르는 중)에는 끊을 수 없다.
PLAYER_ENCHANT_FLICK_FRAME = 4  # 털어 내리는 장 (이 장에 들어서는 순간 속성이 흩뿌려짐)
# 이펙트 시트 (assets/concepts/pixellab/sword_enchant/, 불은 build_fire_flame.py 로 직접 그린 입자 불꽃): 칼 그림과 같은 방향(칼끝 오른쪽)으로
# 프레임마다 가로로 이어 붙임. 손(칼 그림 한가운데)이 프레임 한가운데. 칼과 같은 손 위치·각도로 돌려 겹쳐 그린다.
SWORD_EFFECT_DIR = PROJECT_ROOT / "assets" / "images" / "effects" / "sword_enchant"
SWORD_EFFECT_FRAME_SIZE = (80, 24)
SWORD_EFFECT_FRAMES = 24
SWORD_EFFECT_FPS = 12
# 점화 시트 (<속성>_ignite.png): E 로 입힐 때 차오르는 정도(0~1)에 맞춰 고르는 장들. 손잡이에서 불이 붙어 칼끝까지 타오르며 번짐.
# (2026-11-20 사용자: 잘라 보여 주던 방식은 레이저처럼 올라가 불타오르는 느낌이 없었음)
SWORD_EFFECT_IGNITE_FRAMES = 12
# 시트 대신 게임이 도는 동안 계산해 만드는 속성 (game/player/sword_lightning.py). 2026-11-20 사용자: 미리 그린 번개는 일정해 보임.
SWORD_PROCEDURAL_ELEMENTS = ("lightning", "dark", "dark_lightning", "plasma")  # 어둠: 블랙홀처럼 빨아들임 (sword_dark.py)
# 불 능력 (2026-11-20 사용자 결정, game/combat/burn.py): 불 속성 칼로 맞으면 불이 붙어 체력이 서서히 깎인다.
# 많이 때릴수록 오래 타고, 회피(대쉬)할 수 있는 캐릭터는 회피하면 꺼진다. 수치는 [임시값].
BURN_ELEMENT = "fire"
BURN_SECONDS_PER_HIT = 2.0  # 한 대 맞을 때마다 늘어나는 타는 시간
BURN_MAX_SECONDS = 10.0  # 최대 타는 시간
BURN_DAMAGE_PER_SECOND = 4  # 3 → 4 (2026-11-20 사용자: 불이 셋 중 가장 약해서)
BURN_TICK = 1.0  # 이 간격(초)마다 피해를 나눠 줌 (피해 숫자도 이때 뜸)
# 불꽃 그림 (2026-11-20 사용자: 불타는 느낌이 없음 → 불꽃 혀 시트를 몸 여러 자리에, concepts/pixellab/burn/build_burn_flame.py)
# 불꽃 모양 3종 (같은 날 사용자: 크기·모양이 다 같아 부자연스러움): 가늘고 높은 혀 / 넓은 불 / 작게 날름거리는 불
# 크기 4단계를 따로 그린 시트 (같은 날 사용자: 진짜 불 같은 픽셀 불, 2% 부족 → 늘리거나 줄이지 않아 점 크기가 캐릭터와 같게).
# 크기 이름 → (기준 대비 배율, 한 장 가로, 세로, 아래에서 불이 붙은 줄까지). build_burn_flame.py SIZES 와 같게.
BURN_FLAME_SIZES = {"s": (0.45, 12, 18, 2), "m": (0.65, 16, 26, 3), "l": (0.9, 22, 36, 4), "xl": (1.2, 30, 48, 5)}
BURN_FLAME_SHEETS = {(name, size): str(PROJECT_ROOT / "assets" / "images" / "effects" / "burn" / f"flame_{name}_{size}.png")
                     for name in ("tall", "wide", "lick") for size in BURN_FLAME_SIZES}
BURN_FLAME_MIN_SCALE = 0.3  # 이보다 작으면 (피어나는 첫 순간·사그라드는 끝) 그리지 않음
BURN_FLAME_FRAMES = 16
BURN_FULL_SECONDS = 10.0  # 이만큼 남았으면 불이 가장 세게. 남은 시간에 비례 (같은 날 사용자: 많이 때릴수록 더)
BURN_MIN_INTENSITY = 0.15  # 막 붙었을 때 가장 약한 세기
# 불타는 곳 (같은 날 사용자: 이펙트 떡칠은 싫지만 이글거림은 약해지면 안 됨): 몸 전체가 아니라 몇 군데에 모여 세게 탐
BURN_HOTSPOT_HEIGHT = 20  # 몸 세로 이만큼마다 불타는 곳 하나 (최소 3, 골렘 4). 한 대만 맞아도 몸 전체 (같은 날 사용자)
BURN_HOTSPOT_BLOOM = 0.35  # 새 불타는 곳이 피어나는 시간 (초)
BURN_HOTSPOT_WANDER = 40.0  # 불타는 곳이 몸 위를 떠도는 정도 (순간이동하지 않음)
BURN_CORE_SIZE = 1.0  # 불타는 곳의 꺼지지 않는 중심 불길 크기 (시트 배율)
BURN_GROW_MIN = 0.5  # 세기에 따른 불길 크기 배율 (한 대: 온몸에 작게)
BURN_GROW_MAX = 1.4  # (가득)
BURN_HOTSPOT_SPREAD = (4.5, 6.0)  # 불타는 곳 둘레로 불꽃이 퍼지는 정도 (가로, 세로 원본 픽셀)
BURN_TONGUE_RATE = 16.0  # 가득일 때 불타는 곳 하나당 초당 피어나는 작은 불꽃 수
BURN_SPARK_RATE = 12.0  # 가장 셀 때 초당 불티 수
BURN_SPARK_COLORS = ((255, 240, 170), (255, 196, 70), (255, 130, 40), (200, 60, 30))
BURN_SMOKE_RATE = 2.5  # 탈 때 초당 연기 덩어리 수 (옅게)
BURN_SMOKE_ALPHA = 0.32
# 식을 때 (같은 날 사용자: 불이 식을 때 연기): 꺼지기 전 이 시간 동안 불꽃이 작아지고 연기가 짙어지며, 꺼지는 순간 연기가 뭉게뭉게
BURN_SMOLDER_TIME = 1.0
BURN_SMOLDER_SMOKE = 3.0  # 식는 동안 연기가 늘어나는 배수 (+)
BURN_PUFF_COUNT = 5  # 꺼질 때 불타던 곳 하나당 연기 덩어리 수
# 식을 때 김 (같은 날 사용자: 만화처럼 흰 연기 → 너무 불투명하고 부자연스러움, 증기 느낌): 뒤가 비치는 흰 김.
# 쌓인 김 짙기 → 불투명도 (이 값 이상이면 그 불투명도), 단계를 끊어 픽셀풍
BURN_STEAM_STEPS = ((0.1, 0.22), (0.3, 0.36), (0.6, 0.5), (1.0, 0.62))
BURN_PUFF_SIZE = (3.5, 5.5)  # 처음 반지름 (원본 픽셀)
BURN_PUFF_LIFE = (0.9, 1.4)  # 초
BURN_PUFF_RISE = (45, 70)  # 처음 솟는 빠르기 (원본 픽셀/초)
BURN_PUFF_DRAG = 0.97  # 1/60초마다 빠르기가 이만큼 줄어듦 (확 솟았다가 머리 위에서 느려짐)
BURN_PUFF_STAGGER = 0.06  # 꺼질 때 덩어리가 차례로 나타나는 간격 (초)
# 불이 붙는 몸 크기 (가로, 세로 원본 픽셀, 발 밑 가운데 기준). 이 안에서 불꽃이 피었다 사그라든다.
BURN_BODY_GOLEM = (30, 74)
BURN_BODY_DUMMY = (16, 48)
BURN_BODY_PLAYER = (16, 38)
COLOR_BURN_TEXT = (255, 150, 60)  # 불 피해 숫자
# 다크플레임 (2026-12-04 사용자 결정, 수치는 임시값): 불보다 훨씬 약하게(초당 4 의 절반) 시작하지만 맞을 때마다
# 피해가 세지고 타는 시간이 늘어남 (상한 없음, 사용자 결정). 회피로 꺼지지 않음. 그림은 불 그림의 색을 뒤집은 검은 불.
DARK_FLAME_ELEMENT = "dark_flame"
DARK_FLAME_DPS_START = 2  # 처음 초당 피해
DARK_FLAME_DPS_PER_HIT = 1  # 한 대 더 맞을 때마다 초당 피해 +
DARK_FLAME_SECONDS_PER_HIT = 2.0  # 한 대 맞을 때마다 늘어나는 타는 시간
COLOR_DARK_FLAME_TEXT = (196, 132, 255)  # 다크플레임 피해 숫자
DARK_FLAME_SPARK_COLORS = ((232, 206, 255), (182, 112, 250), (120, 50, 190), (56, 18, 84))
BURN_FLAME_SHEETS_DARK = {
    (name, size): str(PROJECT_ROOT / "assets" / "images" / "effects" / "burn" / f"dark_flame_{name}_{size}.png")
    for name in ("tall", "wide", "lick") for size in BURN_FLAME_SIZES}
# 전기 능력 (2026-11-20 사용자 결정, game/combat/charge.py): 전기를 입힌 검으로 때리면 상대에게 파란 게이지가 차고,
# E 로 검의 번개를 끄면(속성이 풀림) 쌓인 게이지만큼 감전 (피해 + 그동안 멈춤, 하던 공격 예고도 끊김). 수치는 [임시값].
CHARGE_ELEMENT = "lightning"
# 검은 번개 (2026-12-04 사용자 결정: 전기 + 어둠, 상대 체력 흡수. 수치는 임시값): 전기처럼 때릴수록 게이지가 차고 E 로 끄면 방전하지만
# 방전 피해는 전기의 절반, 대신 그 피해의 절반만큼 주인공 체력이 회복됨. 이펙트는 검은 번개 (검은 심 + 보라 번짐).
DRAIN_ELEMENT = "dark_lightning"
CHARGE_ELEMENTS = (CHARGE_ELEMENT, DRAIN_ELEMENT)  # 게이지를 채우고 E 로 끄면 방전하는 마법 (평타 절반도 같음)
DRAIN_SHOCK_SCALE = 0.4  # 방전 피해 배율 (전기 대비). 0.5 → 0.4 (2026-12-04 사용자: 20% 줄임)
DRAIN_HEAL_RATIO = 0.25  # 준 방전 피해 중 회복하는 몫. 0.5 → 0.25 (2026-12-04 사용자: 흡혈량 절반)
DARK_SHOCK_CORE = (22, 8, 34)  # 검은 번개 심
DARK_SHOCK_COOL = (96, 44, 150)  # 끝무렵 식은 심
COLOR_DRAIN_SHOCK_TEXT = (180, 120, 250)  # 검은 번개 감전 피해 숫자
COLOR_DRAIN_BAR = (150, 80, 235)  # 검은 번개 게이지 막대
COLOR_HEAL_TEXT = (120, 236, 140)  # 회복 숫자
# 플라즈마 (2026-12-04 사용자 결정: 불 + 전기. 수치는 [제안] 임시값): 때리면 불 대신 전기가 찌릿찌릿 붙어 불처럼 도트 피해,
# 게이지는 때릴 때가 아니라 도트 피해가 들어갈 때마다 참. E 로 끄면(납도) 찌릿찌릿이 바로 사라지고 위에서 큰 번개가 떨어져 한 방에 큰 피해.
PLASMA_ELEMENT = "plasma"
PLASMA_DPS = 4  # 초당 도트 피해 (불과 같음)
PLASMA_SECONDS_PER_HIT = 2.0  # 한 대에 늘어나는 찌릿찌릿 시간
PLASMA_MAX_SECONDS = 10.0
PLASMA_CHARGE_PER_TICK = 0.1  # 도트 피해 한 번(1초)에 차는 게이지 (10초면 가득)
PLASMA_STRIKE_FULL = 200  # 게이지 가득일 때 큰 번개 피해 (게이지에 비례, 한 번에)
PLASMA_STRIKE_STUN = 0.4  # 큰 번개에 맞아 굳는 시간 (초)
PLASMA_STATIC_MIN = 0.65  # 찌릿찌릿하는 동안 정전기 세기 최소 (게이지가 비어도 잘 보이게)
PLASMA_STRIKE_TEXT_SIZE = 30  # 큰 번개 피해 숫자 크기 (한 방이 크게 보이게)
PLASMA_CORE = (255, 252, 246)  # 번개 심
PLASMA_COOL = (255, 168, 222)  # 식은 심
COLOR_PLASMA_TEXT = (255, 140, 214)  # 플라즈마 피해 숫자
COLOR_PLASMA_BAR = (255, 90, 190)  # 플라즈마 게이지 막대
PLASMA_BOLT_TIME = 0.55  # 큰 번개가 보이는 시간 (초). 0.45 → 0.55 (같은 날 사용자: 더 임팩트 있게, 세 번 내리침)
PLASMA_BOLT_SHAKE = {"amplitude": 11, "duration": 0.45, "frequency": 30}  # 큰 번개 화면 흔들림 (7 → 11)
PLASMA_SCORCH_TIME = 1.6  # 꽂힌 바닥의 그을린 자국이 남는 시간 (초)
DRAIN_MOTE_TIME = 0.6  # 흡수한 생명이 상대에게서 주인공에게 흘러가는 시간 (초)
DRAIN_MOTE_COLORS = ((236, 214, 255), (170, 96, 250), (90, 30, 140))  # 머리 → 꼬리
CHARGE_PER_HIT = 0.1  # 한 대에 차는 게이지 (10대면 가득). 방전할 때까지 줄지 않음
SHOCK_DAMAGE_FULL = 162  # 게이지가 가득일 때 방전 피해 (게이지에 비례). 60 → 180 (같은 날 사용자: 평타 절반, 감전 3배) → 162 (2026-11-21 사용자: 번개 딜 10% 줄임)
CHARGE_STRIKE_DAMAGE_SCALE = 0.5  # 전기를 입힌 검의 평타 피해 배율 (모았다 터뜨리는 맛, 같은 날 사용자)
SHOCK_TIME_FULL = 1.5  # 게이지가 가득일 때 감전 시간 (초, 게이지에 비례)
SHOCK_TICK = 0.1  # 감전 피해를 나눠 주는 간격 (초): 한 번에 터지지 않고 빠르게 깎임 (2026-11-20 사용자)
SHOCK_FLASH = 0.06  # 감전 중 검은 그림자 → 흰 그림 → 원래 그림이 바뀌는 간격 (초)
SHOCK_ZAP_RATE = 22.0  # 감전 중 몸을 가로지르는 번개 수 (초당)
STATIC_RATE_MIN = 2.0  # 정전기 번개 수 (초당) = 최소 + 최대 × 게이지
STATIC_RATE_MAX = 30.0
# 번개 (같은 날 사용자: 철권 초풍 같은 전기 → 방출 번개가 조잡함, 세련되게): 흰 심 1 픽셀 + 뒤가 비치는 푸른 번짐
# (effects/glow_pixel.png, Renderer.fill_glow). 모양은 큰 꺾임 안에 작은 꺾임, SHOCK_RESHAPE 초마다 다시 꺾여 지직거림.
SHOCK_CORE_COLOR = (255, 255, 255)
SHOCK_COOL_COLOR = (160, 228, 255)  # 끝무렵 식은 심·불티
SHOCK_RESHAPE = 0.03
SHOCK_FLASH_TIME = 0.07  # 방전 순간 몸 가운데 섬광 (초)
SHOCK_BURST_BOLTS = 7  # 방전 순간 사방으로 터지는 굵은 번개 수
SHOCK_BURST_SPARKS = 28  # 방전 순간 튀는 불티 수
SHOCK_GATHER_TIME = 0.22  # 방전 뒤 안의 전기가 모이는 시간 (굳은 채 몸이 파랗게 달아오름) → 폭발
SHOCK_GATHER_RATE = 45.0  # 모이는 동안 가운데로 빨려 드는 번개 수 (초당)
SHOCK_SHAKE = {"amplitude": 4, "duration": 0.22, "frequency": 30}  # 방전 순간 화면 흔들림
COLOR_CHARGE_BAR = (80, 170, 255)  # 파란 전기 게이지 막대
COLOR_SHOCK_TEXT = (140, 210, 255)  # 감전 피해 숫자
# 어둠 능력 (2026-11-20 사용자 결정, game/player/shadow_clone.py): 어둠을 입힌 검으로 3타를 다 때리면 그 자리·방향에 그림자 분신.
# 주인공이 평타를 치면 분신도 자기 자리에서 같은 타를 같이 침. 수치는 [임시값].
SHADOW_ELEMENT = "dark"
SHADOW_CLONE_MAX = 3  # 동시에 둘 수 있는 분신 수 (넘으면 가장 오래된 것이 흩어짐)
SHADOW_CLONE_DAMAGE_SCALE = 0.5  # 분신 공격 피해 = 주인공 그 타 피해 × 이 값
SHADOW_CLONE_IDLE = 5.0  # 같이 치지 않고 이만큼 지나면 흩어짐 (초)
SHADOW_CLONE_RANGE = 15  # 주인공이 이 칸 수보다 멀어지면 흩어짐 (가로·세로 중 큰 쪽). 6 → 15 (같은 날 사용자: 대쉬하면 금방 넘어 사라짐)
SHADOW_CLONE_OPACITY = 0.85  # 분신 그림 불투명도 (반투명 검은 그림자)
SHADOW_SCATTER_PUFFS = 16  # 흩어질 때 검은 연기 덩어리 수
SHADOW_WISP_RATE = 6.0  # 분신 하나에서 초당 피어오르는 어둠 기운 수
# 분신 텔포 (2026-12-04 사용자 결정): 분신을 오른쪽 클릭하면 그 분신이 사라지고 그 자리로 순간이동, 원래 자리에 잔상.
# 서 있거나 걷거나 공격 후딜(판정 뒤)에, 쿨타임 없음, 도착하면 분신이 보던 방향, 순간 무적. 시간은 [제안].
SHADOW_TELEPORT = {
    "guard": 0.2,  # 순간 무적 (회피 무적과 같은 규칙: 회피로 피하는 공격만, 퍼펙트 회피는 아님)
    "ghost_time": 0.6,  # 원래 자리에 남는 그림자 잔상이 옅어져 사라지는 시간
    "ghost_opacity": 0.8,
    "puffs": 14,  # 떠난 자리에서 피어오르는 검은 연기 덩어리 수 (도착한 자리는 분신이 흩어지는 연기)
    "click_height": 1.5,  # 분신을 클릭으로 고르는 높이 (칸, 발 칸부터 위로 그림 높이만큼)
}
# 등에 멘 칼 (2026-11-18 사용자 요청): 공격·패링 말고는 칼을 ~~칼집째~~ 등에 멘다. 그림은 무기마다
# weapons/<무기>_back_<방향>.png (64×64, 아래 가운데가 발 밑, concepts/weapons/build_back_sword.py). 손잡이는 오른쪽 어깨 위.
# 후면은 등 위(몸 다음에), 정면·측면은 몸 뒤(몸 전에) 그린다. 왼쪽은 측면을 뒤집는다.
PLAYER_BACK_SWORD_SIZE = 64
# 칼집 없이 맨 칼 (2026-11-20 사용자 요청: 칼집에 가려 속성 이펙트가 안 보임). 방향별 등 칼의 (손 x, 손 y, 칼끝 각도):
# 64×64 등 칼 그림 안의 손(칼 그림 한가운데) 자리. 검 속성 이펙트를 이 자리·각도로 칼 위에 겹친다 (build_back_sword.py BARE_PLACES).
PLAYER_BACK_SWORD_HAND = {"front": (23, 31, -55), "back": (39, 34, -125), "side": (26, 32, -100)}
PLAYER_BACK_SWORD_IN_FRONT = ("back",)
# 등 칼을 그리지 않는 (상태, 방향): 측면 회피는 몸을 크게 숙여 세운 칼이 몸 아래로 삐져나와서 숙인 몸에 가려진다고 본다
# (2026-11-18 사용자 지적).
PLAYER_BACK_SWORD_HIDDEN = (("dodge", "side"),)
# 상태·방향별로 장마다 등 칼을 옮길 양 (원본 픽셀, 앞쪽·위가 +): 그 장의 머리 꼭대기가 서 있기 첫 장보다 움직인 만큼.
# build_back_sword.py --offsets 가 계산한 값. 피격·기절 등 서 있는 그림을 쓰는 상태는 idle 첫 장.
PLAYER_BACK_SWORD_OFFSETS = {
    "idle": {
        "front": ((0, 0), (0, 0), (0, 0), (0, 0)),
        "side": ((0, 0), (0, 0), (0, 0), (0, 0)),
        "back": ((0, 0), (0, 0), (0, 0), (0, 0)),
    },
    "walk": {
        "front": ((0, 0), (0, 1), (0, 0), (0, 0)),
        "side": ((0, -1), (0, -1), (0, -1), (0, -1)),
        "back": ((0, 0), (0, 0), (0, 0), (0, 0)),
    },
    "jump": {
        "front": ((0, -7), (0, -11), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, -11), (0, -7)),
        "side": ((4, -3), (8, -9), (6, 1), (6, 4), (6, 4), (6, 4), (6, 4), (6, 1), (8, -9), (6, -6)),
        "back": ((0, -8), (0, -10), (0, -1), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, -10), (0, -8)),
    },
    "dodge": {
        "front": ((2, -7), (4, -8), (8, -9), (10, -11), (4, -7), (0, -7), (0, -6), (0, -2)),
        "side": ((7, -9), (12, -8), (10, -12), (12, -13), (4, -11), (5, -10), (6, -7), (-2, -3)),
        "back": ((2, -7), (5, -9), (4, -9), (8, -10), (11, -12), (2, -8), (4, -6), (2, -4)),
    },
}
# 찌르기용 칼 그림을 쓰는 프레임 (2026-11-17 사용자 결정): (방향, 타 번호) → 프레임 번호(0부터).
# 보는 사람 쪽으로 튀어나오는 칼은 옆모습 칼 한 장을 돌려서는 그릴 수 없어 무기마다 그림을 따로 둔다:
# weapons/<무기>_<방향>_<타>.png (공격 시트와 같은 96×64 칸, 몸 위에 그대로 겹침). 칼을 바꾸면 이 그림도 바뀐다.
PLAYER_WEAPON_VIEW_ART = {("front", 3): (5, 6, 7)}
# 찌르기용 칼 그림에 검 속성 이펙트를 붙일 자리 (2026-11-20 사용자: 정면 찌르기 때 이펙트가 안 입혀짐).
# 옆모습 칼용 이펙트를 늘려 붙이면 뭉툭하고 테두리가 U 자로 보여, 그 그림의 칼날 윤곽에서 직접 피운 불 시트를 따로 둔다
# (공격 칸 96×64 그대로, SWORD_EFFECT_FRAMES 장 반복, 불은 화면 위로 타오름). 장 → 시트 이름 (<속성>_<이름>.png).
PLAYER_WEAPON_VIEW_ART_EFFECT = {("front", 3): {5: "front_3_f5", 6: "front_3_f6", 7: "front_3_f6"}}
# 계산해 만드는 전기를 찌르기용 칼 그림에 붙일 모양: 시트 이름 → (손 x, 손 y, 칼끝 각도, 칼날 시작·칼끝 거리, 반폭 시작·끝).
# f5 = 보는 사람 쪽으로 크게 내민 칼 (가드 y 36, 칼끝 y 61, 폭 14 → 끝으로 좁아짐), f6 = 짧은 칼.
PLAYER_WEAPON_VIEW_ART_SHAPE = {"front_3_f5": (48, 33, -90, 3, 28, 6.5, 1.0), "front_3_f6": (48, 32, -90, 1, 13, 3.5, 1.0)}

# ----- 연습용 허수아비 (공격 판정 확인용) -----
# [임시값] 2026-11-17. 맞으면 깜빡임·흔들림·피해 숫자, 체력이 다하면 쓰러졌다가 다시 선다.
DUMMY_MAX_HP = 180  # 2026-12-01 사용자: 너무 낮음 → 3배 (60 → 180)
DUMMY_FLASH_TIME = 0.12  # 초. 하얗게 깜빡이는 시간
# 밀짚 더미 그림·흔들림 (2026-11-20 사용자 요청: PixelLab 그림, 자연스럽게 흔들리고 부서지게). 그림은
# assets/concepts/pixellab/dummy/build_dummy.py 가 내보낸다. 맞으면 기둥 밑을 축으로 감쇠 용수철처럼 흔들리고 세로로 살짝 눌린다.
DUMMY_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "dummy"
DUMMY_STAGE_IMAGES = tuple(str(DUMMY_IMAGE_DIR / f"stage{k}.png") for k in range(3))
DUMMY_STAGE_WHITE = tuple(str(DUMMY_IMAGE_DIR / f"stage{k}_white.png") for k in range(3))
DUMMY_STAGE_BLACK = tuple(str(DUMMY_IMAGE_DIR / f"stage{k}_black.png") for k in range(3))  # 감전 검은 그림자
DUMMY_BREAK_SHEET = str(DUMMY_IMAGE_DIR / "break.png")
DUMMY_BREAK_FRAMES = 8
DUMMY_BREAK_TIME = 0.6  # 초. 무너지는 그림 8장 (그 뒤 부러진 밑동으로 쓰러져 있음)
DUMMY_SPRITE_SIZE = (48, 56)  # 원본 그림 크기
DUMMY_PIVOT = (23, 50)  # 원본 그림에서 기둥 밑 (왼쪽부터, 위에서부터) = 기울이는 축
DUMMY_FOOT_PAD = 3  # 원본 픽셀. 칸 아래에서 기둥 밑까지
DUMMY_WOBBLE_FREQ = 2.4  # Hz. 흔들리는 빠르기
DUMMY_WOBBLE_DAMPING = 0.2  # 감쇠비 (작을수록 오래 흔들림)
DUMMY_WOBBLE_KICK = 170.0  # 도/초. 맞는 순간 기우는 속도
DUMMY_WOBBLE_MAX = 16.0  # 도. 가장 많이 기우는 각도
DUMMY_SQUASH_FREQ = 4.0  # Hz. 눌렸다 펴지는 빠르기
DUMMY_SQUASH_DAMPING = 0.3
DUMMY_SQUASH_KICK = 1.1  # 맞는 순간 세로 비율이 줄어드는 속도 (/초)
DUMMY_RESPAWN_SQUASH = 0.55  # 다시 설 때 이만큼 눌린 채 나타나 튀어 오름
DUMMY_HIT_BITS = 6  # 맞을 때 튀는 밀짚 부스러기 수
DUMMY_BREAK_BITS = 16  # 무너질 때
DUMMY_BIT_GRAVITY = 260.0  # 원본 픽셀/초²
DUMMY_STRAW_COLORS = ((222, 178, 84), (196, 146, 60), (240, 206, 120))
DUMMY_DOWN_TIME = 2.0  # 초. 쓰러져 있는 시간
DAMAGE_POPUP_TIME = 0.6  # 초. 피해 숫자가 떠 있는 시간
DAMAGE_POPUP_RISE = 0.5  # 칸. 그동안 떠오르는 높이

# ----- 주인공 체력·피격 -----
# [임시값] 2026-11-17 사용자 결정: 체력 100, 맞으면 짧게 경직 + 깜빡임.
PLAYER_MAX_HP = 100
PLAYER_HURT_TIME = 0.3  # 초. 맞았을 때 경직
PLAYER_HIT_FLASH_TIME = 0.15  # 초

# ----- 주인공 사망 (2026-12-04 사용자 결정) -----
# 체력이 0 이 되면 쓰러짐 → YOU DIED 판 → 지금 방 입구(들어온 문 앞, 첫 방은 시작 자리)에서 부활.
# 아무것도 잃지 않음 (인벤토리 그대로, 체력 가득, 검 속성은 풀림). 그 방 몬스터는 처음 상태로, 부활 직후 잠깐 무적.
# 시간은 [제안] 값.
PLAYER_DEATH = {
    # 같은 날 사용자: 죽고 너무 빨리 다시 시작함 → 쓰러진 채 머묾·판·검은 화면을 늘림 (전체 약 6.4 → 10초, 넘기면 약 7초)
    "fall_time": 1.2,  # 쓰러지는 동작 (그림 장들을 같은 간격으로)
    "lie_time": 1.0,  # 다 쓰러진 뒤 판이 뜨기 전까지 쓰러진 채 머묾
    "banner_time": 5.0,  # YOU DIED 판을 보여 주는 최대 시간 (지나면 저절로 부활) (3.5 → 5.0)
    "banner_skip_after": 2.0,  # 판이 뜨고 이만큼 지나면 공격·점프·회피·G 로 넘길 수 있음 (1.0 → 2.0)
    "banner_fade_time": 1.0,  # 판이 떠오르며 화면이 어두워지는 시간 (0.8 → 1.0)
    "banner_shade": 0.6,  # 판이 떠 있는 동안 화면 어둠
    "fade_out_time": 0.8,  # 새까맣게 (0.6 → 0.8)
    "black_hold": 0.6,  # 새까만 채 머묾 (그 끝에 부활)
    "fade_in_time": 1.0,  # 부활 뒤 밝아짐 (0.6 → 1.0)
    "revive_guard": 2.0,  # 부활 직후 무적 (깜빡임)
}
MAZE_CELL = 4  # 1스테이지 미로 한 칸 = 통로 3 + 벽 1 (2026-12-04 사용자: 좁은 골목이 너무 많음, 예전 3). 생성기와 짝 함정 박자가 씀
MONSTER_PATH_MAX_NODES = 3000  # 몬스터 길찾기에서 살펴보는 칸 수 상한 (2026-12-04 큰 미로)
DRAW_CULL_MONSTER = 6  # 칸. 화면에서 이만큼 밖의 몬스터는 그리지 않음 (끌린 몬스터는 늘 그림, 2026-12-04 큰 미로)
PLAYER_REVIVE_BLINK = 0.08  # 초. 부활 직후 무적 동안 깜빡이는 간격
PLAYER_DEATH_FRAME = 68  # 쓰러지는 그림 한 장 (원본 픽셀, 정사각). 발이 아래에서 PLAYER_DEATH_FOOT 줄 위
PLAYER_DEATH_FOOT = 9
PLAYER_DEATH_TEXT_COLOR = ((255, 120, 100), (200, 40, 32), (110, 14, 14))  # YOU DIED 글자 (위 → 아래)
DEATH_TEXT_DY = 1  # 화면 픽셀. YOU DIED 글자를 판 안쪽 가운데에 맞춤

# ----- 패링 게이지 (PRE-PRD 2.2, 2026-11-17 사용자 결정) -----
POSTURE_PARRIED_GAIN = 0.25  # 패링당하면 전체의 25% 참
POSTURE_PERFECT_DODGE_GAIN = 0.25  # 퍼펙트 회피당한 쪽도 찬다 (2026-11-18 사용자 요청, 패링당한 것과 같은 양)
POSTURE_PARRY_RELIEF = 0.5  # 패링에 성공하면 50% 줄어듦 (패링당해 차는 양의 2배)
POSTURE_DECAY_PER_SECOND = 0.05  # [임시값] 시간이 지나면 초당 5%씩 줄어듦
POSTURE_STUN_TIME = 5.0  # 초. 가득 차면 기절 (2026-11-18 사용자 요청으로 2 → 5)

# ----- 골렘 (첫 일반 몬스터, 몬스터형: 경직 없음) -----
# [임시값] 2026-11-17 사용자 결정 (패턴 4종) + Claude 제안 수치. 1×2칸을 차지한다 (2026-11-17 사용자 요청으로 2×2 → 3×3 → 1×2). 그림은 팔·다리를 나눈 임시 도형.
GOLEM_MAX_HP = 300
GOLEM_BODY = (1, 2)  # (가로, 세로) 칸. 맞는 칸·지나갈 수 없는 칸·이동. 2026-11-17 사용자 요청: 2×2 → 3×3 → 1×2 (발 칸과 그 위 한 칸)
GOLEM_MOVE_SPEED = 1.5  # 칸/초
GOLEM_REST_TIME = 1.5  # 초. 공격이 끝나고 다음 행동까지 쉼
GOLEM_RECOVER_TIME = 0.6  # 초. 공격이 터진 뒤 자세를 되돌리는 시간 (때리기 좋은 틈)
GOLEM_NEAR = 2  # 칸. 이 거리 안이면 ①·②·③ 중 하나 (2026-11-17 사용자 요청으로 ② 추가)
GOLEM_MID = 5  # 칸. 이 거리 안이면 ② 또는 다가감, 더 멀면 다가감
GOLEM_KICK_CHANCE = 0.5  # 중간 거리에서 ② 를 쓸 확률 (나머지는 다가감)
# ④ 레이저를 패턴으로 고를지. 2026-11-17 시험을 위해 잠시 뺐다가 2026-11-18 사용자 요청으로 다시 넣음
GOLEM_LASER_ENABLED = True
# ④ 레이저 스택 (2026-11-18 사용자 결정): 빨강(패링 가능) 공격을 패링으로 막지 못하거나, 노랑(패링 불가) 공격을
#   퍼펙트 회피로 피하지 못하면(걸어서 피하거나 그냥 회피해도) 한 스택. 맞은 것은 세지 않는다 (2026-11-18 사용자 요청). GOLEM_LASER_STACKS 만큼 쌓이면 다음 패턴은 레이저, 쏘면 0.
#   하늘색(점프로만 피함)·레이저 자신은 세지 않는다. 주인공이 GOLEM_LASER_FAR 칸보다 멀면 스택과 상관없이 바로 레이저.
GOLEM_LASER_STACKS = 4
GOLEM_LASER_FAR = 8  # 칸 (이보다 멀면)
GOLEM_RESPAWN_TIME = 5.0  # 초. 죽으면 이 시간 뒤 처음 자리에 다시 나타남 (시험용). 2026-11-18 죽음 동작(3.7초)이 끝난 뒤로 3 → 5
GOLEM_HIT_FLASH_TIME = 0.1
# 골렘 그림 (2026-11-17, PixelLab 생성 그림 assets/images/golem/<south|north|east|west>.png, 원본 96×96, 투명 배경).
# 판정·충돌은 몸 칸(1×2) 그대로이고 그림은 RENDER_SCALE 로 nearest 확대해 칸보다 크게(위·양옆으로 넘쳐) 그린다.
# 발 밑(가장 아래 불투명 줄)을 몸 바닥(발 칸) 가운데에 맞추기 위해, 방향별로 그림 아래 투명 줄 수를 적어 둔다.
GOLEM_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "golem"
# 어그로 시스템 (2026-11-20 사용자 결정): 몬스터는 휴면(코어 꺼짐, 고개 숙임, 회색빛)으로 시작하고, 주인공이 AGGRO_WAKE_DISTANCE 칸 안에
# 들어오거나 때리면 깨어나 어그로가 끌린다. 주인공은 한 번에 한 마리만 끌고, 그 몬스터가 죽을 때까지 유지한다 (멀어져도 풀리지 않음).
# 그동안 다른 몬스터는 다가가도·맞아도 휴면 그대로. 끌리는 순간 머리 위에 붉은 ! 가 톡 떴다가 사라진다.
# 그림: assets/concepts/pixellab/golem_dormant/build_dormant.py (휴면 dormant_<방향>.png, 깨어남 wake_<방향>.png 9장)
AGGRO_WAKE_DISTANCE = 6  # 칸. 몸에서 이 거리 안 (가로·세로 중 큰 쪽)
# 어그로 풀림 (2026-12-04 사용자: 몬스터가 캐릭터와 멀어지면 어그로가 풀리게, [제안]): 끈 몬스터와 이 거리보다 멀어지면 풀리고,
# 몬스터는 하던 동작을 마친 뒤 제자리로 걸어 돌아가 체력을 채우고 휴면 (돌아가는 동안은 맞지 않음)
AGGRO_LEASH = 12
GOLEM_WAKE_TIME = 0.9  # 초. 코어가 켜지며 고개를 드는 동안 (공격하지 않음)
GOLEM_WAKE_FRAMES = 9
GOLEM_AFTER_WAKE_REST = 0.4  # 초. 깨어난 뒤 첫 행동까지
AGGRO_MARK_IMAGE = str(PROJECT_ROOT / "assets" / "images" / "effects" / "aggro_mark.png")
AGGRO_MARK_WHITE = str(PROJECT_ROOT / "assets" / "images" / "effects" / "aggro_mark_white.png")  # 번쩍임
AGGRO_MARK_SIZE = (7, 16)  # ! 그림 원본 크기
COLOR_AGGRO_BURST = (255, 130, 96)  # ! 둘레 강조선
AGGRO_MARK_TIME = 1.2  # 초. 붉은 ! 가 떠 있는 시간
AGGRO_MARK_SCALE = 1.5  # ! 그림(7×16) 크기 배율 (RENDER_SCALE 에 곱함)
AGGRO_MARK_POP_TIME = 0.18  # 초. 톡 튀어나오는 시간
AGGRO_MARK_FADE_TIME = 0.3  # 초. 끝에서 옅어지는 시간
GOLEM_SPRITE_SIZE = 96  # 원본 픽셀
GOLEM_SPRITE_FOOT_MARGIN = {"south": 7, "north": 6, "east": 5, "west": 5}  # 발 밑 아래 투명 줄 수 (원본 픽셀)
GOLEM_SPRITE_HEAD_ROW = 5  # 그림 위쪽 투명 줄 수 (머리 꼭대기, 체력 막대를 그 위에 둔다)
# ③ 발 구르기 동작 그림 (2026-11-17, PixelLab, assets/images/golem/stomp_<방향>.png). 가로 한 줄 19장, 한 장 176×152.
#   구간: 들기 0~6, 위 7, 떨어짐 8, 착지 9, 반동·일어섬 10~18 (12 는 착지와 같은 그림이라 쓰지 않음).
#   모든 장의 발 밑 가운데가 foot (그림 왼쪽 위 기준 픽셀) 에 맞춰져 있다 (align_stomp_frames.py).
#   예고(windup) 동안: 무릎을 들고 → 위에서 잠깐 멈췄다가 → 마지막 순간 한 장 만에 떨어짐.
#   자세 되돌림(recover) 동안: 착지 그림을 잠깐 붙잡고(멈칫) 옆으로 눌렸다가(squash) 반동하며 일어섬.
#   *_ends 는 각 그림이 끝나는 진행도 (0~1, 마지막 1.0). 2026-11-17 사용자 확인 (C 버전 + 미리보기 B 타이밍).
# 걷기 그림 (2026-11-17, PixelLab skeleton-v3 walking-8-frames, assets/images/golem/walk_<방향>.png).
#   가로 한 줄 8장, 한 장 128×128, 발 밑 가운데 foot. 걸은 거리로 그림을 고른다: 8장 한 주기에 tiles_per_cycle 칸
#   (발이 바닥에서 미끄러지지 않게). 멈춰 있으면 서 있는 그림.
GOLEM_WALK_ANIM = {"frame_size": (128, 128), "foot": (64, 118), "frames": 8, "tiles_per_cycle": 2.0}
GOLEM_STOMP_ANIM = {
    "frame_size": (176, 152),
    "foot": (88, 140),
    "windup_frames": (0, 1, 2, 3, 4, 5, 6, 7, 8),
    "windup_ends": (0.09, 0.18, 0.27, 0.36, 0.45, 0.55, 0.64, 0.91, 1.0),
    "recover_frames": (9, 10, 11, 13, 14, 15, 16, 17, 18),
    "recover_ends": (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
    "squash": 0.06,       # 착지 순간 옆으로 넓어지고 위아래로 줄어드는 비율
    "squash_until": 0.15,  # 자세 되돌림 진행도가 이만큼 될 때까지 눌림
}
# ① 두 손 내려찍기 동작 그림 (2026-11-17, PixelLab, assets/images/golem/slam_<방향>.png). 가로 한 줄 14장, 한 장 144×176.
#   들기 0~6 (두 주먹을 머리 위로, 발 고정) → 착지 7 (숙여 주먹을 앞 땅에) → 일어섬 8~13. 발 밑 가운데 foot.
#   예고 동안 빠르게 들고 위에서 멈춤, 터진 순간 한 장 만에 착지(사이 장은 PixelLab 섬광이 그려져 있어 쓰지 않음).
#   후면 일어섬은 팔이 먼저 돌아가는 문제가 남아 있다 (2026-11-17 사용자: 시간이 없어 일단 적용).
GOLEM_SLAM_ANIM = {
    "frame_size": (144, 176),
    "foot": (72, 166),
    "windup_frames": (0, 1, 2, 3, 4, 5, 6),
    "windup_ends": (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 1.0),
    "recover_frames": (7, 8, 9, 10, 11, 12, 13),
    "recover_ends": (0.25, 0.38, 0.5, 0.63, 0.75, 0.88, 1.0),
    "squash": 0.05,
    "squash_until": 0.12,
}
# ② 올려차기 동작 그림 (2026-11-18, assets/images/golem/kick_<방향>.png). 가로 한 줄 11장, 한 장 160×144.
#   핵심 자세(준비 3·차기 4)는 ChatGPT 이미지, 사이(들기 0~2, 되돌아옴 5~10)는 PixelLab. 서쪽은 동쪽 좌우 반전.
#   예고 동안 다리를 뒤로 당기고 멈춤 → 터진 순간 한 장 만에 차올림 → 되돌아옴. 화면 흔들림·눌림 없음 (사용자 요청).
GOLEM_KICK_ANIM = {
    "frame_size": (160, 144),
    "foot": (80, 132),
    "windup_frames": (0, 1, 2, 3),
    "windup_ends": (0.12, 0.24, 0.36, 1.0),
    "recover_frames": (4, 5, 6, 7, 8, 9, 10),
    "recover_ends": (0.25, 0.38, 0.5, 0.63, 0.75, 0.88, 1.0),
    "squash": 0.0,
    "squash_until": 0.0,
}
# 기절 동작 그림 (2026-11-18, assets/images/golem/stun_<방향>.png). 가로 한 줄 11장, 한 장 144×152, 발 밑 가운데 foot.
#   핵심 자세(휘청·한쪽 무릎)는 ChatGPT 이미지, 사이는 PixelLab. 서쪽은 동쪽 좌우 반전 (build_golem_stun.py).
#   기절하면 enter_time 동안 서기 → 휘청 → 무릎(0~6), 기절이 풀리기 exit_time 전까지 무릎(6)을 유지하고, 마지막에 일어섬(7~10).
#   head_drop: 장마다 머리가 서 있을 때보다 내려간 원본 픽셀 (네 방향 평균). 별 이펙트·막대를 그만큼 내린다.
GOLEM_STUN_ANIM = {
    "frame_size": (144, 152),
    "foot": (72, 140),
    "enter_frames": (0, 1, 2, 3, 4, 5, 6),
    "enter_time": 0.9,
    "kneel_frame": 6,
    "exit_frames": (7, 8, 9, 10),
    "exit_time": 0.6,
    "head_drop": (0, -2, 0, 2, 5, 11, 17, 8, 1, -2, 0),
}
# 죽음 동작 그림 (2026-11-18 사용자 요청, assets/images/golem/death_<방향>.png). 가로 한 줄 44장, 한 장 176×120, 12fps.
#   서 있는 그림을 돌덩이별로 나눠 계산으로 그림 (concepts/vfx/golem_death/build_golem_death.py): 코어·눈 빛이 꺼짐 →
#   돌덩이가 따로 떨어져 돌무더기 → 잠시 뒤 점점 사라짐. 죽은 순간 바라보던 방향 그림. 다 보여 주면 아무것도 그리지 않음.
GOLEM_DEATH_ANIM = {"frame_size": (176, 120), "foot": (88, 104), "frames": 44, "fps": 12}
# 패턴: 예고 시간(초), 피해, 범위. 앞쪽 범위는 (가로 칸 수, 앞으로 칸 수).
# 2026-11-17 사용자 요청: 예고가 길어 걸어서 쉽게 빠져나가서 ① 0.8 → 0.35, ② 0.6 → 0.3, ③ 1.2 → 0.55초
# 2026-12-04 사용자 요청 (골렘이 너무 빡셈): 빨강 ① 0.35 → 0.45, 노랑 ② 0.55 → 0.65초
GOLEM_SLAM = {"windup": 0.45, "damage": 20, "width": 3, "depth": 3}  # ① 두 손 모아 내려찍기: 패링 가능
# 2026-11-17 사용자 요청으로 예고 0.3 → 0.6 → 0.55초, 범위 가로 3 → 5 → 4 → 3 (가로 3 × 앞으로 5)
# 2026-11-18 사용자 요청으로 앞으로 5 → 4칸 (가로 3 × 앞으로 4)
GOLEM_KICK = {"windup": 0.65, "damage": 15, "width": 3, "depth": 4}  # ② 뒤로 들었다 앞차기: 패링 불가, 회피 무적 가능
# 2026-11-17 사용자 요청으로 6×6 → 7×7 → 8×8 → 7×7 (범위 기준이 발 칸이 되어, 발 칸 둘레로 3칸씩 대칭)
GOLEM_STOMP = {"windup": 0.55, "damage": 30, "size": 7}  # ③ 한 발 내려찍기: 발 칸 가운데 7×7 (대칭), 점프로만 피함
# ④ 코어 레이저: 4초 조준(조준점이 발사 순간까지 주인공을 따라옴) 후 조준점에서 4×4 폭발 (벽 칸은 제외).
#   일직선으로 관통하지 않는다 (2026-11-17 사용자 결정). 패링 불가, 회피 무적으로 피함
GOLEM_LASER = {"windup": 4.0, "damage": 40, "beam_time": 0.3, "size": 4}

# ----- 이펙트 (그리기 전용, 판정과 무관) -----
# 스프라이트 시트: frame_size × frame_size 원본 프레임을 columns 개씩 줄지어 놓은 그림 (왼쪽 위부터 오른쪽으로).
# 프레임 가운데가 이펙트가 터지는 지점이고, RENDER_SCALE 로 nearest 확대해 그린다.
EFFECT_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "effects"
# 기절 공용 이펙트 (2026-11-18 사용자 요청: 주인공·적 공용). 머리 위 링을 따라 별 3개가 돌며 반복.
#   생성 스크립트: assets/concepts/vfx/stun/build_stun_stars.py (64×40, 16프레임 가로 한 줄, 가운데가 링 가운데)
STUN_STARS_EFFECT = {"path": EFFECT_IMAGE_DIR / "stun_stars.png", "frame_size": (64, 40), "frames": 16, "fps": 14}
STUN_BAR_LIFT = 14  # 기절 중 체력 막대를 별 링 위로 올리는 양 (원본 픽셀)
# ④ 레이저 그림. 충전은 PixelLab VFX Creator (2026-11-18 사용자 요청), 폭발은 아래 계산 그림.
#   옮기는 스크립트: assets/concepts/vfx/laser/pixellab/pack_for_game.py. 두 겹을 코어에 겹쳐 그린다 (칸 가운데 = 코어):
#   motes: 빛 알갱이가 끊임없이 빨려 드는 반복 그림. 지난 시간으로 motes_fps 에 맞춰 돌린다 (뚝뚝 끊기지 않게).
#   orb:   구가 점에서 코어의 두 배쯤까지 커지는 그림. 충전 진행도로 고른다.
#   core: 방향별 코어 자리 (그림 가운데에서 오른쪽, 발 밑에서 위로 원본 픽셀). 서쪽은 동쪽을 뒤집은 그림.
GOLEM_LASER_CHARGE = {
    "motes_path": EFFECT_IMAGE_DIR / "golem_laser_charge_motes.png",
    "motes_size": 80, "motes_frames": 16, "motes_fps": 16,
    "orb_path": EFFECT_IMAGE_DIR / "golem_laser_charge_orb.png",
    "orb_size": 32, "orb_frames": 24,
    "core": {"south": (0, 45), "north": (0, 46), "east": (16, 51), "west": (-16, 51)},
}
# 하얀 레이저: 단면 그림을 코어에서 조준점까지 늘려 돌려 그린다. 굵기(화면 픽셀)는 beam_time 동안 0 으로 줄어든다.
GOLEM_LASER_BEAM = {"path": EFFECT_IMAGE_DIR / "golem_laser_beam.png", "thickness": 28}
# 조준점 폭발 (계산 그림 build_golem_laser.py, PixelLab 판과 비교 뒤 사용자 결정): 흰 섬광 → 충격 고리 → 불꽃·돌 파편, 끝나면 아무것도 남지 않음. 인물 위에 그림, 화면 흔들림.
GOLEM_LASER_BLAST_EFFECT = {
    "path": EFFECT_IMAGE_DIR / "golem_laser_blast.png",
    "frame_size": 160,
    "columns": 16,
    "frames": 16,
    "fps": 18,
    "shake": {"amplitude": 10, "duration": 0.4, "frequency": 20},
    "draw_tiles": 5,  # 4×4 폭발 칸보다 조금 크게 (고리가 범위 둘레까지 퍼짐)
    "on_top": True,
}
# 화면 흔들림: 카메라에 더하는 화면 픽셀 오프셋. amplitude(픽셀)에서 duration(초) 동안 0 으로 줄고 frequency(번/초)로 떨림
# ③ 발 구르기 (2026-11-17 사용자 요청): 바닥이 거미줄로 갈라지고 둘레 바닥 판이 솟았다 가라앉으며 돌이 튐, 화면 흔들림.
#   생성 스크립트: assets/concepts/vfx/stomp/build_golem_stomp.py (288×288, 30프레임, 12fps = 2.5초)
GOLEM_STOMP_EFFECT = {
    "path": EFFECT_IMAGE_DIR / "golem_stomp.png",
    "frame_size": 288,
    "columns": 6,
    "frames": 30,
    "fps": 12,
    "shake": {"amplitude": 8, "duration": 0.45, "frequency": 18},
    # 화면에 그리는 크기(칸). 없으면 frame_size × RENDER_SCALE. ③ 범위(7×7)에 맞춘다 (2026-11-17 사용자 요청)
    "draw_tiles": GOLEM_STOMP["size"],
}
# 패링 성공 이펙트 (2026-11-17 사용자 요청: 노란 성공 파티클). 흰 십자 섬광 → 노란 고리 → 불꽃이 튀며 식음.
# on_top: 인물 위에 그린다. 터지는 점은 주인공 칸에서 바라보는 쪽으로 PARRY_SPARK_OFFSET (앞으로, 위로) 칸.
PARRY_SPARK_EFFECT = {
    "path": EFFECT_IMAGE_DIR / "parry_spark.png",
    "frame_size": 64,
    "columns": 9,
    "frames": 9,
    "fps": 24,
    "on_top": True,
}
PARRY_SPARK_OFFSET = (0.6, 1.0)
PARRY_SPARK_FRONT_SIDE = 0.25  # 위·아래를 볼 때: 칸 가운데에서 칼날 쪽(정면은 화면 오른쪽, 후면은 왼쪽)으로, 높이는 위와 같음
# ① 내려찍기 충격 (2026-11-17 사용자 요청): 짧은 금·튀는 돌 파편·먼지, 약한 흔들림. 앞 범위 칸들의 가운데에서.
#   생성 스크립트: assets/concepts/vfx/slam/build_golem_slam_impact.py (160×160, 16프레임, 12fps)
GOLEM_SLAM_EFFECT = {
    "path": EFFECT_IMAGE_DIR / "golem_slam.png",
    "frame_size": 160,
    "columns": 8,
    "frames": 16,
    "fps": 12,
    "shake": {"amplitude": 4, "duration": 0.25, "frequency": 20},
}

# 점프 그림자 원본 크기 (assets/images/player/shadow.png)
PLAYER_SHADOW_WIDTH = 24
PLAYER_SHADOW_HEIGHT = 6

# ----- 시간 -----
# 한 프레임 delta time 의 상한(초).
# 창을 드래그하거나 잠시 멈춘 뒤 큰 dt 가 들어와 로직이 튀는 것을 막는다.
MAX_DELTA_TIME = 0.1
VSYNC = True

# ----- 색상 (R, G, B) -----
COLOR_BACKGROUND = (24, 20, 32)
COLOR_GRID_LINE = (52, 46, 68)
COLOR_ORIGIN_TILE = (88, 62, 138)
COLOR_MARKER = (232, 196, 92)
# 벽 칸 임시 표시 (타일 그림이 생기기 전). 안쪽 면과 테두리.
COLOR_WALL = (64, 54, 78)
COLOR_WALL_EDGE = (40, 34, 52)
COLOR_WHITE = (255, 255, 255)
# 허수아비 임시 도형 색
COLOR_DUMMY_SHADOW = (20, 16, 26)
COLOR_DUMMY_HP = (200, 70, 60)
COLOR_DAMAGE_TEXT = (255, 236, 160)
# 골렘 임시 도형·공격 예고 색
COLOR_GOLEM_BODY = (98, 92, 104)
COLOR_GOLEM_LIMB = (78, 72, 86)
COLOR_GOLEM_EDGE = (44, 40, 52)
COLOR_GOLEM_CORE = (90, 200, 220)
COLOR_GOLEM_CORE_HOT = (255, 120, 90)
# 공격 예고 칸(히트박스) 색: 공격 종류별로 (처음 색, 터지기 직전 색). 2026-11-17 사용자 결정.
COLOR_WARN = {
    "parryable": ((90, 36, 44), (215, 50, 50)),  # 패링 가능한 일반 공격: 빨강
    "unparryable": ((92, 82, 30), (235, 205, 50)),  # 패링 불가 (회피로 피함): 노랑
    "jump_only": ((30, 72, 92), (100, 205, 245)),  # 점프로만 피함: 하늘색
    # 패링·회피·점프로 못 피함, 비켜서야 함 (2026-12-01 사용자 결정: 테슬라를 뺀 함정): 보라
    "trap": ((70, 36, 86), (190, 80, 230)),
}
COLOR_POSTURE = (230, 200, 90)
COLOR_PLAYER_HP = (90, 200, 110)
# HUD (2026-12-01 사용자: HP 바 UI 를 게임 스타일에 맞게) — PixelLab 쇠·청동 틀 (assets/concepts/pixellab/hud/build_hud.py)
HUD_DIR = PROJECT_ROOT / "assets" / "images" / "hud"
HUD_PORTRAIT_POS = (8, 6)  # 화면 왼쪽 위에서 (오른쪽, 아래로) 픽셀
HUD_HP_POS = (86, 22)
HUD_GAUGE_POS = (86, 52)
# 체력 막대 색: 그늘 / 바탕 / 윗줄 빛 (피처럼 짙은 빨강), 방금 잃은 체력(잔상) 색
COLOR_HUD_HP = ((104, 20, 26), (170, 36, 38), (232, 98, 82))
COLOR_HUD_HP_LOW = ((110, 18, 18), (205, 40, 30), (255, 140, 100))  # 30% 아래면 밝게 깜빡임
COLOR_HUD_HP_LAG = (236, 206, 160)
COLOR_HUD_GAUGE = ((150, 110, 40), (230, 190, 80))
COLOR_HUD_HP_TEXT = (250, 236, 214)
COLOR_HUD_TEXT_SHADOW = (40, 14, 14)
HUD_HP_TEXT_SIZE = 11  # 체력 막대 안 숫자 크기 (막대 안쪽 높이 약 14 픽셀)
HUD_HP_LAG_HOLD = 0.45  # [임시값] 초. 맞은 뒤 잔상이 머무는 시간
HUD_HP_LAG_SPEED = 0.8  # [임시값] 최대 체력의 몇 배 / 초 로 잔상이 줄어듦
COLOR_BAR_BACK = (30, 26, 38)
COLOR_TEXT = (232, 232, 240)
COLOR_TEXT_DIM = (150, 146, 170)

# ---------------------------------------------------------------------------
# 균열 거미 (2026-11-21 사용자 결정: Claude 제안 그대로, 수치는 모두 [임시값]). game/enemies/spider.py
# 지하 미궁 돌바닥에 위장한 거미형 몬스터(몬스터형: 경직 없음). 거미줄로 이동을 방해하고 앞발 2연타·도약으로 압박하며,
# 위기(기절이 끝남·짧은 시간 큰 피해)에 후퇴했다가 도약으로 다시 들어온다. 맵 글자 `S` = 몸 2×1 의 왼쪽 칸.
SPIDER_MAX_HP = 200
SPIDER_BODY = (3, 3)  # (가로, 세로) 칸. ~~2×1~~ → 3×3 (2026-11-21 사용자: 착지 히트박스와 크기가 맞게)
SPIDER_MOVE_SPEED = 3.0  # 칸/초 (주인공 4 보다 느려 걸어서 떨어질 수 있음)
SPIDER_REST_TIME = 1.0  # 초. 행동 사이 쉼
SPIDER_RECOVER_TIME = 0.5  # 초. 앞발·거미줄 뒤 자세 되돌림
SPIDER_HIT_FLASH_TIME = 0.1
SPIDER_RESPAWN_TIME = 5.0  # 초 (시험용, 골렘과 같음)
SPIDER_WAKE_TIME = 0.7  # 초. 위장을 풀고 다리를 펴는 동안
SPIDER_AFTER_WAKE_REST = 0.3
# 죽음 동작 (2026-11-21 사용자 A안): 맞은 쪽으로 휘청 → 털썩 뒤집혀 배가 보임 → 다리를 하늘로 오그린 채 파르르 떨다 멈춤
# → 등껍질이 돌판으로 부서지며 먼지 속에 사라짐. 시각(초)은 spider.py 의 DEATH_* 참고
SPIDER_DEATH_TIME = 2.3  # 초. 다 사라질 때까지
SPIDER_CRUMBLE_EFFECT = {"path": PROJECT_ROOT / "assets" / "images" / "spider" / "crumble.png", "frame_size": 112,
                         "columns": 12, "frames": 12, "fps": 18, "on_top": True,
                         "shake": {"amplitude": 2, "duration": 0.15, "frequency": 22}}
# ③ 앞발 2연타: 패링 가능(빨강). 발 칸 앞 가로 3 × 앞으로 3. 한 대마다 따로 패링 (사용자 승인: 각각 패링)
# 범위 ~~가로 3 × 앞으로 3~~ → 가로 3 × 앞으로 2 (2026-11-21 사용자: 모션에 비해 범위가 큼. 위·아래를 볼 때 3×2, 옆을 볼 때 2×3)
SPIDER_CLAW = {"windup": 0.4, "windup2": 0.3, "damage": 10, "width": 3, "depth": 2}
# 할퀴기 바리에이션 (2026-11-21 사용자 결정): 둘 중 하나를 무작위로.
#   front = 첫째 다리(앞발)로 두 번, 지금 박자 그대로 (둘째 타 예고 windup2).
#   mid   = 둘째 다리로 두 번, 한 번 때리고 pause 초 동안 다리를 내린 채 엇박으로 쉬었다가 빠르게 들어 둘째 타.
#           둘째 타 예고 windup2 중 앞의 pause 초는 쉼 (예고 칸도 옅은 채), 나머지에 들어 올림.
SPIDER_CLAW_VARIANTS = {
    "front": {"pair": 0, "windup": 0.4, "windup2": 0.3, "pause": 0.0},
    "mid": {"pair": 1, "windup": 0.4, "windup2": 0.7, "pause": 0.42},
}
# ① 도약 내려찍기: 패링 불가·회피로 피함(노랑, 퍼펙트 회피 적용). 착지 칸 가운데 size × size.
#   착지 lock_before 초 전에 착지 자리가 고정되고 그 뒤로는 따라오지 않는다 (끝까지 따라와 반드시 맞히지 않게).
# 착지 범위 = 내려앉은 몸 3×3칸 (사용자: 히트박스와 크기가 맞게). 맞으면 몸 밖으로 knockback 칸 더 밀려남 (사용자 요청).
# 2026-11-21 사용자: 더 높이 뛰어오르게 → 공중 0.8 → 0.9초, 높이 56 → 120 원본 픽셀
SPIDER_LEAP = {"crouch": 0.4, "air": 0.9, "lock_before": 0.45, "recover": 0.7, "damage": 20, "knockback": 1,
               "min": 2, "max": 7, "cooldown": 4.0, "height": 120, "push_time": 0.18}  # height: 공중 최고 높이 (원본 픽셀)
# ② 넓은 거미줄: 피해 없음·패링 불가. 주인공이 far 칸 이상 멀고 움직이고 있으면, 가는 쪽으로 lead 칸 앞에 size × size.
#   서 있으면 주인공 칸을 가운데로 (사용자 승인).
SPIDER_WEB_WIDE = {"windup": 0.6, "size": 4, "lead": 2, "far": 6}
# ⑤ 일자 거미줄: 피해 없음·패링 불가. 거미가 바라보는 직선 위에 주인공이 있으면 머리를 들어 조준한 뒤 발사.
#   맞으면 묶임(회피로 바로 풀림), 날아간 자리에 줄이 남는다 (사용자 승인).
SPIDER_WEB_LINE = {"windup": 0.5, "range": 8, "speed": 26.0, "far": 6}  # 2026-11-21 사용자: 빠르게 발사 (12 → 26칸/초)
# 넓은 거미줄 발사 (2026-11-21 사용자: 발사 장면이 없어 부자연스러움): 입에서 거미줄 덩어리를 뱉어 포물선으로 날아가
# time 초 뒤 떨어진 자리에서 spread 초 동안 확 퍼진다. arc = 포물선 최고 높이 (칸)
SPIDER_WEB_LOB = {"time": 0.42, "arc": 1.8, "spread": 0.2}
SPIDER_WEB_COOLDOWN = 5.0  # 초. 거미줄 두 종류가 함께 씀
SPIDER_WEB_TIME = 6.0  # 초. 바닥 거미줄이 남는 시간 (끝 1초 동안 옅어짐)
SPIDER_WEB_MAX = {"wide": 2, "line": 2}  # 종류별 최대 개수 (넘으면 가장 오래된 것이 사라짐)
SPIDER_WEB_SLOW = 0.5  # 거미줄 위에서 주인공 걷는 속도 배율 (겹쳐도 한 번만)
SPIDER_WEB_ROOT_TIME = 1.2  # 초. 일자 거미줄에 맞으면 묶임 (회피하면 바로 풀림)
# ④ 후퇴와 재진입: 기절이 끝난 직후, 또는 window 초 안에 최대 체력의 loss 만큼 잃으면 다음 행동으로 후퇴.
#   tiles 칸까지 멀어지는 자리로 speed 칸/초 (최대 max_time 초). min_gain 칸도 못 벌리면 후퇴 대신 바로 도약.
#   다 물러나 주인공과 reengage 칸 이상이면 도약으로 다시 들어옴. 후퇴는 cooldown 초에 한 번 (무한 반복 방지).
SPIDER_RETREAT = {"loss": 0.25, "window": 5.0, "tiles": 6, "speed": 5.0, "max_time": 2.0, "min_gain": 2,
                  "cooldown": 12.0, "reengage": 5}
SPIDER_LAND_EFFECT = {**GOLEM_SLAM_EFFECT, "shake": {"amplitude": 4, "duration": 0.25, "frequency": 20}}
# 앞발 내려꽂기 이펙트 (2026-11-21 사용자: 2타에 이펙트가 없고 생동감이 없음): 할퀸 자국 세 줄 + 돌 부스러기·먼지, 짧은 흔들림.
# 왼발·오른발로 좌우를 뒤집은 그림 (assets/concepts/spider/build_spider_art.py)
SPIDER_CLAW_EFFECT = {"path": PROJECT_ROOT / "assets" / "images" / "spider" / "claw_slash_r.png", "frame_size": 80,
                      "columns": 7, "frames": 7, "fps": 22, "on_top": True,
                      "shake": {"amplitude": 3, "duration": 0.12, "frequency": 26}}
SPIDER_CLAW_EFFECT_L = {**SPIDER_CLAW_EFFECT, "path": PROJECT_ROOT / "assets" / "images" / "spider" / "claw_slash_l.png"}
SPIDER_SPIT_EFFECT = {"path": PROJECT_ROOT / "assets" / "images" / "spider" / "web_spit.png", "frame_size": 40,
                      "columns": 6, "frames": 6, "fps": 20, "on_top": True}  # 거미줄을 뱉는 순간 입에서 튀는 실 방울
SPIDER_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "spider"
BURN_BODY_SPIDER = (44, 40)
COLOR_WARN["web"] = ((76, 72, 64), (176, 168, 150))  # 거미줄 (피해 없음): 상아색 (사용자 승인, 눈부시지 않게 조금 어둡게)
COLOR_SPIDER_SHADOW_ALPHA = 0.45  # 몸 밑 그림자
# 다리 (A안 사용자 결정: 몸통은 그림, 다리 8개는 게임이 마디 2개로 계산해 그림. 발끝은 바닥에 붙어 있다가
# 몸이 멀어지면 두 무리(번갈아 4개씩)가 번갈아 한 발씩 옮긴다). 길이·자리는 원본 픽셀.
SPIDER_LEG_STEP_DISTANCE = 11.0  # 발이 쉴 자리에서 이만큼 벗어나면 옮김
SPIDER_LEG_STEP_TIME = 0.11  # 초. 한 발 옮기는 시간
SPIDER_LEG_STEP_LIFT = 9.0  # 옮길 때 드는 높이
SPIDER_BODY_HEIGHT = 13.0  # 몸(다리 뿌리)의 바닥에서 높이
COLOR_SPIDER_LEG = {
    "outline": (20, 18, 22), "thigh": (92, 64, 72), "thigh_hi": (124, 92, 98), "shin": (84, 84, 94),
    "shin_hi": (118, 118, 130), "claw": (50, 48, 58), "joint": (108, 78, 84),
}
COLOR_WEB_SHOT = (236, 226, 204)
# 감전 엑스레이 다리 속 뼈대 (선, 무릎 빛) — 골렘·허수아비 뼈와 같은 색 (assets/concepts/shock/build_shock_silhouettes.py)
SPIDER_XRAY_LIGHT = ((240, 246, 255), (110, 225, 255))  # 검은 그림자 위
SPIDER_XRAY_DARK = ((40, 44, 70), (30, 110, 230))  # 흰 그림 위

# ---------------------------------------------------------------------------
# 무너진 방패병 (2026-11-21 사용자 결정, 수치는 모두 [시험용 제안값]). game/enemies/sentinel.py
# 돌가면·낡은 철갑옷, 왼손 타워 실드·오른손 짧은 창. 몬스터형(경직 없음, 패링 게이지가 저절로 줄지 않음).
# 정면 공격은 방패로 막고 방향 전환이 느려 측후면을 노리거나 방패 돌진을 벽으로 유도해 빈틈을 만든다.
# 몸 1×2칸 (골렘처럼 발 칸과 그 위 칸, 사용자 결정). 맵 글자 `H` = 발 칸.
SENTINEL_MAX_HP = 260
SENTINEL_BODY = (1, 2)
SENTINEL_MOVE_SPEED = 1.2  # 칸/초. 방패를 세운 채 밀고 들어오는 기본 전진
SENTINEL_TURN_TIME = 0.6  # 초. 90° 도는 데 걸리는 시간 (반대쪽은 옆을 거쳐 두 배). 도는 동안은 걷지도 공격하지도 않음
SENTINEL_REST_TIME = 0.8  # 초. 행동 사이 쉼
SENTINEL_HIT_FLASH_TIME = 0.1
SENTINEL_RESPAWN_TIME = 5.0  # 초 (시험용, 골렘·거미와 같음)
SENTINEL_WAKE_TIME = 0.8  # 초. 무릎을 펴고 방패를 세우는 동안
SENTINEL_AFTER_WAKE_REST = 0.3
SENTINEL_DEATH_TIME = 2.0  # 초. 무너져 사라질 때까지
# 정면 방어: 공격한 칸이 몸 앞 가장자리보다 앞(바라보는 쪽 반평면)이면 막음. 기절·벽 충돌 기절·방패를 다시 세우는 동안은 막지 않음
SENTINEL_GUARD_POPUP = "GUARD"
# ① 짧은 찌르기: 패링 가능(빨강). 몸 앞 depth 칸 × 가로 1칸 (주인공이 있는 몸 줄). 찌르는 동안에도 정면 방어 유지
SENTINEL_THRUST = {"windup": 0.45, "depth": 3, "damage": 12, "recover": 0.5}  # 2026-11-21 사용자: 2 → 3칸, 늘 발 칸 줄
# (2026-11-21 사용자) 돌진 범위는 발 칸 줄을 가운데로 가로 width(3)칸 (대칭), 준비 1.0 → 0.5초 (선딜이 길어 피하기 쉬움).
#   lateral 은 쓰지 않고 주인공이 그 3줄 안에 있을 때 돌진.
# ② 방패 돌진: 패링 불가·회피로 피함(노랑, 퍼펙트 회피 적용). 준비 windup 초 동안 방패를 앞에 세우고 몸을 낮춘 뒤
#   출발할 때 방향을 고정하고 speed 칸/초로 최대 tiles 칸. 맞은 주인공은 돌진 길의 옆으로 knock 칸 튕겨 나감.
#   min~max 칸 거리(max 는 tiles 이하여야 닿음)에서 주인공이 몸 앞 반평면에 있고 옆으로 lateral 칸 안일 때만. 앞 min_path 칸이 비어 있어야 씀
#   (벽에 바로 붙어 돌진하지 않음 → 같은 벽에 계속 부딪히지 않음).
SENTINEL_CHARGE = {"width": 3, "windup": 0.5, "speed": 7.0, "tiles": 6, "damage": 18, "recover": 0.8, "knock": 2, "knock_time": 0.2,
                   "min": 3, "max": 6, "lateral": 1, "min_path": 2, "cooldown": 6.0}
# 벽 충돌 기절: 돌진 중 벽에 부딪히면 방패가 옆으로 기울고 몸이 드러남. stun 초 뒤 방패를 다시 세우는 데 regain 초
#   (그동안 정면도 맞음). 끝나면 돌진 대기(cooldown)가 다시 걸린다
SENTINEL_WALL_STUN = {"stun": 2.5, "regain": 0.6}
# ③ 방패 내려찍기: 방패를 들었다 밑단으로 바닥을 세 번 내려찍고, 찍을 때마다 원형 충격파 하나 (사용자 결정: 세 번 내려찍기).
#   첫 준비 windup 초, 다음 찍기까지 interval 초. 충격파는 패링·회피 무적으로 못 피하고 점프로만 넘음 (하늘색).
#   점프는 0.7초, 떠 있는 때 약 0.1~0.53초라 interval 1.0초면 세 번 연속으로 넘을 수 있다 (tests/test_sentinel 에서 확인).
#   range 칸 안에 주인공이 있고 대기(cooldown)가 끝났으면 chance 확률로 씀. 찍는 동안 정면 방어 유지
SENTINEL_SLAM = {"windup": 1.1, "interval": 1.0, "count": 3, "recover": 0.8, "range": 4, "chance": 0.6, "cooldown": 10.0}
# 충격파 고리: 몸 가운데(발 칸)에서 speed 칸/초로 radius 칸까지 퍼진다. 고리가 칸 가운데를 지나는 순간 그 칸에 한 번 판정.
#   벽 뒤로는 넘어가지 않음 (가운데에서 보이는 칸만, 골렘 레이저와 같은 레이캐스트). 방패병이 기절·죽어도 이미 나간 고리는 끝까지
SENTINEL_SHOCKWAVE = {"speed": 5.0, "radius": 6.0, "damage": 15, "start": 0.5, "warn_ahead": 0.2}
SENTINEL_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "sentinel"
BURN_BODY_SENTINEL = (24, 44)
COLOR_SENTINEL = {"armor": (78, 80, 90), "armor_hi": (112, 114, 124), "cloth": (104, 66, 56), "mask": (150, 146, 140),
                  "shield": (62, 62, 70), "rim": (128, 128, 138), "spear": (176, 176, 186), "shaft": (96, 66, 44),
                  "edge": (24, 22, 28), "eye": (240, 170, 60)}
COLOR_SHOCKWAVE = ((120, 215, 255), (220, 245, 255))  # 충격파 고리 (바깥, 안쪽 밝은 줄)
# 이펙트: 막음(방패에서 튀는 불꽃, 지금은 패링 불꽃을 씀 [임시]) / 벽 충돌(돌가루·불꽃, 흔들림) / 내려찍기(바닥 충격, 흔들림)
SENTINEL_BLOCK_EFFECT = {**PARRY_SPARK_EFFECT, "shake": {"amplitude": 2, "duration": 0.1, "frequency": 30}}
SENTINEL_CRASH_EFFECT = {**GOLEM_SLAM_EFFECT, "on_top": True, "shake": {"amplitude": 6, "duration": 0.3, "frequency": 22}}
SENTINEL_SLAM_EFFECT = {**GOLEM_SLAM_EFFECT, "shake": {"amplitude": 8, "duration": 0.32, "frequency": 20}}
# 충격파 고리 그림: 반지름 r0 칸부터 step 칸마다 한 장 (ring_00.png ~), 원본 픽셀 (assets/concepts/sentinel/build_shockwave.py)
SENTINEL_RING = {"dir": SENTINEL_IMAGE_DIR / "ring", "r0": 0.5, "step": 0.25, "frames": 23}
# 몸 그림 (방향·동작별 가로 시트, 왼쪽은 오른쪽을 뒤집음). 그림이 없는 동작은 임시 도형.
SENTINEL_SPRITE_SIZE = 96  # 원본 프레임 크기 (정사각)
SENTINEL_SPRITE_FOOT_MARGIN = 21  # 프레임 아래 투명 줄 (발 밑 아래)
SENTINEL_SPRITE_HEAD = 56  # 발 밑에서 머리 꼭대기까지 (원본 픽셀, 체력 막대 자리)
# 동작(sentinel.pose 의 이름) → 시트와 구간. 구간 (진행도 시작, 끝, 첫 장, 끝 장): 그 진행도 동안 첫 장에서 끝 장으로 (거꾸로도).
# 시트 (assets/concepts/sentinel/sheet_plan.json): idle 4, walk 8, crash 8, death 8, kneel 5,
#   thrust 6 (0~2 창을 당겨 몸을 비틂 · 3 깊게 내디뎌 끝까지 뻗음 · 4~5 한 걸음에 거둠),
#   charge 21 (0~4 돌진 자세로 웅크림 · 5~10 발을 딛은 채 어깨를 낮추고 몸을 뒤로 실어 용수철처럼 웅크림 · 11~16 다리를 굴러 달림 · 17~20 멈춰 섬),
#   slam 13 (0~4 웅크려 방패 밑을 잡음 · 5~8 방패를 세로로 버겁게 들어 올림(8 = 머리 위) · 9~12 내리꽂음(12 = 찍은 자세))
# 2026-11-21 사용자: 임팩트가 없음 → 당기기·들기는 천천히, 찌르기·내리꽂기는 순식간에, 꼭대기에서 버티며 떪
# 같은 날 사용자: 찌르기 전에 두 번 버벅임·창을 들며 짧게 찌름 → 사이 동작 없이 당김 → 뻗은 자세로 한 번에 (몸 실림·섬광이 받침),
#   돌진 전에 멈춰 있음 → 준비 동작 (발을 구르지 않고 딛은 채 몸을 뒤로 실음), 방패를 가로로 들어 무게감이 없음 → 세로로 두 손으로 들어 내리꽂음
SENTINEL_ANIMS = {
    "idle": {"sheet": "idle", "segments": ((0.0, 1.0, 0, 3),)},
    "walk": {"sheet": "walk", "segments": ((0.0, 1.0, 0, 7),)},
    "thrust_in": {"sheet": "thrust", "segments": ((0.0, 0.7, 0, 2), (0.7, 1.0, 2, 2))},  # 당긴 채 발을 딛고 버팀
    "thrust_out": {"sheet": "thrust", "segments": ((0.0, 0.45, 3, 3), (0.45, 1.0, 4, 5))},  # 뻗은 채 멈칫 → 거둠
    "charge_in": {"sheet": "charge", "segments": ((0.0, 0.25, 0, 4), (0.25, 1.0, 5, 10))},  # 웅크림 → 몸을 뒤로 실어 모음
    "charge_run": {"sheet": "charge", "segments": ((0.0, 1.0, 11, 16),)},
    "charge_out": {"sheet": "charge", "segments": ((0.0, 1.0, 17, 20),)},
    "slam_up": {"sheet": "slam", "segments": ((0.0, 0.18, 0, 4), (0.18, 0.3, 4, 4), (0.3, 0.72, 5, 8),
                                              (0.72, 0.93, 8, 8), (0.93, 1.0, 9, 12))},
    # 다음 찍기까지: 찍은 자세로 버팀 → 다시 버겁게 들어 올림 → 머리 위에서 떪 → 순식간에 내리꽂음
    "slam_again": {"sheet": "slam", "segments": ((0.0, 0.2, 12, 12), (0.2, 0.6, 12, 9), (0.6, 0.92, 8, 8),
                                                 (0.92, 1.0, 9, 12))},
    "slam_end": {"sheet": "slam", "segments": ((0.0, 1.0, 12, 12),)},
    "crash": {"sheet": "crash", "segments": ((0.0, 1.0, 0, 7),)},  # 방패가 기울어 바닥에 떨어짐
    "regain": {"sheet": "crash", "segments": ((0.0, 1.0, 7, 0),)},  # 거꾸로: 방패를 다시 세움
    "dormant": {"sheet": "kneel", "segments": ((0.0, 1.0, 4, 4),)},  # 방패 뒤에 무릎 꿇음
    "wake": {"sheet": "kneel", "segments": ((0.0, 1.0, 4, 0),)},
    "death": {"sheet": "death", "segments": ((0.0, 1.0, 0, 7),)},
}
# 임팩트 연출 (원본 픽셀·초). tremble_frames: (동작 이름 앞부분, 장) 에서 좌우로 떪
SENTINEL_IMPACT = {"lunge_time": 0.16, "lunge_px": 6.0, "squash_time": 0.18, "squash": 0.12, "tremble_px": 1.0,
                   "tremble_frames": {("slam", 8)}, "run_cycle": 0.36,  # 찌르기는 떨지 않음 (같은 날 사용자: 발을 동동 구름)
                   "trail_every": 0.05, "trail_life": 0.25}
# 창끝 섬광 (찌른 순간, 방향별로 돌린 판). 자리 = 발 칸 가운데에서 (칸 x, 발 칸 바닥에서 칸 y)
SENTINEL_THRUST_FLASH = {v: {"path": SENTINEL_IMAGE_DIR / f"thrust_flash_{v}.png", "frame_size": 48, "columns": 6,
                             "frames": 6, "fps": 24, "on_top": True,
                             "shake": {"amplitude": 3, "duration": 0.12, "frequency": 28}}
                         for v in ("east", "west", "north", "south")}
SENTINEL_THRUST_TIP = {"east": (1.3, 0.7), "west": (-1.3, 0.7), "north": (0.0, 1.6), "south": (0.0, -0.4)}
SENTINEL_DUST_EFFECT = {"path": SENTINEL_IMAGE_DIR / "dust_puff.png", "frame_size": 32, "columns": 6, "frames": 6,
                        "fps": 18, "shake": {"amplitude": 2, "duration": 0.06, "frequency": 30}}
SENTINEL_SLAM_CRACK_EFFECT = {k: v for k, v in GOLEM_STOMP_EFFECT.items() if k != "shake"}  # 골렘 발 구르기 갈라짐을 작게
SENTINEL_SLAM_CRACK_EFFECT["draw_tiles"] = 3
SENTINEL_CRASH_ANIM_TIME = 0.6  # 초. 벽 충돌·기절 때 방패가 떨어지는 동작 (그 뒤 마지막 장 유지)
SENTINEL_DEATH_ANIM_TIME = 1.4  # 초. 쓰러지는 동작 (그 뒤 옅어지며 사라짐)

# ---------------------------------------------------------------------------
# 녹슨 곡괭이꾼 (2026-11-30 사용자 결정: 1×1칸, 패링당할 때만 경직, 아래 수치는 Claude 제안값 [시험용 임시값]).
# game/enemies/miner.py. 공격이 세지만 준비가 크고, 바닥을 찍으면 박힌 곡괭이를 뽑느라 한참 끙끙댄다 (반격 빈틈).
MINER_MAX_HP = 180
MINER_BODY = (1, 1)
MINER_MOVE_SPEED = 1.3  # 칸/초. 무거운 곡괭이를 들고 걸음
MINER_REST_TIME = 1.2  # 초. 행동 사이 쉼
MINER_HIT_FLASH_TIME = 0.1
MINER_RESPAWN_TIME = 5.0  # 초 (시험용, 다른 몬스터와 같음)
MINER_WAKE_TIME = 0.8
MINER_AFTER_WAKE_REST = 0.3
MINER_DEATH_TIME = 2.0  # 초. 쓰러져 사라질 때까지
MINER_DEATH_ANIM_TIME = 1.2
MINER_PARRY_STAGGER = 0.6  # 초. 패링당하면 공격이 끊기고 경직 (박히지 않음)
# ① 힘껏 내려찍기 (노랑: 패링 불가, 회피로 피함). 준비 동안 주인공 쪽으로 돌다가 track 초가 지나면 방향 고정.
#   범위: 몸 앞 depth 칸 × 1줄 (좁고 긴 곡괭이 궤적), 벽 너머 제외. 찍으면 명중과 상관없이 곡괭이가 박힘.
MINER_SLAM = {"windup": 1.15, "track": 0.8, "depth": 2, "damage": 30, "cooldown": 2.5, "weight": 0.6}
# ② 달려 찍기 (빨강: 패링 가능). 어깨 뒤로 들어 준비 → 방향 고정하고 최대 tiles 칸 달림 → 짧은 예고(strike) 뒤 찍음.
#   주인공이 앞 reach 칸 안에 들거나, 다음 칸이 막히거나(벽·몬스터·주인공), 다 달리면 멈춰 그 자리에서 찍음.
#   거리 min~max, 주인공이 그 축에서 옆으로 lateral 칸 안일 때 씀. 패링당하면 경직 (박히지 않음), 아니면 박힘.
MINER_RUN = {"windup": 0.7, "speed": 6.0, "tiles": 3, "strike": 0.2, "depth": 2, "damage": 22,
             "min": 2, "max": 6, "lateral": 1, "cooldown": 5.0}
# ③ 크게 가로 휘두르기 (빨강: 패링 가능). 몸 앞 1칸 × 가로 3칸, 돌지 않음, 박히지 않음, 후딜 recover.
MINER_SWEEP = {"windup": 0.8, "damage": 16, "recover": 1.1, "width": 3, "cooldown": 2.5, "weight": 0.4}
# ④ 박힌 곡괭이 뽑기: pull 초 동안 끙끙 (이동·방향 전환·공격 없음, 모든 방향에서 맞음, 맞아도 시간이 그대로)
#   → 뽑힘·반동 release 초. 기절해도 박힌 상태가 남아 기절이 끝나면 남은 시간만큼 마저 뽑음.
MINER_STUCK = {"pull": 2.8, "release": 0.55, "tug_cycle": 2.8}  # 한 주기 = 뽑기 시간 (같은 날 사용자: 끙끙대다 돌아올 때 버벅임 → 주기가 박힌 자세로 끝난 순간 뽑기 시작), 뽑기 0.3 → 0.55초  # 한 번 당기는 주기 (다시 잡음 → 천천히 체중을 실음 → 버팀 → 숨 돌림)
MINER_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "miner"
BURN_BODY_MINER = (16, 36)
MINER_SPRITE_SIZE = 128  # 원본 프레임 (정사각, assets/concepts/miner/build_miner_sheets.py 가 맞춘 캔버스)
MINER_SPRITE_FOOT_MARGIN = 24  # 프레임 아래 투명 줄 (발 밑 아래)
MINER_SPRITE_HEAD = 56  # 발 밑에서 머리 꼭대기까지 (원본 픽셀, 체력 막대 자리)
# 동작 시트 (assets/concepts/miner/sheet_plan.json, PixelLab). 장 번호:
#   idle 4 · walk 6 · slam 13 (0~6 곡괭이를 머리 위로 들어 올림 · 7~11 내리침(9 잔상) · 12 바닥에 박힌 자세)
#   run 17 (0~6 어깨 뒤로 들고 몸을 숙임 · 7~12 달리기 · 13~16 내리찍어 박힘)
#   sweep 18 (세 방향 같은 구성: 0~3 허리 옆으로 뺌 · 4~6 깊게 비틂 · 7~8 휘두름 · 9 맞는 순간 · 10~13 휘두른 자세로 쏠림 · 14~17 제자리에서 다시 세움)
#   pull 16 (0~4 다시 잡기 · 5~7 뒤로 젖혀 버팀 · 8~12 숨 고르기 · 13~15 다시 쥠) · release 7 (뽑아 들고 일어섬) · death 7
MINER_ANIMS = {
    "idle": {"sheet": "idle", "segments": ((0.0, 1.0, 0, 3),)},
    "walk": {"sheet": "walk", "segments": ((0.0, 1.0, 0, 5),)},
    # 힘껏 내려찍기 준비: 천천히 들어 올림 → 머리 위에서 힘을 모음 → 끝에 순식간에 내리침 (찍는 순간 = 준비 끝)
    "slam_in": {"sheet": "slam", "segments": ((0.0, 0.5, 0, 6), (0.5, 0.86, 6, 6), (0.86, 1.0, 7, 11))},
    "slam_hit": {"sheet": "slam", "segments": ((0.0, 1.0, 12, 12),)},
    "run_in": {"sheet": "run", "segments": ((0.0, 1.0, 0, 6),)},
    "run": {"sheet": "run", "segments": ((0.0, 1.0, 7, 12),)},
    "run_hit": {"sheet": "run", "segments": ((0.0, 0.95, 13, 15), (0.95, 1.0, 16, 16))},
    # 휘두르기 (같은 날 사용자: 임팩트가 없음): 크게 뺐다 → 힘을 모으며 떪 → 순식간에 휘두름 → 맞는 순간(히트스톱) → 곡괭이 무게에 끌려감
    # 18장 (같은 날 사용자: 준비·마무리 장 늘리기 → 제자리걸음 지적으로 내딛기 뺌): 0~3 뺌 · 4~6 깊게 비틂 · 7~8 휘두름 · 9 맞는 순간 ·
    #   10~13 휘두른 자세로 곡괭이 무게에 쏠림(코드가 몸을 앞으로 밀었다 돌림) · 14~17 제자리에서 곡괭이를 다시 세움
    "sweep_in": {"sheet": "sweep", "segments": ((0.0, 0.45, 0, 3), (0.45, 0.7, 4, 6), (0.7, 0.88, 6, 6), (0.88, 1.0, 7, 8))},
    "sweep_out": {"sheet": "sweep", "segments": ((0.0, 0.1, 9, 9), (0.1, 0.55, 10, 13), (0.55, 1.0, 14, 17))},
    # 박힌 곡괭이 당기기 한 주기 (같은 날 사용자: 천박함 → 진짜 광부처럼): 자루를 비틀어 헐겁게 → 천천히 체중을 실어 젖힘 → 버티며 떪 → 힘을 뺌
    # 16장 (같은 날 사용자: 디테일 부족): 0~4 다시 잡기(웅크려 손을 내려 쥠) · 5~7 젖혀 버팀(떪) · 8~12 숨 고르기(자루에 기대 어깨 들썩) · 13~15 다시 쥠
    #   측면은 숨 고르기 대신 8~15 천천히 힘을 풀며 원래 자세로 (숨 고르기 장은 곡괭이 너머로 걸어 나가 제자리걸음처럼 보였음)
    "stuck": {"sheet": "pull", "segments": ((0.0, 0.22, 0, 4), (0.22, 0.5, 5, 7), (0.5, 0.78, 8, 12), (0.78, 1.0, 13, 15))},
    "stuck_stun": {"sheet": "pull", "segments": ((0.0, 1.0, 0, 0),)},  # 박힌 채 기절
    "release": {"sheet": "release", "segments": ((0.0, 1.0, 0, 6),)},
    "stagger": {"sheet": "sweep", "segments": ((0.0, 1.0, 13, 13),)},  # (휘두른 뒤 쏠린 자세)  # 패링당해 휘청 (임시: 휘두른 뒤 자세 + 흔들림)
    "stun": {"sheet": "sweep", "segments": ((0.0, 1.0, 13, 13),)},  # 기절 (임시: 같은 자세 + 별)
    "dormant": {"sheet": "pull", "segments": ((0.0, 1.0, 0, 0),)},  # 박아 둔 곡괭이에 기대 웅크림
    "wake": {"sheet": "release", "segments": ((0.0, 1.0, 0, 6),)},  # 곡괭이를 뽑아 들고 일어섬
    "death": {"sheet": "death", "segments": ((0.0, 1.0, 0, 6),)},
}
MINER_SLAM_EFFECT = {**GOLEM_SLAM_EFFECT, "shake": {"amplitude": 7, "duration": 0.3, "frequency": 20}}
MINER_RUN_SLAM_EFFECT = {**GOLEM_SLAM_EFFECT, "shake": {"amplitude": 5, "duration": 0.22, "frequency": 22}}
# 가로 휘두르기 궤적 (2026-11-30 사용자: 임팩트가 없음): 공격 칸을 가로지르는 반달 궤적 (assets/concepts/miner/build_miner_vfx.py).
#   정면·측면은 인물 위, 후면은 몸 뒤(먼 쪽)라 바닥 쪽에 그림. 자리는 몸 가운데 허리 (칸).
MINER_SWEEP_ARC = {v: {"path": PROJECT_ROOT / "assets" / "images" / "miner" / f"sweep_arc_{v}.png", "frame_size": 160,
                       "columns": 8, "frames": 8, "fps": 30, "on_top": v != "north",
                       "shake": {"amplitude": 4, "duration": 0.14, "frequency": 26}}
                   for v in ("south", "east", "north")}
MINER_SWEEP_ARC["west"] = {**MINER_SWEEP_ARC["east"], "path": PROJECT_ROOT / "assets" / "images" / "miner" / "sweep_arc_west.png"}
MINER_SWEEP_ARC_Y = 0.55  # 발 칸 바닥에서 허리까지 (칸)
# 임팩트 (원본 픽셀·초): 맞는 순간 잠깐 멈춤(히트스톱), 휘두른 뒤 곡괭이 무게에 몸이 앞으로 끌려감, 힘을 모으거나 버틸 때 떪
MINER_IMPACT = {"hitstop": 0.08, "drag_px": 4.0, "drag_time": 0.55, "tremble_px": 1.0}
MINER_DUST_EFFECT = {**SENTINEL_DUST_EFFECT, "shake": None}
MINER_PICK_TIP = {"east": (1.12, -0.28), "west": (-1.12, -0.28), "north": (-0.1, -0.3), "south": (-0.06, -0.8)}  # 박힌 곡괭이 끝 (발 칸 가운데에서, 칸)
COLOR_MINER = {"cloth": (112, 66, 48), "edge": (38, 28, 30), "helmet": (96, 86, 82), "eye": (230, 160, 60),
               "handle": (110, 74, 50), "iron": (118, 92, 80), "rust": (150, 74, 44)}
# 테스트용: 이 종류는 다가가도 때려도 깨어나지 않음 (피해만 받음).
# ~~(2026-11-30 사용자: 곡괭이꾼만 시험하게 이전 몬스터들은 어그로를 끔) ("golem", "spider", "sentinel")~~
# → 같은 날 1스테이지를 만들며 모두 다시 켬 (스테이지 방에 모든 몬스터가 나옴)
AGGRO_DISABLED_KINDS: tuple[str, ...] = ()

# ---------------------------------------------------------------------------
# 함정 (2026-11-29 사용자 결정, 수치는 [시험용 임시값]). game/combat/traps.py. 주인공만 맞고 몬스터는 안 맞음.
# 가시 함정 (맵 글자 `^`, 바닥 1칸): 쉼 → 예고(끝이 삐죽, 덜컹) → 솟음 → 들어감을 반복. 솟아 있는 동안 그 칸에 있으면 맞음
#   (한 번 솟을 때 한 번). 점프(공중)·회피 무적으로 피함. 이웃한 가시는 offset 만큼 박자를 어긋나게 (칸 (열+행) 짝홀).
TRAP_SPIKE = {"rest": 1.6, "warn": 0.6, "up": 0.6, "retract": 0.2, "damage": 15, "offset": 1.5}
# 도끼 함정 (맵 글자 `A` = 축 칸): 천장에 매달린 진자 도끼가 축 칸을 가운데로 세로 (2 × reach + 1)칸을 위아래로 왕복 (period 초에 한 번).
#   (같은 날 사용자: ~~가로 3칸 좌우~~ → 위아래로 원근감 있게, 범위 2배 → 7칸, 거리가 늘어 2.0 → 2.6초)
#   날이 지나는 칸에 있으면 맞고 세로줄 옆으로 knock 칸 튕겨 남 (날이 그 칸을 지나는 동안 한 번). 회피 무적으로만 피함 (점프로는 못 넘음).
TRAP_AXE = {"period": 2.6, "reach": 3, "damage": 20, "knock": 1, "knock_time": 0.15}
TRAP_IMAGE_DIR = PROJECT_ROOT / "assets" / "images" / "traps"
# 박자 물결 (2026-11-30 1스테이지 미로, [제안]): 칸 (col + row) 하나마다 이만큼(초) 늦게 작동 → 줄지어 놓은 화살·불길·도끼가 차례로
TRAP_WAVE = {"arrow": 0.25, "flame": 0.25, "axe": 0.35, "crusher": 0.45, "saw": 0.6}
# 옆벽 함정 그림 (PixelLab 48×48, 오른쪽을 향함): 오른쪽 visible 픽셀만 잘라 벽 가장자리에서 protrude 픽셀 바닥 쪽으로 나오게 (원본 픽셀)
TRAP_SIDE_MOUNT = {"grate": {"size": (48, 48), "visible": 22, "protrude": 18, "lift": 0},
                   "slit": {"size": (48, 48), "visible": 20, "protrude": 16, "lift": 0}}
# 함정 2차 (2026-11-30 사용자 결정: 네 가지, 주인공만 맞음. 수치는 Claude 제안 [시험용 임시값])
# ① 화살 발사 벽 `L`: 주기 period 초 중 마지막 warn 초 예고(구멍 번쩍·앞길 옅은 빨강) → 화살 초당 speed 칸, 최대 range 칸. 패링 가능(빨강)
TRAP_ARROW = {"period": 2.5, "warn": 0.5, "speed": 10.0, "range": 12, "damage": 12}
# ② 굴러오는 바위 `K`(구멍, 벽 칸): ~~압력판 `O` 를 밟으면~~ interval 초마다 rumble 초 떨며 예고 → 초당 speed 칸, 가로 width 칸.
#   (2026-12-01 사용자: 누르면 내려오지 말고 3초마다 계속) 길이 길면 여러 개가 동시에 굴러감. 회피로 통과(노랑)
#   맞으면 피해·길 옆으로 knock 칸. 벽에 부딪혀 부서짐
TRAP_BOULDER_RUMBLE_SHAKE = {"amplitude": 3, "duration": 0.6, "frequency": 18}
TRAP_BOULDER_ROLL_SHAKE = {"amplitude": 2, "duration": 0.12, "frequency": 20}
TRAP_BOULDER = {"rumble": 0.6, "speed": 6.0, "width": 3, "damage": 25, "knock": 2, "knock_time": 0.18, "interval": 3.0}
TRAP_BOULDER_AHEAD = 3  # 굴러가는 바위 앞쪽 이만큼 줄만 진한 노랑 예고 (나머지 길은 옅게)
# ③ 불길 분출구 `F`(벽 칸): 쉼 → 예고(연기·불티) → 열린 쪽 length 칸 불기둥. 회피(노랑). 맞으면 피해 + 불이 붙음
TRAP_FLAME = {"rest": 1.8, "warn": 0.7, "burn": 1.0, "length": 3, "damage": 10}
# ④ ~~전기 기둥 `T` 한 쌍: 쉼 → 예고 → 사이 칸 번개 띠~~ → 테슬라 코일 한 쌍 (2026-11-30 사용자 결정): `T` 코일이 `=` 레일을 따라
#   초당 speed 칸으로 왕복(끝에서 pause 초 멈춤), 두 코일 사이 번개가 항상 이어져 방을 쓸고 지나감. 점프로만 넘음(하늘색).
#   번개 줄이 칸 가운데에서 half 칸 안에 있을 때 그 줄을 덮음 (점프 체공 약 0.43초 > 2 × half / speed = 0.25초).
#   끝에서 멈추면 끝 줄을 덮는 시간이 2 × half / speed + pause 로 늘어 점프로 못 넘으므로 pause 는 0 (바로 돌아섬)
# 함정 3차 (2026-12-04 사용자 결정: 내려찍는 천장 블록 `X`·돌아다니는 톱날 `Z`·무너지는 바닥 `V`, 모두 주인공만, 피하는 법은 타이밍·자리). [제안]
TRAP_CRUSHER = {"rest": 1.4, "warn": 0.8, "drop": 0.12, "hold": 0.5, "rise": 0.7, "hit_window": 0.15, "damage": 25,
                "lift": 1.1}  # lift: 올라가 있을 때 블록이 바닥에서 뜬 높이 (칸)
TRAP_CRUSHER_SHAKE = {"amplitude": 3, "duration": 0.15, "frequency": 22}
TRAP_SAW = {"speed": 3.0, "spin": 900.0, "damage": 15, "knock": 1, "knock_time": 0.15}  # speed 칸/초, spin 도/초
TRAP_CRUMBLE = {"crack": 0.55, "hole": 3.5, "mend": 0.5, "damage": 15}  # 밟고 crack 초 뒤 무너짐, hole 초 뒤 메우기 시작
# 떨어짐 (같은 날 사용자: 떨어지면 바로 사라져 떨어진 느낌이 나게): time 초 동안 구멍 가운데로 작아지며 빨려 들어가 사라짐
# → 무너지는 바닥 밖 마지막 칸에 다시 나타나 guard 초 무적(깜빡임)
TRAP_CRUMBLE_FALL = {"time": 0.55, "guard": 0.8}
TRAP_TESLA = {"speed": 3.5, "pause": 0.0, "half": 0.25, "damage": 15}  # speed 2 → 3.5 (2026-12-01 사용자: 너무 느려 피하기 힘듦)
# 함정 2차 그림 다시 (2026-11-30 사용자: 불이 땅에서 나옴·불 퀄, 바위 퀄·굴러가는 게 어색, 번개가 위에서 나옴)
# 불줄기 flame_jet.png: PixelLab 이펙트, 오른쪽으로 뿜음 (게임이 방향마다 돌림). nozzle = 프레임 안 분출구 자리 (원본 픽셀)
TRAP_FLAME_JET = {"frame": (134, 56), "frames": 8, "fps": 14, "nozzle": (9, 28), "grow": 0.1, "fade": 0.18,
                  "mouth": 0.3}  # mouth: 분출구를 벽 칸 가운데에서 열린 쪽으로 옮기는 칸 수 (벽 앞면)
# 바위 boulder_roll_v/h.png: 3D 로 계산한 16장 (v = 보는 사람 쪽으로 굴러옴, h = 오른쪽으로). 반대 방향은 거꾸로 재생
TRAP_BOULDER_SPRITE = {"frame": 96, "frames": 16, "hole_scale": 0.34, "mouth_scale": 0.6, "emerge": 0.15}
# 테슬라 코일 카트 tesla_front.png / tesla_side.png (32×49 × 8, 같은 날 사용자: 카트가 기울어 굴러가는 느낌이 없음·코일이 너무 큼·
#   번개가 카트에서 나옴): 위아래로 가면 앞에서 본 수레, 좌우로 가면 옆에서 본 수레. 간 거리 px_per_cycle 픽셀마다 바퀴 그림 frames 장이
#   한 바퀴 돌고(살 90°), tie_px 마다 침목을 넘으며 1 픽셀 덜컹. 꼭대기 고리(top: 그림 아래에서)는 둘레 잔 방전.
#   ~~방전은 고리에서 짝 쪽 바닥으로 내리꽂혀 바닥을 타고 흐름~~ (같은 날 사용자: 뚝 떨어져 어색 → 코일을 낮춤(49 → 38) → 그래도 어색)
#   sink 만큼 그림을 칸 아래로 내림 (원본 픽셀)
#   (같은 날 사용자: 여전히 오줌 발사처럼 내려꽂음, 전면 수정 OK → 번개는 밑동 방전 구(ball: 그림 가운데에서 x, 아래에서 y) 사이를
#    살짝(sag) 처지며 곧게 이음, 고리는 둘레 잔 방전만. glow_floor: 바닥 빛 높이)
TRAP_TESLA_SPRITE = {"frame": (32, 38), "frames": 8, "top": 31, "sink": -6, "ball": (10.5, 16), "sag": 4, "glow_floor": 3,
                     "tile_px": 32, "px_per_cycle": 7.85, "tie_px": 8}
TRAP_SPIKE_SPRITE = (32, 48)  # 가시 그림 한 장 (원본, 아래 32×32 가 칸, 위는 솟는 가시 자리)
# 도끼 그림 (원본). axe.png = 자루만 (64 × ROD_ROWS, 위 가운데가 축 고리, 아래 끝이 쇠테).
# axe_blade.png = 날 (2026-11-30 사용자: 입체감이 없음, 2.5D → 각도·모양이 이상함): 세운 양날 도끼 머리를 입체로 계산해 세로축 40° 돌린 한 장.
#   흔들림 기울기는 비틀려 보여 뺌 (FRAMES 1). 허브가 프레임 (HUB) 자리. build_traps.py 와 같은 값.
TRAP_AXE_SPRITE = (64, 113)
TRAP_AXE_ROD_ROWS = 113
TRAP_AXE_BLADE_FRAME = (44, 48)
TRAP_AXE_BLADE_HUB = (22, 24)  # 프레임 왼쪽 위에서 허브까지
TRAP_AXE_BLADE_FRAMES = 1
TRAP_AXE_ROD_JOIN = 16  # 자루 아래 끝(쇠테)을 허브 위 이만큼(원본 픽셀)에 — 날 그림의 자루 끝과 겹치게
# 원근: 축은 날이 지나는 줄 가운데 위 LENGTH 칸 높이(천장). 날은 바닥 SWEEP_HEIGHT 칸 높이를 스치고 양 끝에서 떠오름.
#   화면에서 날 = 행 + 높이, 자루는 축에서 날까지 늘어나고 줄어듦 (아래로 오면 길고 크게, 위로 가면 짧고 작게: 크기 1 ± PERSPECTIVE)
TRAP_AXE_LENGTH = 5.0  # 칸
TRAP_AXE_SWEEP_HEIGHT = 0.35  # 칸
TRAP_AXE_PERSPECTIVE = 0.35  # 같은 날 사용자: 원근감이 약함 → 0.22 → 0.35
TRAP_AXE_TRAIL = ((0.10, 0.18), (0.05, 0.32))  # 날 잔상 (몇 초 전 자리, 불투명도) — 빠르게 지나갈 때 위아래로 움직임이 읽히게

