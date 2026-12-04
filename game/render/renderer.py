"""pico2d 그리기 함수 래퍼.

장면(scene)은 pico2d 를 직접 호출하지 않고 Renderer 를 통해 그린다.
Renderer 는 pico2d.open_canvas() 이후에 생성해야 한다 (폰트 로드 때문).
"""
from __future__ import annotations

import math
import os

import pico2d

from game import config
from game.world.grid import Grid

Color = tuple[int, int, int]

# pico2d 패키지에 포함된 기본 폰트 (한글 지원)
_DEFAULT_FONT_PATH = os.path.join(
    os.path.dirname(pico2d.__file__), "data", "ConsolaMalgun.ttf"
)


class Renderer:
    def __init__(self, screen_width: int, screen_height: int, font_size: int = 18) -> None:
        self.screen_width = screen_width
        self.screen_height = screen_height
        self._font = self._load_font(font_size)
        self._font_size = font_size
        self._fonts: dict[int, object] = {font_size: self._font}  # 글자 크기별 글꼴
        self._images: dict[str, pico2d.Image | None] = {}
        # 도트 그래픽이 흐려지지 않도록 확대·축소 시 가장 가까운 픽셀을 쓴다.
        # 이 힌트는 이후에 만드는 텍스처(이미지)에 적용된다.
        pico2d.SDL_SetHint(pico2d.SDL_HINT_RENDER_SCALE_QUALITY, b"0")

    @staticmethod
    def _load_font(size: int):
        """기본 폰트를 불러온다. 실패해도 게임은 계속 실행한다 (글자만 생략)."""
        try:
            return pico2d.load_font(_DEFAULT_FONT_PATH, size)
        except (IOError, OSError):
            print(f"WARNING: 폰트를 불러오지 못했습니다: {_DEFAULT_FONT_PATH}")
            return None

    # ----- 기본 도형 -----
    def fill_screen(self, color: Color) -> None:
        r, g, b = color
        pico2d.draw_rectangle(
            0, 0, self.screen_width - 1, self.screen_height - 1, r, g, b, filled=True
        )

    def fill_rect(self, left: float, bottom: float, right: float, top: float, color: Color) -> None:
        """[left, right) x [bottom, top) 영역을 채운다."""
        r, g, b = color
        pico2d.draw_rectangle(left, bottom, right - 1, top - 1, r, g, b, filled=True)

    def fill_shade(self, left: float, bottom: float, right: float, top: float, alpha: float) -> None:
        """[left, right) x [bottom, top) 영역을 검게 alpha(0~1)만큼 덮는다 (뒤가 비치는 그림자).
        pico2d 사각형은 투명도가 없어 1×1 검은 그림(effects/shade_pixel.png)을 늘려 비치게 그린다."""
        image = self._image(str(config.EFFECT_IMAGE_DIR / "shade_pixel.png"))
        if image is None:
            return
        image.opacify(max(0.0, min(1.0, alpha)))
        image.composite_draw(0, "", (left + right) / 2, (bottom + top) / 2, right - left, top - bottom)
        image.opacify(1.0)

    def fill_mist(self, left: float, bottom: float, right: float, top: float, alpha: float) -> None:
        """[left, right) x [bottom, top) 영역을 희게 alpha(0~1)만큼 덮는다 (뒤가 비치는 김·증기).
        1×1 흰 그림(effects/mist_pixel.png)을 늘려 비치게 그린다 (fill_shade 와 같은 방법)."""
        image = self._image(str(config.EFFECT_IMAGE_DIR / "mist_pixel.png"))
        if image is None:
            return
        image.opacify(max(0.0, min(1.0, alpha)))
        image.composite_draw(0, "", (left + right) / 2, (bottom + top) / 2, right - left, top - bottom)
        image.opacify(1.0)

    def fill_glow(self, left: float, bottom: float, right: float, top: float, alpha: float) -> None:
        """[left, right) x [bottom, top) 영역을 푸른 빛으로 alpha(0~1)만큼 덮는다 (번개 둘레 번짐, 2026-11-20).
        1×1 푸른 그림(effects/glow_pixel.png)을 늘려 비치게 그린다 (fill_shade 와 같은 방법)."""
        image = self._image(str(config.EFFECT_IMAGE_DIR / "glow_pixel.png"))
        if image is None:
            return
        image.opacify(max(0.0, min(1.0, alpha)))
        image.composite_draw(0, "", (left + right) / 2, (bottom + top) / 2, right - left, top - bottom)
        image.opacify(1.0)

    def fill_void(self, left: float, bottom: float, right: float, top: float, alpha: float) -> None:
        """[left, right) x [bottom, top) 영역을 보라빛으로 alpha(0~1)만큼 덮는다 (검은 번개 둘레 번짐, 2026-12-04).
        1×1 보라 그림(effects/void_pixel.png)을 늘려 비치게 그린다 (fill_glow 와 같은 방법)."""
        image = self._image(str(config.EFFECT_IMAGE_DIR / "void_pixel.png"))
        if image is None:
            return
        image.opacify(max(0.0, min(1.0, alpha)))
        image.composite_draw(0, "", (left + right) / 2, (bottom + top) / 2, right - left, top - bottom)
        image.opacify(1.0)

    def fill_plasma(self, left: float, bottom: float, right: float, top: float, alpha: float) -> None:
        """분홍빛 번짐 (플라즈마, 2026-12-04). 1×1 그림(effects/plasma_pixel.png)을 늘려 비치게 그린다."""
        image = self._image(str(config.EFFECT_IMAGE_DIR / "plasma_pixel.png"))
        if image is None:
            return
        image.opacify(max(0.0, min(1.0, alpha)))
        image.composite_draw(0, "", (left + right) / 2, (bottom + top) / 2, right - left, top - bottom)
        image.opacify(1.0)

    def draw_line(self, x1: float, y1: float, x2: float, y2: float, color: Color) -> None:
        r, g, b = color
        pico2d.draw_line(x1, y1, x2, y2, r, g, b)

    def draw_text(self, x: float, y: float, text: str, color: Color, size: int | None = None) -> None:
        """(x, y) 를 왼쪽·세로 중앙 기준으로 글자를 그린다. size 를 주면 그 크기 글꼴 (처음 쓸 때 불러 둠)."""
        size = size or self._font_size
        if size not in self._fonts:
            self._fonts[size] = self._load_font(size)
        font = self._fonts[size]
        if font is not None:
            font.draw(x, y, text, color)

    @staticmethod
    def text_width(text: str, size: int) -> float:
        """글자 폭 어림 (기본 글꼴 Consolas 계열: 영문·숫자 한 글자가 크기의 약 0.55 배). 가운데 맞추기용."""
        return len(text) * size * 0.55

    def draw_text_centered(self, cx: float, cy: float, text: str, color: Color, size: int,
                           shadow: Color | None = None) -> None:
        """(cx, cy) 가운데에 글자를 그린다. shadow 를 주면 오른쪽 아래 1 픽셀에 그림자."""
        x = round(cx - self.text_width(text, size) / 2)
        if shadow is not None:
            self.draw_text(x + 1, cy - 1, text, shadow, size)
        self.draw_text(x, cy, text, color, size)

    # ----- 칸 격자 -----
    def draw_grid(self, grid: Grid, color: Color) -> None:
        left, bottom = grid.origin_x, grid.origin_y
        right, top = left + grid.width_px, bottom + grid.height_px
        for col in range(grid.cols + 1):
            x = min(left + col * grid.tile_size, right - 1)
            self.draw_line(x, bottom, x, top - 1, color)
        for row in range(grid.rows + 1):
            y = min(bottom + row * grid.tile_size, top - 1)
            self.draw_line(left, y, right - 1, y, color)

    def fill_tile(self, grid: Grid, col: float, row: float, color: Color, inset: int = 0) -> None:
        """칸 하나를 채운다. inset 만큼 안쪽으로 여백을 둔다."""
        left, bottom, right, top = grid.tile_to_pixel_rect(col, row)
        self.fill_rect(left + inset, bottom + inset, right - inset, top - inset, color)

    # ----- 이미지 -----
    def _image(self, path: str) -> pico2d.Image | None:
        """이미지를 처음 쓸 때 한 번만 불러와 보관한다.

        불러오지 못하면 경고를 한 번 출력하고 None 을 돌려준다 (그림만 생략).
        SDL 더미 비디오 드라이버(창 없는 스모크 테스트)에서는 렌더러가 없어 항상 실패한다.
        """
        if path not in self._images:
            try:
                self._images[path] = pico2d.load_image(path)
            except (IOError, OSError):
                print(f"WARNING: 이미지를 불러오지 못했습니다: {path}")
                self._images[path] = None
        return self._images[path]

    def draw_sprite_frame(
        self,
        path: str,
        frame_index: int,
        frame_width: int,
        frame_height: int,
        center_x: float,
        bottom: float,
        draw_width: int,
        draw_height: int,
        flip_horizontal: bool = False,
        opacity: float = 1.0,
    ) -> bool:
        """가로로 이어 붙인 스프라이트 시트에서 frame_index 번째 프레임을 그린다. 그림을 못 읽으면 False.
        opacity 가 1 보다 작으면 그만큼 비쳐 보이게 그린다 (잔상 등).

        (center_x, bottom) 은 그림의 아래 가운데 (발끝) 픽셀 좌표다.
        원본 프레임(frame_width × frame_height)을 draw_width × draw_height 로 확대해 그린다.
        확대는 nearest(가장 가까운 픽셀) 방식이고 정수 픽셀 위치에 그려 도트가 번지지 않게 한다.
        """
        image = self._image(path)
        if image is None:
            return False
        # pico2d 는 그림 중심 좌표를 받는다. 왼쪽 아래 모서리를 정수 픽셀에 맞춘 뒤 중심을 계산한다.
        x = round(center_x - draw_width / 2) + draw_width / 2
        y = round(bottom) + draw_height / 2
        left = frame_index * frame_width
        flip = "h" if flip_horizontal else ""
        if opacity < 1.0:
            image.opacify(max(0.0, opacity))
        image.clip_composite_draw(
            left, 0, frame_width, frame_height, 0, flip, x, y, draw_width, draw_height
        )
        if opacity < 1.0:
            image.opacify(1.0)
        return True

    def draw_image_centered(self, path: str, center_x: float, center_y: float, opacity: float = 1.0,
                            scale: float = 1.0) -> bool:
        """그림 한 장을 RENDER_SCALE × scale 배로 (center_x, center_y) 가운데에 그린다 (nearest).
        opacity 로 비쳐 보이게. 못 읽으면 False."""
        image = self._image(path)
        if image is None:
            return False
        w, h = round(image.w * config.RENDER_SCALE * scale), round(image.h * config.RENDER_SCALE * scale)
        if w <= 0 or h <= 0:
            return True
        x = round(center_x - w / 2) + w / 2
        y = round(center_y - h / 2) + h / 2
        if opacity < 1.0:
            image.opacify(max(0.0, opacity))
        image.composite_draw(0, "", x, y, w, h)
        if opacity < 1.0:
            image.opacify(1.0)
        return True

    def image_size(self, path: str) -> tuple[int, int]:
        """그림 크기 (원본 픽셀). 못 읽으면 (0, 0)."""
        image = self._image(path)
        return (image.w, image.h) if image is not None else (0, 0)

    def draw_image_at(self, path: str, left: float, top: float, scale: float = 1.0) -> bool:
        """그림 한 장을 왼쪽 위가 (left, top) 이 되게 RENDER_SCALE × scale 배로 그린다 (글자 그림처럼 왼쪽 맞춤). 못 읽으면 False."""
        image = self._image(path)
        if image is None:
            return False
        w, h = image.w * config.RENDER_SCALE * scale, image.h * config.RENDER_SCALE * scale
        return self.draw_image_centered(path, round(left) + w / 2, round(top) - h / 2, scale=scale)

    def draw_sheet_frame(
        self,
        path: str,
        frame_index: int,
        columns: int,
        frame_width: int,
        frame_height: int,
        center_x: float,
        center_y: float,
        draw_width: int,
        draw_height: int,
    ) -> bool:
        """여러 줄 스프라이트 시트(왼쪽 위부터 columns 개씩)에서 frame_index 번째 프레임을 그린다.

        (center_x, center_y) 는 프레임 가운데의 픽셀 좌표. 확대는 nearest, 정수 픽셀에 맞춘다. 그림을 못 읽으면 False.
        """
        image = self._image(path)
        if image is None:
            return False
        col, row = frame_index % columns, frame_index // columns
        left = col * frame_width
        bottom = image.h - (row + 1) * frame_height  # pico2d 는 그림 아래쪽부터 센다
        x = round(center_x - draw_width / 2) + draw_width / 2
        y = round(center_y - draw_height / 2) + draw_height / 2
        image.clip_composite_draw(left, bottom, frame_width, frame_height, 0, "", x, y, draw_width, draw_height)
        return True

    def draw_frame_rotated(
        self,
        path: str,
        frame_index: int,
        frame_width: int,
        frame_height: int,
        center_x: float,
        center_y: float,
        scale: int,
        angle_degrees: float,
        flip_horizontal: bool = False,
        visible_width: int | None = None,
        scale_y: float | None = None,
        opacity: float = 1.0,
    ) -> bool:
        """가로로 이어 붙인 시트의 frame_index 번째 프레임을, 프레임 가운데를 (center_x, center_y) 에 두고
        angle_degrees(반시계 +) 만큼 돌려 scale 배로 그린다 (draw_image_rotated 와 같은 규칙: 뒤집은 뒤 돌림).

        visible_width 를 주면 프레임 왼쪽부터 그 너비만 그린다 (나머지는 비움, 위치는 그대로).
        검 이펙트가 손잡이 쪽부터 칼끝 쪽으로 차오를 때 쓴다. scale_y 를 주면 세로(칼 폭 방향)는 그 배율로
        (원근으로 크게 그린 찌르기 칼처럼 칼 폭이 다를 때). 그림을 못 읽으면 False.
        """
        image = self._image(path)
        if image is None:
            return False
        width = frame_width if visible_width is None else max(0, min(frame_width, visible_width))
        if width <= 0:
            return True
        # 잘라 낸 부분의 가운데가 프레임 가운데에서 떨어진 만큼 (그림 x 방향) 화면에서 옮긴다
        shift = (width / 2 - frame_width / 2) * scale
        rad = math.radians(angle_degrees)
        direction = -1.0 if flip_horizontal else 1.0  # 뒤집으면 그림의 +x 가 화면 -x 쪽
        x = center_x + direction * shift * math.cos(rad)
        y = center_y + direction * shift * math.sin(rad)
        flip = "h" if flip_horizontal else ""
        if opacity < 1.0:
            image.opacify(max(0.0, opacity))
        image.clip_composite_draw(frame_index * frame_width, 0, width, frame_height, rad, flip,
                                  x, y, width * scale, frame_height * (scale if scale_y is None else scale_y))
        if opacity < 1.0:
            image.opacify(1.0)
        return True

    def draw_image_part(self, path: str, left: int, top: int, width: int, height: int,
                        center_x: float, center_y: float, draw_width: float, draw_height: float,
                        opacity: float = 1.0) -> bool:
        """그림의 (left, top) 에서 width × height 부분(위가 0)을 (center_x, center_y) 가운데에 draw 크기로 그린다 (nearest).
        진자 도끼처럼 자루만 늘이고 줄일 때 쓴다 (2026-11-29). 못 읽으면 False."""
        image = self._image(path)
        if image is None or draw_width < 1 or draw_height < 1:
            return image is not None
        bottom = image.h - top - height  # pico2d 는 그림 아래쪽부터 센다
        x = round(center_x - draw_width / 2) + round(draw_width) / 2
        y = round(center_y - draw_height / 2) + round(draw_height) / 2
        if opacity < 1.0:
            image.opacify(max(0.0, opacity))
        image.clip_composite_draw(left, bottom, width, height, 0, "", x, y, round(draw_width), round(draw_height))
        if opacity < 1.0:
            image.opacify(1.0)
        return True

    def draw_image_rotated(
        self,
        path: str,
        center_x: float,
        center_y: float,
        draw_width: int,
        draw_height: int,
        angle_degrees: float,
        flip_horizontal: bool = False,
        opacity: float = 1.0,
    ) -> None:
        """그림 한 장을 (center_x, center_y)를 중심으로 angle_degrees(반시계 +) 만큼 돌려 그린다.

        좌우 반전이 있으면 먼저 뒤집은 뒤 돌린다 (SDL 규칙). 확대는 nearest 방식이다.
        """
        image = self._image(path)
        if image is None:
            return
        flip = "h" if flip_horizontal else ""
        if opacity < 1.0:
            image.opacify(max(0.0, opacity))
        image.composite_draw(math.radians(angle_degrees), flip, center_x, center_y, draw_width, draw_height)
        if opacity < 1.0:
            image.opacify(1.0)
