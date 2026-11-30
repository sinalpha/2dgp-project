"""키 조작 튜토리얼: 1번 스테이지를 처음 시작할 때, 화면 오른쪽 창에서 조작을 한 단계씩 안내한다.
게임은 멈추지 않고, 안내한 조작을 실제로 해 보면 다음 단계로 넘어간다.
play_mode 가 조작이 일어날 때마다 on(이름) 을 불러 알려 준다."""
from pico2d import *

import raylogic as rl
from gfx import AMBER, BLOCK_COLOR as BLOCK, CYAN, font, line_h, text_w, wrap

# 안내 창: 오른쪽 위(상단 표시줄 바로 아래)에 붙이고, 크기는 글자 폭 · 줄 수에 맞춰 늘어난다
PX2, PY2 = rl.W - 24, rl.H - 80
MIN_W = 392             # 창의 최소 폭 (1번 스테이지 빛길 · 벽을 가리지 않는 폭)
MAX_W = rl.W - 48       # 창의 최대 폭 (화면 밖으로 나가지 않게)
MIN_Y = 100             # 창 아래쪽 한계 (에너지 게이지 위)
PAD = 18                # 창 안쪽 여백
DONE_HOLD = 0.7         # 단계를 마친 뒤 체크 표시를 보여 주는 시간 (sec)
END_HOLD = 3.0          # 마지막 단계를 마친 뒤 창이 머무는 시간 (sec)
MOVE_NEED = 250         # 마우스를 이만큼(pixel) 움직이면 1단계 완료
ROTATE_NEED = 2         # 회전을 이만큼 하면 2단계 완료

GREEN = (120, 236, 96)
GRAY = (138, 147, 168)
WHITE = (230, 236, 250)

# (키, 제목, 설명 줄들, 완료 조건)
# 완료 조건: 조작 이름 하나 / ('then', 앞 조작, 뒤 조작) / 'enter'(Enter 로 넘기기)
STEPS = [
    ('1 / 2 / 3', '판 고르기', ['숫자 키로 놓을 판을 고릅니다.', '1 금속 판 · 2 유리 프리즘 · 3 매트 블록',
                              '고른 판은 위쪽 표시줄에 밝게 표시됩니다.', '지금은 금속 판뿐이니 1 을 눌러 보세요.'], 'select'),
    ('마우스','자리 고르기', ['마우스를 움직여 보세요.', '금속 판이 놓일 자리가 반투명하게', '미리 보입니다.'], 'move'),
    ('R / 휠', '회전하기', ['R 키나 마우스 휠로 판을', '15도씩 돌립니다. 두 번 돌려 보세요.'], 'rotate'),
    ('왼쪽 클릭', '판 놓기', ['원하는 자리에서 클릭하면', '금속 판이 놓입니다.', '(10픽셀 격자에 맞춰집니다)'], 'place'),
    ('클릭', '옮기기', ['놓은 판을 클릭하면 다시 집어 듭니다.', '집은 판을 다른 곳에 놓아 보세요.'],
     ('then', 'pickup', 'place')),
    ('Z / Y', '되돌리기 · 다시하기', ['Z 로 방금 놓은 판을 되돌리고,', 'Y 로 다시 놓아 보세요.'], ('then', 'undo', 'redo')),
    ('우클릭', '치우기', ['판 근처를 우클릭하면 치워집니다.', 'X 키는 놓은 판을 모두 치웁니다.'], 'remove'),
    ('Space', '빛 발사', ['판을 다시 놓고 Space 로', '빛을 쏘아 보세요.'], 'fire'),
    ('', '목표에 빛 보내기', ['빛이 호박색 목표에 닿으면 성공!', '실패하면 판 위치 · 각도를 고쳐', '다시 Space 를 누르세요.'], 'success'),
]
END_TEXT = ['튜토리얼 완료!', 'N / Enter: 다음 스테이지', '? 키: 조작 안내 · H: 정답 보기 · P: 일시정지']


class Guide:
    def __init__(self):
        self.step = 0
        self.done_t = None        # 지금 단계를 마친 뒤 지난 시간 (마치기 전이면 None)
        self.moved = 0.0
        self.rotated = 0
        self.first = None         # ('then', 앞, 뒤) 단계에서 앞 조작을 했는가
        self.closed = False

    @property
    def finished(self):
        return self.step >= len(STEPS)

    @property
    def completed(self):
        """마지막 단계까지 마쳤는가 (완료 창이 떠 있는 동안 포함)"""
        return self.finished or (self.step == len(STEPS) - 1 and self.done_t is not None)

    def _clear(self):
        """지금 단계 완료 처리"""
        if self.done_t is None:
            self.done_t = 0.0

    def on(self, action, amount=1.0):
        """play_mode 가 알려 주는 조작: select / move(거리) / rotate / place / pickup / undo / redo / remove / fire / success"""
        if self.finished or self.done_t is not None:
            return
        cond = STEPS[self.step][3]
        if cond == 'move' and action == 'move':
            self.moved += amount
            if self.moved >= MOVE_NEED:
                self._clear()
        elif cond == 'rotate' and action == 'rotate':
            self.rotated += 1
            if self.rotated >= ROTATE_NEED:
                self._clear()
        elif isinstance(cond, tuple):
            _, a, b = cond
            if action == a:
                self.first = True
            elif action == b and self.first:
                self._clear()
        elif cond == action:
            self._clear()

    def skip_step(self):
        """Enter: 지금 단계 건너뛰기"""
        if not self.finished:
            self._clear()

    def update(self, dt):
        if self.done_t is None:
            return
        self.done_t += dt
        hold = END_HOLD if self.step == len(STEPS) - 1 else DONE_HOLD
        if self.done_t >= hold:
            self.step += 1
            self.done_t = None
            self.first = None
            if self.finished:
                self.closed = True

    def draw(self, has_piece, beam):
        """has_piece: 판이 놓여 있는가, beam: 지금 빛 (발사 전이면 None)"""
        if self.finished:
            return
        key, title, lines, cond = STEPS[self.step]
        done = self.done_t is not None
        ending = done and self.step == len(STEPS) - 1
        f14, f30 = font(14), font(30)
        footer = 'Enter: 이 단계 건너뛰기   Tab: 튜토리얼 끄기'

        # 1) 내용을 모으고 폭을 재서 창 크기를 정한다 (글꼴이 달라도 글자가 잘리지 않게)
        if ending:
            title_txt, body, note, key = END_TEXT[0], END_TEXT[1:], None, ''
            title_col = GREEN
        else:
            title_txt, body, note = title, lines, self._note(cond, done, has_piece, beam)
            title_col = GREEN if done else AMBER
        key_w = text_w(f14, key) + 16 if key else 0
        tfont = f30
        need = max([key_w + 14 * bool(key) + text_w(f30, title_txt), text_w(f14, footer),
                    text_w(f14, '키 조작 튜토리얼') + 80, 24 + 20 * len(STEPS)] +
                   [text_w(f14, t) for t in body] + ([text_w(f14, note[0])] if note else []))
        w = max(MIN_W, min(MAX_W, need + PAD * 2))
        inner = w - PAD * 2
        if key_w + 14 * bool(key) + text_w(f30, title_txt) > inner:     # 그래도 넓으면 제목 글자를 줄인다
            tfont = f14
        body = [part for t in body for part in wrap(f14, t, inner)]
        h14 = line_h(f14)
        row = max(24, h14 + 10)
        title_h = max(line_h(tfont), 28 if key else 0)
        h = PAD + 22 + 22 + title_h + 18 + row * len(body) + (row if note else 0) + (0 if ending else row) + PAD
        x1, y2 = PX2 - w, PY2
        y1 = max(MIN_Y, y2 - h)

        # 2) 그리기 (pico2d 글자는 y 가 줄의 가운데)
        draw_rectangle(x1, y1, PX2, y2, 14, 20, 36, 235, True)
        draw_rectangle(x1, y1, PX2, y2, *AMBER, 255)
        x = x1 + PAD
        y = y2 - PAD - 4
        f14.draw(x, y, '키 조작 튜토리얼', AMBER)
        num = '%d / %d' % (self.step + 1, len(STEPS))
        f14.draw(PX2 - PAD - text_w(f14, num), y, num, GRAY)
        y -= 22
        for i in range(len(STEPS)):                                       # 진행 점
            cx = x + 6 + i * 20
            if i < self.step or (i == self.step and done):
                c = GREEN
            elif i == self.step:
                c = AMBER
            else:
                c = (58, 69, 104)
            draw_circle(cx, y, 5, *c, 255, True)
        y -= 22 + title_h // 2
        tx = x
        if key:                                                           # 키 모양 상자
            draw_rectangle(tx, y - 14, tx + key_w, y + 14, 42, 51, 80, 255, True)
            draw_rectangle(tx, y - 14, tx + key_w, y + 14, *(GREEN if done else CYAN), 255)
            f14.draw(tx + 8, y, key, WHITE)
            tx += key_w + 14
        tfont.draw(tx, y, title_txt, title_col)
        y -= title_h // 2 + 18 + row // 2
        for t in body:
            f14.draw(x, y, t, WHITE)
            y -= row
        if note:
            f14.draw(x, y, note[0], note[1])
        if not ending:
            f14.draw(x, y1 + PAD, footer, GRAY)

    def _note(self, cond, done, has_piece, beam):
        """지금 상태에 맞춘 도움말 / 진행 정도: (글자, 색) 또는 None"""
        if done:
            return '잘했어요!', GREEN
        if cond == 'move':
            return '진행 %d%%' % min(99, self.moved * 100 // MOVE_NEED), GRAY
        if cond == 'rotate':
            return '회전 %d / %d' % (self.rotated, ROTATE_NEED), GRAY
        if (cond == 'remove' or isinstance(cond, tuple) and not self.first) and not has_piece:
            return '먼저 판을 하나 놓으세요', BLOCK
        if isinstance(cond, tuple) and self.first:
            return '좋아요, 이제 %s' % ('다른 곳에 놓기' if cond[2] == 'place' else 'Y 키'), CYAN
        if cond == 'success' and beam and beam.done and not beam.success:
            return '아쉬워요! 고쳐서 다시 Space (막히면 H)', BLOCK
        return None


# ---------------------------------------------------------------- 튜토리얼 할지 묻는 창
ASK_W, ASK_H = 560, 230
BTN_W, BTN_H = 200, 48
ASK_BUTTONS = ['튜토리얼 하기', '건너뛰기']


class Ask:
    """1번 스테이지를 처음 시작할 때 튜토리얼을 바로 띄우지 않고, 먼저 할지 버튼으로 묻는다"""

    def __init__(self):
        self.sel = 0          # 고른 버튼 (0: 튜토리얼 하기, 1: 건너뛰기)

    def _box(self):
        x1, y1 = (rl.W - ASK_W) // 2, (rl.H - ASK_H) // 2
        return x1, y1, x1 + ASK_W, y1 + ASK_H

    def buttons(self):
        """버튼별 (x1, y1, x2, y2)"""
        x1, y1, x2, y2 = self._box()
        cx, by = (x1 + x2) // 2, y1 + 50
        return [(cx - 20 - BTN_W, by, cx - 20, by + BTN_H), (cx + 20, by, cx + 20 + BTN_W, by + BTN_H)]

    def button_at(self, x, y):
        for i, (bx1, by1, bx2, by2) in enumerate(self.buttons()):
            if bx1 <= x <= bx2 and by1 <= y <= by2:
                return i
        return None

    def draw(self):
        draw_rectangle(0, 0, rl.W - 1, rl.H - 1, 14, 20, 36, 170, True)          # 게임 화면을 어둡게
        x1, y1, x2, y2 = self._box()
        draw_rectangle(x1, y1, x2, y2, 20, 28, 48, 250, True)
        draw_rectangle(x1, y1, x2, y2, *AMBER, 255)
        f30, f14 = font(30), font(14)
        title = '튜토리얼을 진행할까요?'
        sub = '조작 방법을 한 단계씩 따라 하며 익힙니다'
        f30.draw((rl.W - text_w(f30, title)) / 2, y2 - 48, title, AMBER)
        f14.draw((rl.W - text_w(f14, sub)) / 2, y2 - 92, sub, WHITE)
        for i, (bx1, by1, bx2, by2) in enumerate(self.buttons()):
            on = i == self.sel
            col = AMBER if i == 0 else GRAY
            if on:
                draw_rectangle(bx1, by1, bx2, by2, *col, 60, True)
            draw_rectangle(bx1, by1, bx2, by2, *(col if on else (58, 69, 104)), 255)
            label = ASK_BUTTONS[i]
            font(18).draw((bx1 + bx2 - text_w(font(18), label)) / 2, (by1 + by2) / 2, label, col if on else WHITE)
        hint = '나중에 I 키로 다시 볼 수 있습니다'
        f14.draw((rl.W - text_w(f14, hint)) / 2, y1 + 24, hint, GRAY)
