"""공용 그리기 도구: 색상, 굵은 선, 한글 폰트"""
import ctypes
import math
import os
from pico2d import *
from sdl2.sdlttf import TTF_SizeUTF8

import raylogic as rl

AMBER = (255, 182, 39)
CYAN = (77, 208, 225)
BLOCK_COLOR = (255, 107, 107)
# 광원 번호별 빛 색 (바깥 빛, 가운데 심지). 광원이 여러 개면 빛마다 색이 다르다
BEAM_COLORS = [((255, 182, 39), (255, 240, 200)),      # 1번: 호박색
               ((255, 84, 196), (255, 214, 240)),      # 2번: 분홍
               ((120, 236, 96), (222, 255, 210))]      # 3번: 연두
PORTAL_COLORS = [(196, 120, 255), (90, 230, 160)]
KIND_COLOR = {'metal': (170, 180, 196), 'glass': (77, 208, 225), 'matte': (124, 140, 248)}

_fonts = {}


def thick_line(x1, y1, x2, y2, width, color, alpha=255):
    length = math.hypot(x2 - x1, y2 - y1) or 1
    nx, ny = -(y2 - y1) / length, (x2 - x1) / length
    for i in range(width):
        o = i - (width - 1) / 2
        draw_line(x1 + nx * o, y1 + ny * o, x2 + nx * o, y2 + ny * o, color[0], color[1], color[2], alpha)


FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
PIXEL = 12            # Mona12 는 12px 도트 폰트: 12의 배수 크기에서 가장 또렷하다


def _font_path(bold):
    mona = os.path.join(FONT_DIR, 'Mona12-Bold.ttf' if bold else 'Mona12.ttf')
    for p in (mona, 'C:/Windows/Fonts/malgun.ttf', 'C:/Windows/Fonts/gulim.ttc'):
        if os.path.exists(p):
            return p
    raise IOError('한글 폰트를 찾을 수 없습니다')


def font(size):
    """캔버스를 연 뒤에 호출해야 한다. 같은 크기는 한 번만 로딩.
    도트 폰트라 크기를 12의 배수로 맞춘다 (20 이하 -> 12, 30 -> 24, 48, 60 ...).
    32 이상의 큰 글자는 굵은 글꼴을 쓴다."""
    snapped = max(PIXEL, int(size / PIXEL + 0.35) * PIXEL)
    if size not in _fonts:
        _fonts[size] = load_font(_font_path(size >= 30), snapped)
    return _fonts[size]


# ---------------------------------------------------------------- 글자 크기 재기
def text_w(f, text):
    """글꼴 f 로 그렸을 때 text 의 폭 (pixel)"""
    if not text:
        return 0
    w, h = ctypes.c_int(), ctypes.c_int()
    TTF_SizeUTF8(f.font, text.encode('utf-8'), ctypes.byref(w), ctypes.byref(h))
    return w.value


def line_h(f):
    w, h = ctypes.c_int(), ctypes.c_int()
    TTF_SizeUTF8(f.font, '가Ag'.encode('utf-8'), ctypes.byref(w), ctypes.byref(h))
    return h.value


def wrap(f, text, width):
    """폭 width 를 넘는 줄은 띄어쓰기 단위로 나눈다"""
    out, cur = [], ''
    for word in text.split(' '):
        trial = word if not cur else cur + ' ' + word
        if cur and text_w(f, trial) > width:
            out.append(cur)
            cur = word
        else:
            cur = trial
    out.append(cur)
    return out


BG = (14, 20, 36)       # 화면 배경색


def blink_text(text, y, color, size=24, period=1.4):
    """화면 가로 가운데에 반짝이는 글자 (배경색과 color 사이를 부드럽게 오간다)"""
    f = font(size)
    k = 0.2 + 0.8 * (0.5 + 0.5 * math.cos(get_time() * 2 * math.pi / period))
    col = tuple(int(b + (c - b) * k) for b, c in zip(BG, color))
    f.draw((rl.W - text_w(f, text)) / 2, y, text, col)
