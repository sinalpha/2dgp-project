"""튜토리얼: 새 기능(새 블록 / 포털 / 목적지 여러 개)이 처음 나오는 스테이지에서 설명 창을 띄운다.
창 안에는 실제 빛 계산(raylogic.trace)으로 만든 작은 시범 장면이 반복 재생된다."""
import math

import beam
import board
import raylogic as rl
from pico2d import *
from gfx import AMBER, BEAM_COLORS, PORTAL_COLORS, thick_line, font
from piece import Piece

ORDER = ['metal', 'glass', 'matte', 'portal', 'multi']     # 한 스테이지에 여러 개가 처음 나오면 이 순서로

PX1, PY1, PX2, PY2 = 200, 70, 800, 560                      # 설명 창
BX1, BY1, BX2, BY2 = 230, 300, 770, 480                     # 시범 장면 상자
BCX, BCY = (BX1 + BX2) // 2, (BY1 + BY2) // 2
DEMO_SPEED = 420.0      # 시범 빛 속도 (pixel / sec)
DEMO_HOLD = 1.3         # 빛이 다 간 뒤 머무는 시간 (sec)

TEXT = {
    'metal': ('새 블록: 금속 판', ['빛을 거울처럼 반사합니다', '닿을 때마다 에너지 -5',
                              '클릭으로 놓고 R / 마우스 휠로 15도씩 돌리세요']),
    'glass': ('새 블록: 유리 프리즘', ['빛이 통과하면서 25도 꺾입니다', '닿을 때마다 에너지 -10',
                                 '여러 장을 지나면 꺾임이 쌓입니다']),
    'matte': ('새 블록: 매트 블록', ['빛이 3갈래로 흩어집니다', '에너지 -20 뒤 세 갈래가 나눠 가집니다',
                                '갈라진 빛은 약하니 판을 아껴 쓰세요']),
    'portal': ('새 장치: 순간이동 포털', ['같은 글자의 포털끼리 이어져 있습니다', '들어간 빛은 짝 포털에서 같은 방향으로 나옵니다',
                                     '포털은 고정이고 에너지는 줄지 않습니다']),
    'multi': ('목적지가 여러 개', ['모든 목적지에 빛이 닿아야 클리어입니다', '빛을 갈라서 여러 곳에 보내 보세요',
                              '닿은 목적지는 호박색으로 바뀝니다']),
}


def features_of(stage):
    f = set(stage['inventory'])
    if rl.get_portals(stage):
        f.add('portal')
    if len(rl.get_targets(stage)) > 1:
        f.add('multi')
    return f


def introduced_at(idx):
    """idx 번 스테이지에서 처음 나오는 기능들 (ORDER 순서)"""
    before = set()
    for s in rl.STAGES[:idx]:
        before |= features_of(s)
    new = features_of(rl.STAGES[idx]) - before
    return [k for k in ORDER if k in new]


def used_in(idx):
    """idx 번 스테이지에 쓰이는 기능들 (I 키로 다시 보기)"""
    f = features_of(rl.STAGES[idx])
    return [k for k in ORDER if k in f]


# ---------------------------------------------------------------- 시범 장면
def _box_walls():
    return [(BX1, BY1, BX2, BY1), (BX2, BY1, BX2, BY2), (BX2, BY2, BX1, BY2), (BX1, BY2, BX1, BY1)]


def _scene(kind):
    """(stage, pieces): 상자 안에서 빛이 기능대로 움직이는 작은 스테이지. 목적지는 빛길 위에 자동으로 둔다"""
    src = (BX1 + 30, BCY, 0)
    pieces, portals, keep = [], [], 1
    if kind == 'metal':
        src = (BX1 + 30, BCY - 45, 0)
        pieces = [('metal', BCX - 40, BCY - 45, 45)]
    elif kind == 'glass':
        src = (BX1 + 30, BCY - 55, 0)
        pieces = [('glass', BCX - 120, BCY - 55, 90)]
    elif kind in ('matte', 'multi'):
        pieces = [('matte', BCX + 60, BCY, 75)]
        keep = 3 if kind == 'matte' else 2
    elif kind == 'portal':
        src = (BX1 + 30, BCY - 45, 0)
        portals = [((BCX - 90, BCY - 45), (BCX + 40, BCY + 45))]
    stage = {'source': src[:2], 'source_angle': src[2], 'target': (-999, -999),
             'walls': _box_walls(), 'inventory': {}, 'portals': portals}
    res = rl.trace(stage, pieces)
    # 상자 벽에서 끝난 빛줄기마다 목적지를 하나씩 (끝 쪽 70~80% 지점)
    finals = [p for p in res['paths'] if any(abs(p[2] - x) < 1 and abs(p[3] - y) < 1 for x, y, w in res['ends'] if w == 'wall')]
    targets = []
    for p in sorted(finals, key=lambda p: -math.hypot(p[2] - p[0], p[3] - p[1]))[:keep]:
        for f in (0.75, 0.6, 0.85, 0.5):
            c = (p[0] + (p[2] - p[0]) * f, p[1] + (p[3] - p[1]) * f)
            trial = dict(stage, targets=targets + [c])
            trial.pop('target')
            r2 = rl.trace(trial, pieces)
            if len(r2['reached']) == len(targets) + 1:
                targets.append(c)
                break
    stage.pop('target')
    stage['targets'] = targets
    return stage, pieces


class Tutorial:
    def __init__(self, kinds):
        self.kinds = kinds
        self.page = 0
        self._load()

    def _load(self):
        self.t = 0.0
        self.stage, self.pieces = _scene(self.kinds[self.page])
        self.res = rl.trace(self.stage, self.pieces)
        # 목적지마다 빛이 닿는 거리
        self.reach = {}
        for x1, y1, x2, y2, e, d0, e_end, si in self.res['paths']:
            for ti, (tx, ty) in enumerate(self.stage['targets']):
                if abs(math.hypot(x2 - tx, y2 - ty) - rl.TARGET_R) < 1.5:
                    self.reach[ti] = min(self.reach.get(ti, 1e9), d0 + math.hypot(x2 - x1, y2 - y1))
        self.portal_dist = [h[0] for h in self.res['hits'] if h[1] == 'portal']

    @property
    def finished(self):
        return self.page >= len(self.kinds)

    def next(self):
        self.page += 1
        if not self.finished:
            self._load()

    def update(self, dt):
        self.t += dt
        if self.t > self.res['total'] / DEMO_SPEED + DEMO_HOLD:       # 다시 처음부터
            self.t = 0.0

    def draw(self):
        W, H = rl.W, rl.H
        draw_rectangle(0, 0, W - 1, H - 1, 14, 20, 36, 170, True)          # 게임 화면을 어둡게
        draw_rectangle(PX1, PY1, PX2, PY2, 20, 28, 48, 250, True)
        draw_rectangle(PX1, PY1, PX2, PY2, *AMBER, 255)
        kind = self.kinds[self.page]
        title, lines = TEXT[kind]
        font(30).draw(PX1 + 30, PY2 - 38, title, AMBER)
        if len(self.kinds) > 1:
            font(14).draw(PX2 - 70, PY2 - 34, '%d / %d' % (self.page + 1, len(self.kinds)), (138, 147, 168))
        # 시범 장면
        draw_rectangle(BX1, BY1, BX2, BY2, 10, 14, 26, 255, True)
        draw_rectangle(BX1, BY1, BX2, BY2, 58, 69, 104, 255)
        now = get_time()
        dist = self.t * DEMO_SPEED
        for i, pair in enumerate(self.stage['portals']):
            col = PORTAL_COLORS[i % len(PORTAL_COLORS)]
            passed = [d for d in self.portal_dist if d <= dist]
            age = (dist - passed[-1]) / DEMO_SPEED if passed else None
            for e, (px, py) in enumerate(pair):
                board.draw_portal(px, py, col, now, 1 if e == 0 else -1, age)
                font(14).draw(px - 4, py, 'A', col)
        for p in self.pieces:
            Piece(*p).draw()
        self._draw_light(dist)
        sx, sy = self.stage['source']
        glow = BEAM_COLORS[0][0]
        board.draw_direction(sx, sy, self.stage['source_angle'], glow)
        draw_circle(sx, sy, 12, *glow, 255, True)
        for ti, (tx, ty) in enumerate(self.stage['targets']):
            d = self.reach.get(ti)
            hit_age = (dist - d) / DEMO_SPEED if d is not None and dist >= d else None
            board.draw_target(tx, ty, now + ti * 0.37, hit_age)
        # 설명
        y = BY1 - 40
        for line in lines:
            font(18).draw(PX1 + 40, y, line, (230, 236, 250))
            y -= 36
        last = self.page == len(self.kinds) - 1
        font(14).draw(PX1 + 40, PY1 + 22, 'Space / Enter / 클릭: %s' % ('시작하기' if last else '다음'), AMBER)
        font(14).draw(PX2 - 200, PY1 + 22, 'I 키: 튜토리얼 다시 보기', (138, 147, 168))

    def _draw_light(self, D):
        glow, core = BEAM_COLORS[0]
        for x1, y1, x2, y2, e, d0, e_end, si in self.res['paths']:
            length = math.hypot(x2 - x1, y2 - y1)
            if D <= d0 or length < 1e-6:
                continue
            f = min(1.0, (D - d0) / length)
            bx, by = x1 + (x2 - x1) * f, y1 + (y2 - y1) * f
            k = beam.alpha_scale(e + (e_end - e) * f / 2)
            thick_line(x1, y1, bx, by, 9, glow, int(28 * k))
            thick_line(x1, y1, bx, by, 5, glow, int(70 * k))
            thick_line(x1, y1, bx, by, 2, core, int(255 * k))
