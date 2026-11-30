"""설정 메뉴: 타이틀(S) 또는 일시정지 화면(S)에서 push_mode 로 연다.
↑/↓ 로 항목을 고르고 ←/→ 로 값을 바꾼다: 빛의 속도, 배경음악 음량.
맨 아래 '기록 초기화' 는 Enter / 클릭 뒤 한 번 더 확인하면 records.json 의 모든 기록을 지운다."""
from pico2d import *

import beam
import bgm
import game_framework
import raylogic as rl
import records
import settings
from gfx import AMBER, BEAM_COLORS, thick_line, font

BTN_W = 44
LEFT_X, RIGHT_X = 500, 720                       # < > 버튼 왼쪽 x
TRACK_X1, TRACK_X2, TRACK_Y = 200, 800, 190      # 속도 미리보기 빛이 지나가는 길

# 항목: (이름, 현재 값, 선택지, 바꾸기, 값 표시)
ROWS = [
    ('빛의 속도', settings.speed, settings.SPEEDS, settings.change_speed, lambda v: '%gx' % v),
    ('배경음악 음량', settings.bgm_volume, settings.VOLUMES, settings.change_bgm_volume, lambda v: '%d%%' % v),
]
ROW_Y = [450, 370]                                # 항목별 가운데 y
RESET = len(ROWS)                                 # '기록 초기화' 항목 번호 (값 항목들 다음)
RESET_Y = 290
RESET_BTN = (LEFT_X, RESET_Y - 22, RIGHT_X + BTN_W, RESET_Y + 22)
RED = (255, 107, 107)

cursor = 0
preview = 0.0       # 미리보기 빛이 나아간 거리
confirm = False     # 기록 초기화 확인을 묻는 중인가
done_t = None       # 초기화를 마친 시각 ('초기화했습니다' 표시용)


def _buttons(i):
    y = ROW_Y[i]
    return (LEFT_X, y - 22, LEFT_X + BTN_W, y + 22), (RIGHT_X, y - 22, RIGHT_X + BTN_W, y + 22)


def _inside(b, x, y):
    return b[0] <= x <= b[2] and b[1] <= y <= b[3]


def _change(i, step):
    ROWS[i][3](step)
    if i == 1:
        bgm.apply_volume()          # 음량은 바로 들리게


def _reset_records():
    """모든 기록을 지운다. 스테이지 선택 화면의 '모두 클리어' 축하 예약도 취소"""
    global confirm, done_t
    records.reset()
    import stage_select_mode
    stage_select_mode.celebrate_next = False
    confirm, done_t = False, get_time()


def init():
    global preview, cursor, confirm, done_t
    preview, cursor, confirm, done_t = 0.0, 0, False, None


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events():
    global cursor, confirm
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif confirm:                                  # 초기화 확인: Enter / Y / 클릭(예) 만 진행, 나머지는 취소
            if e.type == SDL_KEYDOWN:
                if e.key in (SDLK_RETURN, SDLK_y):
                    _reset_records()
                else:
                    confirm = False
            elif e.type == SDL_MOUSEBUTTONDOWN and e.button == SDL_BUTTON_LEFT:
                if _inside(RESET_BTN, e.x, rl.H - 1 - e.y):
                    _reset_records()
                else:
                    confirm = False
        elif e.type == SDL_KEYDOWN:
            if e.key == SDLK_q:
                game_framework.quit()
            elif e.key == SDLK_RETURN and cursor == RESET:
                confirm = True
            elif e.key in (SDLK_ESCAPE, SDLK_RETURN, SDLK_s):
                game_framework.pop_mode()
            elif e.key in (SDLK_UP, SDLK_w):
                cursor = (cursor - 1) % (len(ROWS) + 1)
            elif e.key in (SDLK_DOWN,):
                cursor = (cursor + 1) % (len(ROWS) + 1)
            elif cursor == RESET:
                pass
            elif e.key in (SDLK_LEFT, SDLK_a):
                _change(cursor, -1)
            elif e.key in (SDLK_RIGHT, SDLK_d):
                _change(cursor, +1)
        elif e.type == SDL_MOUSEBUTTONDOWN and e.button == SDL_BUTTON_LEFT:
            x, y = e.x, rl.H - 1 - e.y
            if _inside(RESET_BTN, x, y):
                cursor, confirm = RESET, True
            for i in range(len(ROWS)):
                left, right = _buttons(i)
                if _inside(left, x, y):
                    cursor = i
                    _change(i, -1)
                elif _inside(right, x, y):
                    cursor = i
                    _change(i, +1)


def update():
    global preview
    preview += beam.BEAM_SPEED_PPS * settings.speed() * game_framework.frame_time
    if preview > (TRACK_X2 - TRACK_X1) + 300:      # 끝까지 간 뒤 잠깐 쉬었다가 다시
        preview = 0.0


def draw():
    clear_canvas()
    draw_rectangle(0, 0, rl.W - 1, rl.H - 1, 14, 20, 36, 255, True)
    font(48).draw(200, 560, '설정', AMBER)
    thick_line(200, 525, 800, 525, 2, AMBER, 120)

    for i, (name, get, choices, _, show) in enumerate(ROWS):
        y = ROW_Y[i]
        on = i == cursor
        if on:
            draw_rectangle(180, y - 40, 820, y + 40, 255, 255, 255, 18, True)
            draw_rectangle(180, y - 40, 820, y + 40, *AMBER, 120)
        v = get()
        font(24).draw(200, y, name, AMBER if on else (255, 255, 255))
        left, right = _buttons(i)
        for b, text, ok in ((left, '<', v != choices[0]), (right, '>', v != choices[-1])):
            col = (AMBER if on else (202, 220, 252)) if ok else (70, 80, 110)
            draw_rectangle(*b, *col, 255)
            font(24).draw(b[0] + 14, b[1] + 22, text, col)
        font(30).draw(LEFT_X + 70, y, show(v), AMBER if on else (255, 255, 255))
        for j, c in enumerate(choices):              # 선택지 눈금
            cx = LEFT_X + 70 + j * 22
            draw_circle(cx, y - 28, 3, *(AMBER if c == v else (58, 69, 104)), 255, True)

    _draw_reset()

    # 속도 미리보기: 지금 속도로 빛이 지나간다
    glow, core = BEAM_COLORS[0]
    draw_line(TRACK_X1, TRACK_Y, TRACK_X2, TRACK_Y, 58, 69, 104, 255)
    head = TRACK_X1 + min(preview, TRACK_X2 - TRACK_X1)
    if preview > 0:
        thick_line(TRACK_X1, TRACK_Y, head, TRACK_Y, 9, glow, 28)
        thick_line(TRACK_X1, TRACK_Y, head, TRACK_Y, 5, glow, 70)
        thick_line(TRACK_X1, TRACK_Y, head, TRACK_Y, 2, core, 255)
    draw_circle(TRACK_X1, TRACK_Y, 10, *glow, 255, True)
    font(14).draw(TRACK_X1, TRACK_Y - 30, '빛의 속도 미리보기', (138, 147, 168))

    font(14).draw(200, 100, '↑/↓: 항목 · ←/→ 또는 클릭: 값 바꾸기 · Enter: 초기화 / 돌아가기 · ESC: 돌아가기', (138, 147, 168))
    font(14).draw(200, 74, '바꾼 설정은 저장되어 다음 실행에도 유지됩니다', (110, 118, 140))
    update_canvas()


def _draw_reset():
    """'기록 초기화' 항목: 버튼 → (Enter / 클릭) 확인 문구 → 한 번 더 누르면 초기화"""
    y = RESET_Y
    on = cursor == RESET
    if on:
        draw_rectangle(180, y - 40, 820, y + 40, 255, 255, 255, 18, True)
        draw_rectangle(180, y - 40, 820, y + 40, *(RED if confirm else AMBER), 120)
    font(24).draw(200, y, '기록 초기화', AMBER if on else (255, 255, 255))
    x1, y1, x2, y2 = RESET_BTN
    col = RED if confirm or on else (202, 220, 252)
    if confirm:
        draw_rectangle(x1, y1, x2, y2, *RED, 70, True)
    draw_rectangle(x1, y1, x2, y2, *col, 255)
    if confirm:
        label, lcol = '정말 지울까요? Enter / 클릭: 예', RED
    elif done_t is not None and get_time() - done_t < 2.0:
        label, lcol = '모든 기록을 지웠습니다', (120, 236, 96)
    else:
        label, lcol = '모든 기록 지우기', col
    font(14).draw(x1 + 16, y, label, lcol)
    if confirm:
        font(14).draw(200, y - 30, '시도 횟수 · 최고 기록 · 클리어한 스테이지 · 본 튜토리얼이 모두 사라집니다 (ESC: 취소)', RED)
