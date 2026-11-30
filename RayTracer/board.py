import math

import raylogic as rl
from pico2d import *
from gfx import AMBER, BEAM_COLORS, CYAN, PORTAL_COLORS, font, thick_line
from piece import Piece


class Board:
    """스테이지 고정물: 벽, 광원, 목표, (스테이지에 미리 놓인 오브젝트)"""

    def __init__(self, stage):
        self.stage = stage
        self.reached = set()  # 빛이 도달한 목적지 번호 (발사가 끝난 뒤에 채워진다)
        self.fixed = [Piece(*o) for o in stage.get('fixed', [])]
        self.hit_time = {}    # 목적지 번호 -> 빛이 닿은 시각 (닿는 순간 터지는 효과용)

    def update(self):
        pass

    def draw(self):
        st = self.stage
        for w in st['walls']:
            thick_line(w[0], w[1], w[2], w[3], 8, (58, 69, 104))
        for p in self.fixed:
            p.draw()

        global _pairs
        _pairs = rl.get_portals(st)
        now = get_time()
        for i, pair in enumerate(_pairs):                  # 순간이동 포털 (같은 색 · 같은 글자끼리 짝)
            col = PORTAL_COLORS[i % len(PORTAL_COLORS)]
            flash_age = now - _flash[i] if i in _flash else None
            for e, (px, py) in enumerate(pair):
                draw_portal(px, py, col, now, 1 if e == 0 else -1, flash_age)
                font(14).draw(px - 4, py, 'AB'[i % 2], col)

        for i, (sx, sy, sa) in enumerate(rl.get_sources(st)):     # 광원은 자기 빛 색으로
            col = BEAM_COLORS[i % len(BEAM_COLORS)][0]
            draw_direction(sx, sy, sa, col)
            draw_circle(sx, sy, 12, *col, 255, True)
            draw_circle(sx, sy, 18, *col, 90)

        now = get_time()
        for i in list(self.hit_time):
            if i not in self.reached:
                del self.hit_time[i]                      # 다시 발사하면 초기화
        for i, (tx, ty) in enumerate(rl.get_targets(st)):
            if i in self.reached and i not in self.hit_time:
                self.hit_time[i] = now
            draw_target(tx, ty, now + i * 0.37, now - self.hit_time[i] if i in self.hit_time else None)


ARROW_START, ARROW_RANGE = 26, 48     # 방향 표시가 광원에서 떨어져 시작하는 거리, 흘러가는 길이
ARROW_SPEED = 32.0                    # 방향 표시가 흘러가는 속도 (pixel / sec)


def draw_direction(sx, sy, angle, col):
    """레이저가 나갈 방향: 광원에서 바깥으로 흘러가는 화살표(>) 3개"""
    a = math.radians(angle)
    d, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    for k in range(3):
        u = (get_time() * ARROW_SPEED + k * ARROW_RANGE / 3) % ARROW_RANGE    # 0 -> ARROW_RANGE 로 흘러간다
        r = ARROW_START + u
        alpha = int(230 * (1 - u / ARROW_RANGE))                             # 멀어질수록 흐려진다
        tip = (sx + d[0] * r, sy + d[1] * r)
        bx, by = sx + d[0] * (r - 8), sy + d[1] * (r - 8)
        for side in (1, -1):
            thick_line(bx + n[0] * 7 * side, by + n[1] * 7 * side, tip[0], tip[1], 3, col, alpha)


RIPPLE_EVERY = (1.6, 0.6)     # 물결 고리가 퍼지는 간격 (sec): 대기 중 / 빛이 닿은 뒤
SPIN = (40.0, 140.0)          # 점선 고리 회전 속도 (deg / sec): 대기 중 / 빛이 닿은 뒤


def draw_target(tx, ty, t, hit_age):
    """목적지: 도는 점선 고리 + 숨 쉬는 가운데 점 + 바깥으로 퍼지는 물결.
    hit_age: 빛이 닿은 뒤 지난 시간 (안 닿았으면 None) -> 호박색, 한 번 크게 터지고 더 빠르게 움직인다"""
    reached = hit_age is not None
    col = AMBER if reached else CYAN
    R = rl.TARGET_R
    k = 1 if reached else 0
    # 바깥으로 퍼지는 물결 고리
    every = RIPPLE_EVERY[k]
    for j in range(2):
        u = ((t + j * every / 2) % every) / every                 # 0 -> 1
        draw_circle(tx, ty, int(R + 4 + 18 * u), *col, int(110 * (1 - u)))
    # 빛이 닿는 순간 크게 한 번 터진다
    if reached and hit_age < 0.6:
        u = hit_age / 0.6
        for w in range(3):
            draw_circle(tx, ty, int(R + 6 + 44 * u) + w, *col, int(230 * (1 - u)))
        draw_circle(tx, ty, R - 2, 255, 240, 200, int(160 * (1 - u)), True)
    # 도는 점선 고리 (4조각)
    rot = t * SPIN[k]
    for q in range(4):
        a0 = rot + q * 90
        for step in range(5):                                     # 조각 하나 = 50도
            b0, b1 = math.radians(a0 + step * 10), math.radians(a0 + step * 10 + 10)
            thick_line(tx + R * math.cos(b0), ty + R * math.sin(b0), tx + R * math.cos(b1), ty + R * math.sin(b1), 2, col)
    draw_circle(tx, ty, R - 7, *col, 90)
    # 숨 쉬는 가운데 점
    pulse = 8 + 2 * math.sin(t * (7 if reached else 3.5))
    draw_circle(tx, ty, int(pulse) + 3, *col, 60, True)
    draw_circle(tx, ty, int(pulse), *col, 255, True)


# ---------------------------------------------------------------- 포털 이펙트
VORTEX_EVERY = 1.1      # 고리 하나가 바깥에서 가운데로 빨려 드는 시간 (sec)
SWIRL_SPEED = 150.0     # 나선 조각이 도는 속도 (deg / sec)
FLASH_TIME = 0.55       # 빛이 통과했을 때 번쩍임이 사라지는 시간 (sec)

_pairs = []             # 지금 그리는 스테이지의 포털 쌍
_flash = {}             # 포털 쌍 번호 -> 빛이 통과한 시각


def flash_portal(x, y):
    """빛이 (x, y) 근처 포털로 들어갔다: 그 포털 쌍의 양쪽을 번쩍이게 한다"""
    best, bi = None, None
    for i, pair in enumerate(_pairs):
        for px, py in pair:
            d = (px - x) ** 2 + (py - y) ** 2
            if best is None or d < best:
                best, bi = d, i
    if bi is not None:
        _flash[bi] = get_time()


def draw_portal(px, py, col, t, spin, flash_age):
    """포털: 안으로 빨려 드는 고리 + 도는 나선 조각 + (통과 시) 번쩍임.
    spin: 1 / -1 (입구와 출구가 서로 반대로 돈다)"""
    R = rl.PORTAL_R
    draw_circle(px, py, R + 6, *col, 45, True)
    # 바깥에서 가운데로 빨려 드는 고리 3개 (가운데로 갈수록 진해진다)
    for j in range(3):
        u = ((t + j * VORTEX_EVERY / 3) % VORTEX_EVERY) / VORTEX_EVERY    # 0 -> 1
        r = int((R + 10) * (1 - u)) + 2
        draw_circle(px, py, r, *col, int(40 + 150 * u * (1 - u) * 4 * 0.5))
    # 도는 나선 조각 3개
    rot = t * SWIRL_SPEED * spin
    for q in range(3):
        for step in range(6):                                      # 조각 하나 = 안쪽으로 휘어 들어가는 호
            a0 = math.radians(rot + q * 120 + step * 12 * spin)
            a1 = math.radians(rot + q * 120 + (step + 1) * 12 * spin)
            r0, r1 = R - 3 - step * 1.6, R - 3 - (step + 1) * 1.6
            thick_line(px + r0 * math.cos(a0), py + r0 * math.sin(a0), px + r1 * math.cos(a1), py + r1 * math.sin(a1),
                       2, col, int(220 - step * 25))
    draw_circle(px, py, R, *col, 255)
    draw_circle(px, py, R - 1, *col, 255)
    # 빛이 통과한 순간: 양쪽 포털이 번쩍이며 고리가 퍼진다
    if flash_age is not None and flash_age < FLASH_TIME:
        u = flash_age / FLASH_TIME
        draw_circle(px, py, R - 2, 255, 255, 255, int(190 * (1 - u)), True)
        for w in range(3):
            draw_circle(px, py, int(R + 4 + 34 * u) + w, *col, int(230 * (1 - u)))
