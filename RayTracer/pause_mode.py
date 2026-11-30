"""일시정지: play_mode 위에 push_mode 로 쌓이는 모드 (P 계속 / ESC 스테이지 선택 / Q 종료)"""
from pico2d import *

import game_framework
import play_mode
import raylogic as rl
from gfx import AMBER, font


def init():
    pass


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events():
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_p:
            game_framework.pop_mode()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_q:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
            game_framework.pop_mode()                  # 일시정지를 닫고
            import stage_select_mode
            game_framework.change_mode(stage_select_mode)   # 플레이 모드를 끝내며 스테이지 선택으로
        elif e.type == SDL_KEYDOWN and e.key == SDLK_s:
            import settings_mode
            game_framework.push_mode(settings_mode)


def update():
    pass


def draw():
    clear_canvas()
    play_mode.game_world.render()          # 아래 모드의 화면을 그대로 두고
    draw_rectangle(0, 0, rl.W - 1, rl.H - 1, 14, 20, 36, 170, True)   # 어둡게 덮는다
    font(60).draw(rl.W // 2 - 130, rl.H // 2 + 20, 'PAUSE', AMBER)
    font(18).draw(rl.W // 2 - 110, rl.H // 2 - 30, 'P: 계속하기', (200, 208, 224))
    font(18).draw(rl.W // 2 - 110, rl.H // 2 - 62, 'S: 설정 (속도 · 음량)', (200, 208, 224))
    font(18).draw(rl.W // 2 - 110, rl.H // 2 - 94, 'ESC: 스테이지 선택', (200, 208, 224))
    font(18).draw(rl.W // 2 - 110, rl.H // 2 - 126, 'Q: 게임 종료', (200, 208, 224))
    update_canvas()
