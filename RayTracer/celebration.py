"""모든 스테이지 클리어 축하 연출 (스테이지 선택 화면, 1~40 을 처음 모두 깬 직후 한 번).

전체가 하나의 '세기'(0 차분함 ~ 1 가장 정신없음) 곡선을 따라 자연스럽게 달아올랐다 가라앉는다.
  1) 달아오름: 1번째 열 -> 마지막 열 반짝임이 느리게 시작해 점점 빨라지고, 화면이 살살 떨리기 시작한다
  2) 발사: 화면 가운데에서 빛을 쏜다. 빛은 천천히 도는 금속판과 화면 테두리(금속 틀)에 반사되고,
     닿을 때마다 효과음 + 박스 파티클 + 화면/창 흔들림. 세기가 오르며 빛도, 반짝임도, 흔들림도 빨라지고 커진다
  3) 가라앉음: 마지막 몇 번의 반사 동안 빛이 느려지고 흔들림이 약해지며, 반짝임도 느려지다가 빛과 함께 사라진다
"""
import math
import random

import effects
import raylogic as rl
import sound
from pico2d import *
from gfx import BEAM_COLORS, KIND_COLOR, thick_line

BUILD_TIME = 2.6        # 빛을 쏘기 전 달아오르는 시간 (sec)
COL_TAIL = 2.5          # 한 번에 밝게 빛나는 열 수
COL_RATE = (5.0, 32.0)  # 열 반짝임 속도 (초당 열 수): 세기 0 일 때 ~ 1 일 때
SPEED = (650.0, 1900.0) # 빛 머리 속도 (pixel / sec): 세기 0 ~ 1
TRAIL_LEN = 1500.0      # 화면에 남는 빛줄기 길이 (pixel)
BOUNCES = 40            # 이만큼 반사하면 가라앉기 시작 (테두리 포함)
RISE, FALL = 0.25, 0.35 # 반사 횟수 중 앞 25% 동안 세기가 오르고, 뒤 35% 동안 내려간다
OUTRO_TIME = 1.6        # 마지막 반사 뒤 모두 사라지는 시간 (sec)
FRAME = 6               # 화면 테두리 금속 틀 두께 (pixel)
PLATE_LEN = 140
SOURCE = (rl.W // 2, rl.H // 2)       # 화면 가운데에서 쏜다
# 금속판 (x, y, 처음 각도, 초당 회전 각도)
PLATES = [(130, 300, 30, 40), (300, 470, 120, -55), (420, 170, 60, 35), (680, 440, 150, -45),
          (860, 260, 45, 60), (230, 130, 100, -30), (760, 130, 20, 50), (330, 300, 160, -65),
          (900, 470, 110, 45), (560, 530, 80, -40), (640, 250, 10, 55)]


def _smooth(x):
    """0~1 을 부드럽게 (처음과 끝이 완만한 곡선)"""
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _lerp(a, b, k):
    return a + (b - a) * k


class BounceLight:
    """화면 가운데에서 나와 금속판과 테두리에 반사되는 빛 한 줄기"""

    def __init__(self, on_hit):
        self.t = 0.0
        self.p = SOURCE
        a = math.radians(random.uniform(0, 360))
        self.d = (math.cos(a), math.sin(a))
        self.trail = [SOURCE]                # 빛줄기가 꺾인 점들
        self.flash = [0.0] * len(PLATES)     # 판이 빛을 받은 순간 1 -> 0
        self.frame_flash = 0.0               # 테두리가 빛을 받은 순간 1 -> 0
        self.bounces = 0
        self.alpha = 1.0                     # 1 -> 0 으로 사라진다
        self.on_hit = on_hit
        sound.play('shoot')

    def plates(self):
        out = []
        for x, y, ang, spin in PLATES:
            r = math.radians(ang + spin * self.t)
            dx, dy = math.cos(r) * PLATE_LEN / 2, math.sin(r) * PLATE_LEN / 2
            out.append(((x - dx, y - dy), (x + dx, y + dy)))
        return out

    def update(self, dt, speed, moving=True):
        self.t += dt
        self.flash = [max(0.0, f - 3.0 * dt) for f in self.flash]
        self.frame_flash = max(0.0, self.frame_flash - 3.0 * dt)
        if not moving:
            return
        segs = self.plates()
        left = speed * dt
        for _ in range(12):
            p, d = self.p, self.d
            best, hit = rl._hit_bounds(p, d), None
            for i, (a, b) in enumerate(segs):
                t = rl._hit_segment(p, d, a, b)
                if t is not None and t < best:
                    best, hit = t, i
            if best > left:
                self.p = (p[0] + d[0] * left, p[1] + d[1] * left)
                break
            q = (p[0] + d[0] * best, p[1] + d[1] * best)
            left -= best
            if hit is None:                            # 화면 테두리(금속 틀)
                nd = list(d)
                if q[0] <= 0.5 or q[0] >= rl.W - 0.5:
                    nd[0] = -nd[0]
                if q[1] <= 0.5 or q[1] >= rl.H - 0.5:
                    nd[1] = -nd[1]
                nd = tuple(nd)
                self.frame_flash = 1.0
            else:                                      # 금속판: 정반사
                a, b = segs[hit]
                ex, ey = b[0] - a[0], b[1] - a[1]
                el = math.hypot(ex, ey)
                n = (-ey / el, ex / el)
                dn = d[0] * n[0] + d[1] * n[1]
                nd = (d[0] - 2 * dn * n[0], d[1] - 2 * dn * n[1])
                self.flash[hit] = 1.0
            self.bounces += 1
            self.on_hit(q, d)
            self.p, self.d = q, rl._rot(nd, random.uniform(-2, 2))   # 같은 길만 돌지 않게 살짝 흔든다
            self.trail.append(q)
            if self.bounces >= BOUNCES:
                break
        self._trim()

    def _trim(self):
        pts = self.trail + [self.p]
        total, keep = 0.0, [self.p]
        for i in range(len(pts) - 1, 0, -1):
            a, b = pts[i - 1], pts[i]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            if total + seg >= TRAIL_LEN:
                u = (TRAIL_LEN - total) / seg if seg > 0 else 0
                keep.append((b[0] + (a[0] - b[0]) * u, b[1] + (a[1] - b[1]) * u))
                break
            total += seg
            keep.append(a)
        keep.reverse()
        self.trail = keep[:-1] if len(keep) > 1 else keep

    def draw(self):
        f0 = self.alpha
        col = KIND_COLOR['metal']
        W, H = rl.W, rl.H
        for x1, y1, x2, y2 in ((0, 0, W, FRAME), (0, H - FRAME, W, H), (0, 0, FRAME, H), (W - FRAME, 0, W, H)):
            draw_rectangle(x1, y1, x2, y2, *col, int(255 * f0), True)
            if self.frame_flash > 0:
                draw_rectangle(x1, y1, x2, y2, 255, 240, 200, int(200 * self.frame_flash * f0), True)
        for (a, b), f in zip(self.plates(), self.flash):
            if f > 0:
                thick_line(a[0], a[1], b[0], b[1], 14, (255, 240, 200), int(120 * f * f0))
            thick_line(a[0], a[1], b[0], b[1], 6, col, int(255 * f0))
        glow, core = BEAM_COLORS[0]
        draw_circle(*SOURCE, 12, *glow, int(255 * f0), True)
        draw_circle(*SOURCE, 18, *glow, int(90 * f0))
        pts = self.trail + [self.p]
        dist = 0.0
        for i in range(len(pts) - 1, 0, -1):
            a, b = pts[i - 1], pts[i]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            k = max(0.08, 1.0 - (dist + seg / 2) / TRAIL_LEN) * f0
            thick_line(a[0], a[1], b[0], b[1], 9, glow, int(30 * k))
            thick_line(a[0], a[1], b[0], b[1], 5, glow, int(80 * k))
            thick_line(a[0], a[1], b[0], b[1], 2, core, int(255 * k))
            dist += seg
        draw_circle(self.p[0], self.p[1], 5, 255, 255, 255, int(255 * f0), True)


class Celebration:
    """달아오름(열 반짝임) -> 발사 -> 정신없는 반사 -> 가라앉음"""

    def __init__(self, cols, sweep_only=False):
        self.cols = cols
        self.sweep_only = sweep_only     # True: 열 반짝임만 계속 반복 (미리보기용)
        self.t = 0.0
        self.phase = 'build'             # build / beam / outro / done
        self.outro_t = 0.0
        self.col_pos = 0.0               # 반짝이는 열 물결의 위치 (열 단위, 계속 늘어난다)
        self.light = None
        effects.fx.reset()

    @property
    def done(self):
        return self.phase == 'done'

    def strength(self):
        """지금 세기 (0~1)"""
        if self.phase == 'build':
            if self.sweep_only:
                return 0.8
            return _lerp(0.1, 0.55, _smooth(self.t / BUILD_TIME))        # 느리게 시작해서 점점
        if self.phase == 'beam':
            p = self.light.bounces / BOUNCES
            if p < RISE:
                return _lerp(0.55, 1.0, _smooth(p / RISE))               # 발사 직후 절정으로
            if p > 1 - FALL:
                return _lerp(1.0, 0.25, _smooth((p - (1 - FALL)) / FALL))  # 끝으로 갈수록 잦아든다
            return 1.0
        if self.phase == 'outro':
            return _lerp(0.25, 0.0, _smooth(self.outro_t / OUTRO_TIME))
        return 0.0

    def visibility(self):
        """반짝임 / 빛의 밝기 (가라앉을 때 서서히 사라진다)"""
        if self.phase == 'outro':
            return 1.0 - _smooth(self.outro_t / OUTRO_TIME)
        return 0.0 if self.phase == 'done' else 1.0

    def column_glow(self, col):
        """col 번째 열의 밝기 (0~1): 1번째 열 -> 마지막 열로 물결이 계속 지나간다"""
        if self.phase == 'done':
            return 0.0
        k = self.col_pos % (self.cols + COL_TAIL) - col
        return (1.0 - k / COL_TAIL) * self.visibility() if 0 <= k < COL_TAIL else 0.0

    def _on_hit(self, q, d):
        """빛이 판이나 테두리에 닿았다: 효과음 + 파티클 + 세기에 맞춘 흔들림"""
        s = self.strength()
        sound.play('metal')
        effects.fx.hit(q[0], q[1], d[0], d[1], 'metal')
        effects.fx.shake = max(effects.fx.shake, 0.45 + 0.55 * s)
        effects.fx.combo = 1 + int(s * (effects.COMBO_MAX - 1) / effects.COMBO_GROWTH)   # 흔들림 폭 배율 = 세기

    def update(self, dt):
        self.t += dt
        s = self.strength()
        self.col_pos += dt * _lerp(*COL_RATE, s)                  # 세기가 클수록 빠르게 반짝인다
        if self.phase == 'build':
            if not self.sweep_only:
                effects.fx.shake = max(effects.fx.shake, 0.9 * _smooth(self.t / BUILD_TIME)) # 발사 전 살살 -> 점점 크게 떨린다 (최대 약 4px)
                effects.fx.combo = 1
                if self.t >= BUILD_TIME:
                    self.phase, self.light = 'beam', BounceLight(self._on_hit)
        elif self.phase == 'beam':
            self.light.update(dt, _lerp(*SPEED, s))
            effects.fx.shake = max(effects.fx.shake, 0.35 * s)    # 반사 사이에도 계속 웅웅 떨린다
            if self.light.bounces >= BOUNCES:
                self.phase = 'outro'
        elif self.phase == 'outro':
            self.outro_t += dt
            self.light.update(dt, 0, moving=False)
            self.light.alpha = self.visibility()
            if self.outro_t >= OUTRO_TIME:
                self.phase = 'done'
        effects.fx.update()          # 파티클, 흔들림 감소, 창 흔들기

    def offset(self):
        """화면 흔들림 (dx, dy)"""
        return effects.fx.offset() if self.phase in ('build', 'beam', 'outro') else (0, 0)

    def draw(self):
        if self.light:
            self.light.draw()
        effects.fx.draw()            # 박스 파티클

    def stop(self):
        effects.fx.reset()           # 흔들던 창을 원래 자리로
