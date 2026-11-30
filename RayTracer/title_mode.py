"""타이틀 화면: 빛줄기가 왼쪽에서 나와 금속 판에 꺾여 목표에 닿는 장면을 반복한다.
오른쪽에는 천천히 도는 금속 판에 비친 빛이 프리즘 · 매트 블록을 훑고 지나가는 장면 (실제 빛 계산 raylogic.trace)."""
from pico2d import *

import beam
import game_framework
import raylogic as rl
import records
from gfx import AMBER, BEAM_COLORS, CYAN, blink_text, text_w, thick_line, font
from piece import Piece

PATH = [(0, 330), (560, 330), (560, 518)]     # 빛이 지나가는 길 (마지막은 목표 원의 가장자리)
SPEED = 700.0          # 빛이 나아가는 속도 (pixel / sec)
HOLD = 1.2             # 목표에 닿은 뒤 머무는 시간 (sec)
FADE = 0.6             # 사라지는 시간 (sec)
LENGTH = sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(PATH, PATH[1:]))

# 오른쪽 빛 놀이터: 보이지 않는 벽 상자 안에서 빛을 실제로 계산한다
BOX = (650, 130, 975, 575)                      # x1, y1, x2, y2
SPIN_SPEED = 14.0                               # 가운데 금속 판이 도는 속도 (도 / sec)
PLAY_SRC = (960, 352, 180)                      # 광원 (x, y, 방향)
PLAY_SPIN = (810, 352)                          # 도는 금속 판 위치
# 도는 판을 둘러싼 고리 위에 프리즘 · 매트 블록 (판에 비친 빛이 한 바퀴 훑으며 차례로 닿는다. 광원 쪽은 비워 둔다)
PLAY_FIXED = [('glass', 853, 469, 160), ('matte', 730, 448, 40), ('glass', 687, 330, 100),
              ('matte', 767, 235, 160), ('glass', 872, 244, 30)]

TITLE = 'RAY TRACER'
TITLE_POS = (90, 440)
# 제목 글자 색: 왼쪽에서 오른쪽으로 흘러가는 그라데이션 (흰빛 -> 호박색 -> 분홍 -> 호박색 -> 흰빛 반복)
TITLE_COLORS = [(255, 240, 200), (255, 182, 39), (255, 84, 196), (255, 182, 39)]
TITLE_FLOW = 0.35        # 그라데이션이 오른쪽으로 흘러가는 속도 (제목 폭 / sec)
TITLE_SPAN = 1.6         # 제목 폭 안에 들어가는 색 한 바퀴의 비율 (클수록 색이 촘촘)

t = 0.0
spin_t = 0.0           # 빛 놀이터 시간 (타이틀 빛줄기와 달리 계속 흐른다)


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
        elif e.type == SDL_KEYDOWN and e.key == SDLK_c:
            import custom_mode
            game_framework.change_mode(custom_mode)
        elif e.type in (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN):
            import stage_select_mode
            game_framework.change_mode(stage_select_mode)


def update():
    global t, spin_t
    t += game_framework.frame_time
    spin_t += game_framework.frame_time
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
    draw_playground()
    draw_title()
    font(18).draw(94, 392, '빛이 꺼지기 전에 목표에 도달시켜라', (202, 220, 252))
    blink_text('아무 키나 눌러 스테이지 선택', 70, AMBER)          # 화면 가운데 아래에서 반짝반짝
    best = records.load().get('best_total')
    keys = [('S', '설정 (속도 · 음량 · 기록 초기화)'),
            ('T', '시도 기록 보기' + ('   (최고 기록 %d회)' % best if best else '')),
            ('C', '커스텀 스테이지 (만들기 · 내보내기 · 불러오기)'),
            ('Q', '게임 종료')]
    for i, (key, text) in enumerate(keys):              # 키 안내: 세로 한 줄로, 키 / 설명 칸을 맞춘다 (빛 경로 y=330 보다 아래)
        y = PATH[0][1] - 50 - i * 30
        font(18).draw(94, y, key, AMBER)
        font(14).draw(124, y, text, (202, 220, 252))
    update_canvas()


def draw_playground():
    """오른쪽 빛 놀이터: 도는 금속 판에 비친 빛이 프리즘에서 꺾이고 매트 블록에서 갈라지며 계속 움직인다"""
    x1, y1, x2, y2 = BOX
    sx, sy, sa = PLAY_SRC
    stage = {'source': (sx, sy), 'source_angle': sa, 'targets': [(-999, -999)], 'portals': [], 'inventory': {},
             'walls': [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)]}
    pieces = [('metal', PLAY_SPIN[0], PLAY_SPIN[1], (spin_t * SPIN_SPEED) % 180)] + PLAY_FIXED
    res = rl.trace(stage, pieces)
    glow, core = BEAM_COLORS[1]
    for px1, py1, px2, py2, e, d0, e_end, si in res['paths']:
        k = beam.alpha_scale((e + e_end) / 2)
        thick_line(px1, py1, px2, py2, 9, glow, int(28 * k))
        thick_line(px1, py1, px2, py2, 5, glow, int(70 * k))
        thick_line(px1, py1, px2, py2, 2, core, int(255 * k))
    for p in pieces:
        Piece(*p, label=False).draw()
    for ex, ey, why in res['ends']:                  # 빛이 벽에 닿은 곳: 작게 반짝
        if why == 'wall':
            draw_circle(int(ex), int(ey), 4, *core, 200, True)
    draw_circle(sx, sy, 12, *glow, 255, True)        # 광원
    draw_circle(sx, sy, 18, *glow, 120)


def title_color(u):
    """u (0~1 반복) 위치의 그라데이션 색"""
    n = len(TITLE_COLORS)
    u = (u % 1.0) * n
    i = int(u)
    k = u - i
    k = k * k * (3 - 2 * k)                              # 색 사이를 부드럽게
    a, b = TITLE_COLORS[i % n], TITLE_COLORS[(i + 1) % n]
    return tuple(int(a[j] + (b[j] - a[j]) * k) for j in range(3))


def draw_title():
    """RAY TRACER: 글자마다 위치에 따라 색을 정하고, 시간이 지나면 색이 왼쪽에서 오른쪽으로 흘러간다"""
    f = font(60)
    x0, y = TITLE_POS
    width = text_w(f, TITLE)
    for i, ch in enumerate(TITLE):
        if ch == ' ':
            continue
        x = x0 + text_w(f, TITLE[:i])
        center = (x - x0 + text_w(f, ch) / 2) / width     # 글자 가운데의 위치 (0~1)
        f.draw(x, y, ch, title_color(center / TITLE_SPAN - spin_t * TITLE_FLOW))
