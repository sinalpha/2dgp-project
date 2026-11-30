"""화면 모드: 전체 화면으로 시작하고 F11 / Alt+Enter 로 창 모드와 오간다.
게임 화면은 항상 1000x640 으로 그리고, SDL 이 모니터 크기에 맞춰 비율을 지킨 채 늘려 준다 (남는 곳은 검은 띠).
마우스 좌표도 SDL 이 1000x640 기준으로 바꿔 주므로 게임 코드는 그대로 쓴다."""
import sys

import pico2d
from sdl2 import (SDL_GetModState, SDL_GetWindowFlags, SDL_KEYDOWN, SDL_RenderSetLogicalSize, SDL_SetWindowFullscreen,
                  SDL_WINDOW_FULLSCREEN_DESKTOP, SDLK_F11, SDLK_RETURN, KMOD_ALT)

import raylogic as rl


def _p():
    return sys.modules['pico2d.pico2d']


def setup(full=True):
    """open_canvas 뒤에 한 번: 논리 해상도를 고정하고 (full 이면) 전체 화면으로"""
    SDL_RenderSetLogicalSize(_p().renderer, rl.W, rl.H)
    _install_hotkey()
    if full:
        set_full(True)


def is_full():
    return (SDL_GetWindowFlags(_p().window) & SDL_WINDOW_FULLSCREEN_DESKTOP) == SDL_WINDOW_FULLSCREEN_DESKTOP


def set_full(on):
    SDL_SetWindowFullscreen(_p().window, SDL_WINDOW_FULLSCREEN_DESKTOP if on else 0)


def toggle():
    set_full(not is_full())


def _install_hotkey():
    """모든 모드가 쓰는 get_events 를 감싸서 F11 / Alt+Enter 를 어느 화면에서든 처리한다.
    각 모드는 'from pico2d import *' 로 get_events 를 가져오므로, 모드 모듈을 import 하기 전에 불러야 한다."""
    original = _p().get_events

    def get_events():
        out = []
        for e in original():
            if e.type == SDL_KEYDOWN and (e.key == SDLK_F11 or (e.key == SDLK_RETURN and SDL_GetModState() & KMOD_ALT)):
                toggle()
            else:
                out.append(e)
        return out

    _p().get_events = get_events
    pico2d.get_events = get_events
