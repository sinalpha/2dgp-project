"""타이틀 화면: 빛줄기가 왼쪽에서 나와 금속 판에 꺾여 목표에 닿는 장면을 반복한다"""
from pico2d import *

import game_framework
import raylogic as rl
import records
from gfx import AMBER, CYAN, blink_text, thick_line, font

PATH = [(0, 330), (560, 330), (560, 518)]     # 빛이 지나가는 길 (마지막은 목표 원의 가장자리)
SPEED = 700.0          # 빛이 나아가는 속도 (pixel / sec)
HOLD = 1.2             # 목표에 닿은 뒤 머무는 시간 (sec)
FADE = 0.6             # 사라지는 시간 (sec)
LENGTH = sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(PATH, PATH[1:]))

t = 0.0


def init():
    global t
    t = 0.0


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
        elif e.type == SDL_KEYDOWN and e.key == SDLK_q:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
            pass                                   # 이미 메인 화면
        elif e.type == SDL_KEYDOWN and e.key == SDLK_s:
            import settings_mode
            game_framework.push_mode(settings_mode)
        elif e.type == SDL_KEYDOWN and e.key == SDLK_t:
            import records_mode
            game_framework.change_mode(records_mode)
        elif e.type in (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN):
            import stage_select_mode
            game_framework.change_mode(stage_select_mode)


def update():
    global t
    t += game_framework.frame_time
    if t > LENGTH / SPEED + HOLD + FADE + 0.3:      # 다 사라진 뒤 잠깐 쉬고 다시
        t = 0.0


def draw_beam():
    dist = min(LENGTH, t * SPEED)                    # 빛 머리가 간 거리
    after = t - LENGTH / SPEED - HOLD                # 사라지기 시작한 뒤 지난 시간
    k = 1.0 if after < 0 else max(0.0, 1.0 - after / FADE)
    left, head = dist, PATH[0]
    for a, b in zip(PATH, PATH[1:]):
        seg = abs(b[0] - a[0]) + abs(b[1] - a[1])
        u = min(1.0, left / seg)
        head = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        if u > 0:
            thick_line(a[0], a[1], head[0], head[1], 9, AMBER, int(28 * k))
            thick_line(a[0], a[1], head[0], head[1], 5, AMBER, int(70 * k))
            thick_line(a[0], a[1], head[0], head[1], 2, (255, 240, 200), int(255 * k))
        left -= seg
        if left <= 0:
            break
    if dist < LENGTH and k > 0:
        draw_circle(head[0], head[1], 5, 255, 255, 255, 255, True)    # 빛 머리
    # 금속 판: 빛이 닿는 순간 번쩍
    flash = max(0.0, 1.0 - abs(dist - 560) / 60) if dist < LENGTH else 0.0
    if flash > 0:
        thick_line(540, 310, 580, 350, 12, (255, 240, 200), int(140 * flash))
    thick_line(540, 310, 580, 350, 5, (170, 180, 196))
    # 목표: 빛이 닿아 있는 동안 호박색
    col = AMBER if dist >= LENGTH and k > 0 else CYAN
    draw_circle(560, 540, 22, *col)
    draw_circle(560, 540, 8, *col, 255, True)


def draw():
    clear_canvas()
    draw_rectangle(0, 0, rl.W - 1, rl.H - 1, 14, 20, 36, 255, True)
    draw_beam()
    font(60).draw(90, 440, 'RAY TRACER', (255, 255, 255))
    font(18).draw(94, 392, '빛이 꺼지기 전에 목표에 도달시켜라', (202, 220, 252))
    blink_text('아무 키나 눌러 스테이지 선택', 70, AMBER)          # 화면 가운데 아래에서 반짝반짝
    best = records.load().get('best_total')
    keys = [('S', '설정 (속도 · 음량 · 기록 초기화)'),
            ('T', '시도 기록 보기' + ('   (최고 기록 %d회)' % best if best else '')),
            ('Q', '게임 종료')]
    for i, (key, text) in enumerate(keys):              # 키 안내: 세로 한 줄로, 키 / 설명 칸을 맞춘다 (빛 경로 y=330 보다 아래)
        y = PATH[0][1] - 50 - i * 30
        font(18).draw(94, y, key, AMBER)
        font(14).draw(124, y, text, (202, 220, 252))
    update_canvas()
