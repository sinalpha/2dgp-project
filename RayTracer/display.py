"""화면 모드: 전체 화면으로 시작하고 F11 / Alt+Enter 로 창 모드와 오간다. 창 모드에서는 창 가장자리를 끌어 크기를 바꿀 수 있다.
게임 화면은 항상 1000x640 으로 그리고, 매 프레임 창(모니터) 크기에 맞춰 가로 · 세로를 따로 늘려 화면 전체를 채운다
(검은 띠 없음. 화면 비율이 1000:640 과 다르면 그만큼 가로나 세로로 살짝 늘어난다).
마우스 좌표는 get_events 에서 1000x640 기준으로 되돌려 주므로 게임 코드는 그대로 쓴다."""
import ctypes
import sys

import pico2d
from sdl2 import (SDL_GetModState, SDL_GetRendererOutputSize, SDL_GetWindowFlags, SDL_GetWindowSize, SDL_KEYDOWN,
                  SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_MOUSEMOTION, SDL_RenderClear, SDL_RenderSetScale,
                  SDL_SetRenderDrawColor, SDL_SetWindowFullscreen, SDL_SetWindowMinimumSize, SDL_SetWindowResizable, SDL_TRUE,
                  SDL_WINDOW_FULLSCREEN_DESKTOP, SDLK_F11, SDLK_RETURN, KMOD_ALT)

import raylogic as rl


def _p():
    return sys.modules['pico2d.pico2d']


def _size(get, target):
    w, h = ctypes.c_int(), ctypes.c_int()
    get(target, ctypes.byref(w), ctypes.byref(h))
    return max(1, w.value), max(1, h.value)


def setup(full=True):
    """open_canvas 뒤에 한 번: 화면 채우기 · 단축키를 설치하고 (full 이면) 전체 화면으로"""
    SDL_SetWindowResizable(_p().window, SDL_TRUE)          # 창 모드에서 크기 바꾸기 (객체도 함께 커지고 작아진다)
    SDL_SetWindowMinimumSize(_p().window, rl.W // 2, rl.H // 2)
    _install_events()
    _install_clear()
    if full:
        set_full(True)


def is_full():
    return (SDL_GetWindowFlags(_p().window) & SDL_WINDOW_FULLSCREEN_DESKTOP) == SDL_WINDOW_FULLSCREEN_DESKTOP


def set_full(on):
    SDL_SetWindowFullscreen(_p().window, SDL_WINDOW_FULLSCREEN_DESKTOP if on else 0)


def toggle():
    set_full(not is_full())


def _fit():
    """지금 화면(렌더러 출력) 크기에 맞춰 1000x640 그림을 가로 · 세로 따로 늘린다"""
    ow, oh = _size(SDL_GetRendererOutputSize, _p().renderer)
    SDL_RenderSetScale(_p().renderer, ow / rl.W, oh / rl.H)


def _install_events():
    """모든 모드가 쓰는 get_events 를 감싼다: F11 / Alt+Enter 는 어느 화면에서든 전체 화면 전환,
    마우스 좌표는 창 크기 → 1000x640 기준으로 바꾼다.
    각 모드는 'from pico2d import *' 로 get_events 를 가져오므로, 모드 모듈을 import 하기 전에 불러야 한다."""
    original = _p().get_events

    def get_events():
        out = []
        ww, wh = _size(SDL_GetWindowSize, _p().window)
        for e in original():
            if e.type == SDL_KEYDOWN and (e.key == SDLK_F11 or (e.key == SDLK_RETURN and SDL_GetModState() & KMOD_ALT)):
                toggle()
                continue
            if e.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP):
                e.x = int(e.x * rl.W / ww)
                e.y = int(e.y * rl.H / wh)
            out.append(e)
        return out

    _p().get_events = get_events
    pico2d.get_events = get_events


def _install_clear():
    """clear_canvas 를 바꾼다: 화면을 지우고, 이번 프레임 화면 크기에 맞춰 늘리는 배율을 정한다.
    (게임 화면은 각 모드가 배경을 다시 그린다.) get_events 처럼 모드 import 전에 불러야 한다."""
    def clear_canvas():
        SDL_SetRenderDrawColor(_p().renderer, 0, 0, 0, 255)
        SDL_RenderClear(_p().renderer)
        _fit()

    _p().clear_canvas = clear_canvas
    pico2d.clear_canvas = clear_canvas
