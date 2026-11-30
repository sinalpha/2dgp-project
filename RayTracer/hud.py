"""상단 표시줄 / 에너지 게이지 / 결과 배너. play_mode 의 상태를 읽어서 그린다."""
import math
import random

import game_framework
import raylogic as rl
from pico2d import *
from gfx import AMBER, BLOCK_COLOR, CYAN, KIND_COLOR, font, line_h, text_w

KIND_KEYS = [(SDLK_1, 'metal'), (SDLK_2, 'glass'), (SDLK_3, 'matte')]
SKIP_BTN = (rl.W - 184, 50, rl.W - 24, 82)    # x1, y1, x2, y2 (다음 스테이지로 넘어가는 버튼)


# ---------------------------------------------------------------- 에너지 게이지 (화면 가운데 아래)
GAUGE_W, GAUGE_H = 420, 22
GAUGE_X, GAUGE_Y = (rl.W - GAUGE_W) // 2, 40       # 막대의 왼쪽 아래
SMOOTH = 14.0          # 표시 값이 실제 에너지를 따라가는 속도 (클수록 빠름)
TRAIL_SPEED = 45.0     # 잃은 에너지를 보여주는 잔상이 줄어드는 속도 (에너지 / sec)
PULSE_DECAY = 2.6      # 닿았을 때 강조 효과가 사라지는 속도 (1 / sec)

shown = float(rl.START_ENERGY)     # 막대에 보이는 에너지 (실제 값을 부드럽게 따라간다)
trail = float(rl.START_ENERGY)     # 방금 잃은 만큼 남는 잔상
pulse = 0.0                        # 판에 닿았을 때 1 -> 0 으로 사라지는 강조 세기
popups = []                        # 떠오르는 "-5" 글자 [글자, 시작 x, 높이, 남은 수명, 색]


def reset():
    global shown, trail, pulse
    shown = trail = float(rl.START_ENERGY)
    pulse = 0.0
    popups.clear()


def gauge_hit(kind):
    """빛이 판에 닿았다: 게이지를 강조하고 잃은 에너지를 띄운다"""
    global pulse
    pulse = 1.0
    cost = rl.MATERIALS[kind]['cost']
    fx = GAUGE_X + GAUGE_W * max(0.0, min(1.0, shown / rl.START_ENERGY))
    popups.append(['-%d' % cost, fx, 0.0, 1.0, KIND_COLOR[kind]])


def update(energy):
    """energy: 지금 빛의 에너지 (발사 전이면 None)"""
    global shown, trail, pulse
    dt = game_framework.frame_time
    if energy is None:
        shown = trail = float(rl.START_ENERGY)
        pulse = 0.0
        popups.clear()
        return
    shown += (energy - shown) * min(1.0, SMOOTH * dt)
    trail = max(shown, trail - TRAIL_SPEED * dt)
    pulse = max(0.0, pulse - PULSE_DECAY * dt)
    for p in popups:
        p[2] += 70 * dt
        p[3] -= 1.6 * dt
    popups[:] = [p for p in popups if p[3] > 0]


def draw_gauge(attempts):
    f14 = font(14)
    # 닿은 순간 막대가 살짝 흔들리고(좌우), 바깥으로 퍼지는 테두리가 생긴다
    jitter = random.uniform(-4, 4) * pulse * pulse
    gx, gy, gw, gh = GAUGE_X + jitter, GAUGE_Y, GAUGE_W, GAUGE_H
    ratio = max(0.0, min(1.0, shown / rl.START_ENERGY))
    low = ratio < 0.25
    col = BLOCK_COLOR if low else AMBER

    if pulse > 0:
        grow = int(12 * (1 - pulse))
        draw_rectangle(gx - grow, gy - grow, gx + gw + grow, gy + gh + grow, col[0], col[1], col[2], int(150 * pulse))
        draw_rectangle(gx - 3, gy - 3, gx + gw + 3, gy + gh + 3, 255, 255, 255, int(90 * pulse), True)

    draw_rectangle(gx - 2, gy - 2, gx + gw + 2, gy + gh + 2, 14, 20, 36, 235, True)
    draw_rectangle(gx, gy, gx + gw, gy + gh, 42, 51, 80, 255, True)
    tw = int(gw * max(0.0, min(1.0, trail / rl.START_ENERGY)))
    if tw > 0:
        draw_rectangle(gx, gy, gx + tw, gy + gh, 255, 255, 255, 110, True)      # 방금 잃은 에너지 잔상
    fw = int(gw * ratio)
    if fw > 0:
        draw_rectangle(gx, gy, gx + fw, gy + gh, col[0], col[1], col[2], 255, True)
        flash = int(200 * pulse)
        if flash:
            draw_rectangle(gx, gy, gx + fw, gy + gh, 255, 255, 255, flash, True)    # 닿은 순간 하얗게 번쩍
    draw_rectangle(gx, gy, gx + gw, gy + gh, *(255, 255, 255) if pulse > 0.05 else (90, 102, 140), 255)
    for i in (25, 50, 75):                                  # 눈금
        tx = gx + gw * i / 100
        draw_line(tx, gy, tx, gy + 6, 90, 102, 140, 255)

    font(18).draw(gx, gy + gh + 22, 'ENERGY  %d' % round(shown), BLOCK_COLOR if low else CYAN)
    f14.draw(gx + gw - 70, gy + gh + 22, '시도 %d회' % attempts, (138, 147, 168))
    for text, px, dy, life, c in popups:
        font(18).draw(px - 12 + jitter, gy + gh + 4 + dy, text, c)


def on_skip_button(x, y):
    return SKIP_BTN[0] <= x <= SKIP_BTN[2] and SKIP_BTN[1] <= y <= SKIP_BTN[3]


def banner(title, sub, col):
    W = rl.W
    draw_rectangle(W // 2 - 260, 120, W // 2 + 260, 220, 14, 20, 36, 230, True)
    draw_rectangle(W // 2 - 260, 120, W // 2 + 260, 220, col[0], col[1], col[2], 255)
    font(30).draw(W // 2 - 220, 184, title, col)
    font(14).draw(W // 2 - 220, 144, sub, (200, 208, 224))


def draw(g):
    """g : play_mode 모듈"""
    H, W = rl.H, rl.W
    f18, f14 = font(18), font(14)
    st = g.stage()
    beam = g.beam

    f18.draw(24, H - 28, st['name'], (255, 255, 255))
    if not g.custom:                         # 진행 막대 (스테이지가 많아 점 대신 막대. 커스텀은 한 판이라 없음)
        n = len(rl.STAGES)
        draw_rectangle(24, H - 67, 304, H - 64, 58, 69, 104, 255, True)
        draw_rectangle(24, H - 67, 24 + int(280 * (g.stage_idx + 1) / n), H - 64, *AMBER, 255, True)
    f14.draw(24, H - 52, st['hint'], (138, 147, 168))

    x = 340
    for i, (key, kind) in enumerate(KIND_KEYS):
        if kind not in st['inventory']:
            continue
        m = rl.MATERIALS[kind]
        n = g.remaining(kind)
        col = KIND_COLOR[kind]
        if kind == g.sel:
            draw_rectangle(x - 8, H - 62, x + 168, H - 6, 255, 255, 255, 40, True)
        draw_circle(x + 8, H - 24, 7, col[0], col[1], col[2], 255, True)
        f18.draw(x + 24, H - 24, '%s ×%d' % (m['name'], n), (255, 255, 255) if n else (110, 118, 140))
        f14.draw(x + 24, H - 46, '[%d]  에너지 -%d' % (i + 1, m['cost']), (138, 147, 168))
        x += 190

    draw_gauge(g.attempts)

    f14.draw(24, 18, '? 키: 조작 안내', (110, 118, 140))

    x1, y1, x2, y2 = SKIP_BTN
    hot = on_skip_button(*g.mouse)
    draw_rectangle(x1, y1, x2, y2, 255, 255, 255, 60 if hot else 25, True)
    draw_rectangle(x1, y1, x2, y2, *AMBER, 255)
    label = '목록으로 [K]' if g.custom else '다음 스테이지 [K]'
    f14.draw((x1 + x2 - text_w(f14, label)) / 2, y1 + 16, label, AMBER)

    if beam and beam.done:
        if beam.result['success']:
            last = g.stage_idx + 1 >= len(rl.STAGES)
            banner('성공!  남은 에너지 %d' % beam.result['best'],
                   '시도 %d회  ·  N: %s' % (g.attempts, '목록으로' if g.custom else '결과 보기' if last else '다음 스테이지'), AMBER)
        else:
            dead = any(w == 'dead' for _, _, w in beam.result['ends'])
            n, m = len(beam.result['reached']), len(rl.get_targets(st))
            if m > 1:
                title = '실패 - 목적지 %d/%d 도달' % (n, m)
            else:
                title = '실패 - 에너지 소진' if dead else '실패 - 목표에 닿지 못함'
            banner(title, '배치를 고쳐 다시 Space', BLOCK_COLOR)

    if g.show_help:
        draw_help()


HELP = [
    ('마우스 클릭', '선택한 오브젝트 배치 (이미 놓은 것을 클릭하면 집어서 옮김)'),
    ('R / 마우스 휠', '오브젝트 회전 (15도)'),
    ('우클릭', '가까운 오브젝트 제거'),
    ('1 / 2 / 3', '금속 판 / 유리 프리즘 / 매트 블록 선택'),
    ('Space', '빛 발사'),
    ('Z / Y', '되돌리기 / 다시하기'),
    ('X', '놓은 오브젝트 모두 치우기'),
    ('N / Enter', '성공 후 다음 스테이지'),
    ('H', '정답 보기 (판을 하나씩 놓고 발사)'),
    ('I', '이 스테이지 기능 튜토리얼 다시 보기'),
    ('K', '다음 스테이지로 넘어가기'),
    ('M', '스테이지 선택 화면'),
    ('P', '일시정지 (일시정지에서 S: 속도 · 음량 설정)'),
    ('ESC', '스테이지 선택 화면으로'),
    ('F11 / Alt+Enter', '전체 화면 / 창 모드 바꾸기'),
    ('Q', '게임 종료'),
]


def draw_help():
    """? 키로 여닫는 조작 안내 창. 줄 수 · 글자 폭을 재서 창 크기를 맞춘다 (화면 밖으로는 안 나감)"""
    W, H = rl.W, rl.H
    f18, f14, f30 = font(18), font(14), font(30)
    pad, gap = 28, 24                                         # 안쪽 여백, 키 칸과 설명 칸 사이
    key_w = max(text_w(f18, k) for k, _ in HELP)
    text_wd = max(text_w(f14, t) for _, t in HELP)
    w = min(W - 40, max(600, pad * 2 + key_w + gap + text_wd))
    top, bottom = 70, 50                                       # 제목 영역, 아래 '닫기' 영역
    row = min(29, (H - 40 - top - bottom) // len(HELP))       # 줄이 많으면 줄 간격을 줄인다
    row = max(row, line_h(f18))
    h = min(H - 20, top + row * len(HELP) + bottom)
    x1, y1 = (W - w) // 2, (H - h) // 2
    x2, y2 = x1 + w, y1 + h
    draw_rectangle(x1, y1, x2, y2, 14, 20, 36, 250, True)
    draw_rectangle(x1, y1, x2, y2, *AMBER, 255)
    f30.draw(x1 + pad, y2 - 36, '조작 안내', AMBER)
    y = y2 - top - row // 2
    for key, text in HELP:
        f18.draw(x1 + pad, y, key, (255, 255, 255))
        f14.draw(x1 + pad + key_w + gap, y, text, (202, 220, 252))
        y -= row
    f14.draw(x1 + pad, y1 + 22, '? 키 또는 ESC 로 닫기', (138, 147, 168))


CHARGE_WIDTH = 40       # 발사 준비 테두리가 안쪽으로 들어오는 깊이 (pixel)
CHARGE_ALPHA = 95       # 가장 바깥쪽 진하기 (안쪽으로 갈수록 옅어진다)
CHARGE_COLOR = (170, 178, 196)


def draw_charge_border(t, out=1.0):
    """발사 준비 ~ 빛이 날아가는 동안(t: Space 후 지난 시간, out: 사라지는 정도 1 -> 0):
    화면 가장자리에 안쪽으로 옅어지는 얇은 회색 테두리"""
    W, H = rl.W, rl.H
    fade_in = min(1.0, t / 0.12)                              # 짧게 서서히 나타난 뒤 일정하게 유지
    for i in range(CHARGE_WIDTH):
        alpha = int(CHARGE_ALPHA * fade_in * out * (1 - i / CHARGE_WIDTH) ** 2)
        if alpha > 0:
            draw_rectangle(i, i, W - 1 - i, H - 1 - i, *CHARGE_COLOR, alpha)
