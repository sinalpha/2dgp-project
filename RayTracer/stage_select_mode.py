"""스테이지 선택 화면: 타이틀에서 열고, 클릭 / 방향키 + Enter 로 원하는 스테이지부터 시작한다"""
import os
import sys
from pico2d import *

import celebration
import game_framework
import raylogic as rl
import records
import shake_view
from gfx import AMBER, thick_line, font

COLS = 10
CELL_W, CELL_H, GAP = 84, 74, 8
LEFT, TOP = (rl.W - (COLS * CELL_W + (COLS - 1) * GAP)) // 2, 530     # 첫 칸의 왼쪽 위

cursor = 0
last = []
done = set()            # 클리어한 스테이지 번호
all_clear = False       # 모든 스테이지를 클리어했는가
celebrate_next = False  # True 로 두고 이 화면으로 오면 축하 연출 (1~40 을 처음 모두 깬 직후 한 번만)
show = None             # 진행 중인 축하 연출 (celebration.Celebration)
PREVIEW = bool(os.environ.get('RT_CELEBRATE'))   # 연출 미리보기: 기록과 상관없이 모두 클리어한 것처럼


def cell_rect(i):
    """i 번째 칸의 (x1, y1, x2, y2). y1 이 아래쪽"""
    x = LEFT + (i % COLS) * (CELL_W + GAP)
    y = TOP - (i // COLS) * (CELL_H + GAP)
    return x, y - CELL_H, x + CELL_W, y


def cell_at(x, y):
    for i in range(len(rl.STAGES)):
        x1, y1, x2, y2 = cell_rect(i)
        if x1 <= x <= x2 and y1 <= y <= y2:
            return i
    return None


def start(idx):
    import play_mode
    play_mode.custom = None
    play_mode.start_idx = idx
    game_framework.change_mode(play_mode)


def init():
    global last, done, all_clear, show, celebrate_next
    last = records.load().get('last', [])
    done = set(range(len(rl.STAGES))) if PREVIEW else records.cleared()
    all_clear = len(done) >= len(rl.STAGES)
    sweep_only = os.environ.get('RT_CELEBRATE') == 'sweep'      # RT_CELEBRATE=sweep: 열 반짝임만
    show = celebration.Celebration(COLS, sweep_only) if (celebrate_next or PREVIEW) and all_clear else None
    if show and not PREVIEW:
        records.mark_celebrated()          # 한 번 보여 줬으면 다시는 안 나온다
    celebrate_next = False


def finish():
    global show
    if show:
        show.stop()          # 흔들던 창을 원래 자리로
        show = None


def pause():
    pass


def resume():
    pass


def play_celebration():
    """PgUp: 모두 클리어 축하 연출을 지금 바로 보여 준다 (클리어 여부 · 기록과 상관없음, 진행 중이면 처음부터)"""
    global show
    if show:
        show.stop()
    show = celebration.Celebration(COLS)


def handle_events():
    global cursor
    n = len(rl.STAGES)
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_MOUSEMOTION:
            i = cell_at(e.x, rl.H - 1 - e.y)
            if i is not None:
                cursor = i
        elif e.type == SDL_MOUSEBUTTONDOWN and e.button == SDL_BUTTON_LEFT:
            i = cell_at(e.x, rl.H - 1 - e.y)
            if i is not None:
                start(i)
        elif e.type == SDL_KEYDOWN:
            k = e.key
            if k == SDLK_q:
                game_framework.quit()
            elif k == SDLK_ESCAPE:
                import title_mode
                game_framework.change_mode(title_mode)
            elif k == SDLK_LEFT:
                cursor = (cursor - 1) % n
            elif k == SDLK_RIGHT:
                cursor = (cursor + 1) % n
            elif k == SDLK_UP and cursor - COLS >= 0:
                cursor -= COLS
            elif k == SDLK_DOWN and cursor + COLS < n:
                cursor += COLS
            elif k in (SDLK_RETURN, SDLK_SPACE):
                start(cursor)
            elif k == SDLK_PAGEUP:
                play_celebration()


def update():
    global show
    if show:
        show.update(game_framework.frame_time)
        if show.done:
            show.stop()
            show = None


def draw():
    clear_canvas()
    shake_view.begin(*(show.offset() if show else (0, 0)))      # 축하 연출 중 화면 흔들림
    draw_rectangle(-30, -30, rl.W + 30, rl.H + 30, 14, 20, 36, 255, True)
    font(48).draw(LEFT, 585, '스테이지 선택', AMBER)
    if all_clear:
        font(24).draw(LEFT + 560, 585, '모든 스테이지 클리어!', (255, 240, 200))
    thick_line(LEFT, 553, LEFT + COLS * CELL_W + (COLS - 1) * GAP, 553, 2, AMBER, 120)
    for i, s in enumerate(rl.STAGES):
        x1, y1, x2, y2 = cell_rect(i)
        on = i == cursor
        draw_rectangle(x1, y1, x2, y2, 30, 42, 70 if on else 52, 255, True)
        k = show.column_glow(i % COLS) if show else 0.0     # 축하: 1번째 열부터 차례로 반짝
        if k > 0:
            draw_rectangle(x1, y1, x2, y2, *AMBER, int(220 * k), True)
        lit = on or k > 0.3
        draw_rectangle(x1, y1, x2, y2, *(AMBER if lit else (60, 72, 100)), 255)
        font(30).draw(x1 + 10, y2 - 26, '%d' % (i + 1), (14, 20, 36) if k > 0.5 else (AMBER if on else (255, 255, 255)))
        if i in done:                              # 클리어한 스테이지 표시
            draw_circle(x2 - 12, y2 - 12, 5, *AMBER, 255, True)
        if i < len(last) and last[i]:
            font(14).draw(x1 + 10, y1 + 16, '%d회' % last[i], (138, 147, 168))
    if show:
        show.draw()
    # 커서가 가리키는 스테이지 정보
    s = rl.STAGES[cursor]
    font(24).draw(LEFT, 92, s['name'], AMBER)
    font(14).draw(LEFT + 330, 92, s['hint'], (202, 220, 252))
    font(14).draw(LEFT, 36, '클릭 또는 방향키 + Enter 로 시작 · ESC 타이틀로 · Q 종료', (138, 147, 168))
    shake_view.end()
    update_canvas()
