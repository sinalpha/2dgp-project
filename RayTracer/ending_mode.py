"""모든 스테이지를 클리어한 뒤의 결과 화면 (스테이지별 시도 횟수)"""
from pico2d import *

import game_framework
import play_mode
import raylogic as rl
import records
from gfx import AMBER, thick_line, font

total = 0
rows = []


def init():
    global total, rows
    total = play_mode.total_attempts
    rows = [(s['name'], n) for s, n in zip(rl.STAGES, play_mode.stage_attempts)]
    if play_mode.start_idx == 0:      # 중간 스테이지부터 시작했으면 최고 기록에 반영하지 않는다
        records.save(play_mode.stage_attempts)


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
        elif e.type == SDL_KEYDOWN:
            if e.key == SDLK_q:
                game_framework.quit()
            elif e.key in (SDLK_RETURN, SDLK_SPACE, SDLK_n, SDLK_ESCAPE):
                import stage_select_mode           # 스테이지 선택으로 (모두 클리어했으면 축하 연출)
                game_framework.change_mode(stage_select_mode)


def update():
    pass


def draw():
    clear_canvas()
    draw_rectangle(0, 0, rl.W - 1, rl.H - 1, 14, 20, 36, 255, True)
    font(48).draw(90, 580, '모든 스테이지 클리어!', AMBER)
    thick_line(90, 545, 560, 545, 2, AMBER, 120)

    best = min((n for _, n in rows), default=0)
    for i, (name, n) in enumerate(rows):          # 10줄씩 5열
        x, y = 100 + (i // 10) * 170, 505 - (i % 10) * 32
        font(14).draw(x, y, '%2d' % (i + 1), (138, 147, 168))
        font(18).draw(x + 34, y, '%d회' % n, AMBER if n == best else (255, 255, 255))
    y = 505 - 10 * 32
    thick_line(90, y + 12, 900, y + 12, 1, (138, 147, 168), 120)
    font(24).draw(100, y - 22, '총 시도', (255, 255, 255))
    font(24).draw(300, y - 22, '%d회' % total, AMBER)
    font(14).draw(100, 70, 'Enter / ESC: 스테이지 선택으로   Q: 종료', (138, 147, 168))
    update_canvas()
