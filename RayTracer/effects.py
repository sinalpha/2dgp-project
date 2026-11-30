"""연출 효과: 판(오브젝트)에 빛이 닿을 때의 박스 파티클 · 불꽃 줄기 · 퍼지는 고리와 화면 흔들림"""
import ctypes
import math
import random
import sys
from pico2d import *

import game_framework
from gfx import KIND_COLOR, thick_line

PARTICLES_PER_HIT = 18
LIFE_MIN, LIFE_MAX = 0.4, 0.85       # 파티클 수명 (sec)
SPEED_MIN, SPEED_MAX = 160.0, 520.0  # 처음 속도 (pixel / sec)
SPREAD = 1.6                         # 들어온 반대 방향에서 좌우로 퍼지는 각도 (rad)
GRAVITY = 520.0                      # 아래로 떨어지는 가속도 (pixel / sec^2)
DRAG = 2.2                           # 초당 줄어드는 속도 비율 (펑 터진 뒤 느려진다)
SPARKS_PER_HIT = 8                   # 빠르게 날아가는 불꽃 줄기 수
SPARK_SPEED = (520.0, 900.0)
SPARK_LIFE = (0.18, 0.35)
SPARK_TAIL = 0.045                   # 불꽃 꼬리 길이 = 속도 x 이 시간
RING_LIFE = 0.32                     # 닿은 자리에서 퍼지는 고리의 수명 (sec)
RING_RADIUS = 34.0                   # 고리가 가장 커졌을 때 반지름 (pixel)
SHAKE_ADD = 0.35                     # 한 번 닿을 때 더해지는 흔들림 세기 (0~1)
SHAKE_MAX_PX = 5.0                   # 흔들림이 가장 셀 때의 최대 이동 (pixel)
WINDOW_SHAKE_PX = 8.0               # 창 자체가 흔들리는 최대 이동 (pixel)
SHAKE_DECAY = 2.4                    # 초당 줄어드는 흔들림 세기
COMBO_GROWTH = 0.6                   # 한 번 발사에서 판에 닿을 때마다 흔들림 폭이 커지는 비율
COMBO_MAX = 5.0                      # 흔들림 폭 배율의 최대값 (화면 25px, 창 40px)


class Effects:
    """파티클 목록과 화면 흔들림. game_world 의 EFFECT 레이어에 한 개만 넣는다."""

    def __init__(self):
        self.particles = []      # [x, y, vx, vy, size, life, max_life, color]
        self.sparks = []         # [x, y, vx, vy, life, max_life, color]
        self.rings = []          # [x, y, life, color]
        self.shake = 0.0
        self.combo = 0           # 이번 발사에서 판에 닿은 횟수 (많을수록 크게 흔들린다)
        self.origin = None       # 흔들기 전 창 위치 (흔들리는 동안만 값이 있다)

    def power(self):
        """흔들림 폭 배율: 1번째 1배, 닿을 때마다 COMBO_GROWTH 씩 커진다"""
        return min(COMBO_MAX, 1.0 + COMBO_GROWTH * max(0, self.combo - 1))

    def new_shot(self):
        self.combo = 0

    def reset(self):
        self.particles.clear()
        self.sparks.clear()
        self.rings.clear()
        self.shake = 0.0
        self.combo = 0
        self.restore_window()

    def restore_window(self):
        """창을 원래 자리로 되돌린다"""
        if self.origin is not None:
            SDL_SetWindowPosition(sys.modules['pico2d.pico2d'].window, *self.origin)
            self.origin = None

    def shake_window(self):
        """윈도우 창 자체를 흔든다. 흔들림이 끝나면 처음 위치로 돌아온다"""
        if self.shake <= 0.0:
            self.restore_window()
            return
        win = sys.modules['pico2d.pico2d'].window
        if self.origin is None:
            x, y = ctypes.c_int(), ctypes.c_int()
            SDL_GetWindowPosition(win, ctypes.byref(x), ctypes.byref(y))
            self.origin = (x.value, y.value)
        amp = WINDOW_SHAKE_PX * self.shake * self.shake * self.power()
        SDL_SetWindowPosition(win, int(self.origin[0] + random.uniform(-amp, amp)),
                              int(self.origin[1] + random.uniform(-amp, amp)))

    def hit(self, x, y, dx, dy, kind):
        """(x, y) 에서 방향 (dx, dy) 로 들어온 빛이 판에 닿았다: 박스를 흩뿌리고 화면을 흔든다"""
        base = math.atan2(-dy, -dx)                       # 들어온 반대쪽으로 튄다
        col = KIND_COLOR.get(kind, (255, 182, 39))
        c = col                                          # 밝은 흰색 섞지 않고 재질 색만 쓴다
        for _ in range(PARTICLES_PER_HIT):
            a = base + random.uniform(-SPREAD, SPREAD)
            s = random.uniform(SPEED_MIN, SPEED_MAX)
            life = random.uniform(LIFE_MIN, LIFE_MAX)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s,
                                   random.randint(3, 9), life, life, c])
        for _ in range(SPARKS_PER_HIT):
            a = base + random.uniform(-SPREAD * 0.8, SPREAD * 0.8)
            s = random.uniform(*SPARK_SPEED)
            life = random.uniform(*SPARK_LIFE)
            self.sparks.append([x, y, math.cos(a) * s, math.sin(a) * s, life, life, c])
        self.rings.append([x, y, RING_LIFE, c])
        self.combo += 1
        self.shake = min(1.0, self.shake + SHAKE_ADD)

    def offset(self):
        """이번 프레임 화면 이동량 (dx, dy) (pixel)"""
        amp = SHAKE_MAX_PX * self.shake * self.shake * self.power()
        return random.uniform(-amp, amp), random.uniform(-amp, amp)

    def update(self):
        dt = game_framework.frame_time
        self.shake = max(0.0, self.shake - SHAKE_DECAY * dt)
        drag = max(0.0, 1.0 - DRAG * dt)
        for p in self.particles:
            p[2] *= drag
            p[3] = p[3] * drag - GRAVITY * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[5] -= dt
        self.particles = [p for p in self.particles if p[5] > 0]
        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
        self.sparks = [s for s in self.sparks if s[4] > 0]
        for r in self.rings:
            r[2] -= dt
        self.rings = [r for r in self.rings if r[2] > 0]
        self.shake_window()

    def draw(self):
        for x, y, life, c in self.rings:                     # 닿은 자리에서 퍼지는 고리 (두 겹)
            k = 1.0 - life / RING_LIFE
            r = 6 + RING_RADIUS * (1.0 - (1.0 - k) ** 3)
            a = int(220 * (1.0 - k))
            draw_circle(x, y, int(r), c[0], c[1], c[2], a, False)
            draw_circle(x, y, int(r) + 1, c[0], c[1], c[2], a // 2, False)
            if k < 0.35:                                     # 처음 잠깐 번쩍
                draw_circle(x, y, int(10 * (1.0 - k / 0.35)) + 2, c[0], c[1], c[2], int(160 * (1.0 - k / 0.35)), True)
        for x, y, vx, vy, life, max_life, c in self.sparks:  # 불꽃 줄기: 속도 방향으로 꼬리를 끈다
            alpha = int(255 * life / max_life)
            draw_line(x - vx * SPARK_TAIL, y - vy * SPARK_TAIL, x, y, c[0], c[1], c[2], alpha // 2)
            thick_line(x - vx * SPARK_TAIL * 0.5, y - vy * SPARK_TAIL * 0.5, x, y, 2, c, alpha)
        for x, y, vx, vy, size, life, max_life, c in self.particles:
            k = life / max_life
            h = size / 2 * (0.4 + 0.6 * k)                  # 사라지면서 작아진다
            alpha = int(255 * k)
            g = h * 2.2                                      # 은은한 빛 번짐
            draw_rectangle(x - g, y - g, x + g, y + g, c[0], c[1], c[2], alpha // 6, True)
            draw_rectangle(x - h, y - h, x + h, y + h, c[0], c[1], c[2], alpha, True)


fx = Effects()
