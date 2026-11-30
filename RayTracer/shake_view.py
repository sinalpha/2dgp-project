"""화면 흔들림 그리기: 화면을 한 장의 텍스처에 먼저 그린 뒤, 흔들린 위치로 창에 복사한다.
(SDL 뷰포트를 왼쪽/위로 옮기면 이 렌더러에서는 화면 전체가 회색으로 깨지기 때문에 이 방법을 쓴다)

    shake_view.begin(dx, dy)
    ... 흔들릴 것들 그리기 ...
    shake_view.end()
    ... 흔들리지 않을 것(HUD) 그리기 ...
"""
import sys
from pico2d import *

import raylogic as rl

_tex = None
_offset = None      # 이번 프레임 흔들림 (없으면 None: 텍스처를 쓰지 않고 바로 그린다)


def _renderer():
    return sys.modules['pico2d.pico2d'].renderer


def begin(dx, dy):
    global _tex, _offset
    dx, dy = int(dx), int(dy)
    if dx == 0 and dy == 0:
        _offset = None
        return
    if _tex is None:
        _tex = SDL_CreateTexture(_renderer(), SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_TARGET, rl.W, rl.H)
        SDL_SetTextureBlendMode(_tex, SDL_BLENDMODE_NONE)
    _offset = (dx, dy)
    SDL_SetRenderTarget(_renderer(), _tex)
    SDL_SetRenderDrawColor(_renderer(), 14, 20, 36, 255)
    SDL_RenderClear(_renderer())


def end():
    global _offset
    if _offset is None:
        return
    r = _renderer()
    SDL_SetRenderTarget(r, None)
    SDL_SetRenderDrawColor(r, 0, 0, 0, 255)             # 화면 비율을 맞추고 남는 띠는 검게 (display.py)
    SDL_RenderClear(r)
    SDL_SetRenderDrawColor(r, 14, 20, 36, 255)          # 흔들려서 드러난 가장자리는 배경색
    SDL_RenderFillRect(r, SDL_Rect(0, 0, rl.W, rl.H))
    SDL_RenderCopy(r, _tex, None, SDL_Rect(_offset[0], _offset[1], rl.W, rl.H))
    _offset = None
