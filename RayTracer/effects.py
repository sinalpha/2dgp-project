"""연출 효과: 판(오브젝트)에 빛이 닿을 때의 박스 파티클과 화면 흔들림"""
import ctypes
import math
import random
import sys
from pico2d import *

import game_framework
from gfx import KIND_COLOR

PARTICLES_PER_HIT = 10
LIFE_MIN, LIFE_MAX = 0.35, 0.7       # 파티클 수명 (sec)
SPEED_MIN, SPEED_MAX = 120.0, 360.0  # 처음 속도 (pixel / sec)
GRAVITY = 520.0                      # 아래로 떨어지는 가속도 (pixel / sec^2)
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
        for _ in range(PARTICLES_PER_HIT):
            a = base + random.uniform(-1.3, 1.3)
            s = random.uniform(SPEED_MIN, SPEED_MAX)
            life = random.uniform(LIFE_MIN, LIFE_MAX)
            c = col                                  # 밝은 흰색 섞지 않고 재질 색만 쓴다
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s,
                                   random.randint(3, 7), life, life, c])
        self.combo += 1
        self.shake = min(1.0, self.shake + SHAKE_ADD)

    def offset(self):
        """이번 프레임 화면 이동량 (dx, dy) (pixel)"""
        amp = SHAKE_MAX_PX * self.shake * self.shake * self.power()
        return random.uniform(-amp, amp), random.uniform(-amp, amp)

    def update(self):
        dt = game_framework.frame_time
        self.shake = max(0.0, self.shake - SHAKE_DECAY * dt)
        for p in self.particles:
            p[3] -= GRAVITY * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[5] -= dt
        self.particles = [p for p in self.particles if p[5] > 0]
        self.shake_window()

    def draw(self):
        for x, y, vx, vy, size, life, max_life, c in self.particles:
            h = size / 2
            alpha = int(255 * life / max_life)
            draw_rectangle(x - h, y - h, x + h, y + h, c[0], c[1], c[2], alpha, True)


fx = Effects()
