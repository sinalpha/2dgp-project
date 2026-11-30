"""키 조작 튜토리얼: 1번 스테이지를 처음 시작할 때, 화면 오른쪽 창에서 조작을 한 단계씩 안내한다.
게임은 멈추지 않고, 안내한 조작을 실제로 해 보면 다음 단계로 넘어간다.
play_mode 가 조작이 일어날 때마다 on(이름) 을 불러 알려 준다."""
from pico2d import *

from gfx import AMBER, BLOCK_COLOR as BLOCK, CYAN, font

PX1, PY1, PX2, PY2 = 584, 300, 976, 560          # 안내 창 (1번 스테이지 빛길 · 벽을 가리지 않는 오른쪽)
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
    ('마우스', '자리 고르기', ['마우스를 움직여 보세요.', '금속 판이 놓일 자리가 반투명하게', '미리 보입니다.'], 'move'),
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
        """play_mode 가 알려 주는 조작: move(거리) / rotate / place / pickup / undo / redo / remove / fire / success"""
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
        draw_rectangle(PX1, PY1, PX2, PY2, 14, 20, 36, 235, True)
        draw_rectangle(PX1, PY1, PX2, PY2, *AMBER, 255)
        font(14).draw(PX1 + 18, PY2 - 22, '키 조작 튜토리얼', AMBER)
        font(14).draw(PX2 - 52, PY2 - 22, '%d / %d' % (self.step + 1, len(STEPS)), GRAY)
        # 진행 점
        for i in range(len(STEPS)):
            cx = PX1 + 24 + i * 20
            if i < self.step or (i == self.step and self.done_t is not None):
                draw_circle(cx, PY2 - 44, 5, *GREEN, 255, True)
            elif i == self.step:
                draw_circle(cx, PY2 - 44, 5, *AMBER, 255, True)
            else:
                draw_circle(cx, PY2 - 44, 5, 58, 69, 104, 255, True)

        key, title, lines, cond = STEPS[self.step]
        done = self.done_t is not None
        if done and self.step == len(STEPS) - 1:
            self._draw_end()
            return
        y = PY2 - 84
        x = PX1 + 18
        if key:                                    # 키 모양 상자
            w = 14 + 6 * sum(2 if ord(c) > 127 else 1 for c in key)
            draw_rectangle(x, y - 14, x + w, y + 14, 42, 51, 80, 255, True)
            draw_rectangle(x, y - 14, x + w, y + 14, *(GREEN if done else CYAN), 255)
            font(14).draw(x + 7, y, key, WHITE)
            x += w + 14
        font(30).draw(x, y, title, GREEN if done else AMBER)
        y -= 44
        for line in lines:
            font(14).draw(PX1 + 18, y, line, WHITE)
            y -= 24

        # 지금 상태에 맞춘 도움말 / 진행 정도
        note = None
        if done:
            note, col = '잘했어요!', GREEN
        elif cond == 'move':
            note, col = '진행 %d%%' % min(99, self.moved * 100 // MOVE_NEED), GRAY
        elif cond == 'rotate':
            note, col = '회전 %d / %d' % (self.rotated, ROTATE_NEED), GRAY
        elif (cond == 'remove' or isinstance(cond, tuple) and not self.first) and not has_piece:
            note, col = '먼저 판을 하나 놓으세요', BLOCK
        elif isinstance(cond, tuple) and self.first:
            note, col = '좋아요, 이제 %s' % ('다른 곳에 놓기' if cond[2] == 'place' else 'Y 키'), CYAN
        elif cond == 'success' and beam and beam.done and not beam.success:
            note, col = '아쉬워요! 고쳐서 다시 Space (막히면 H)', BLOCK
        if note:
            font(14).draw(PX1 + 18, PY1 + 46, note, col)
        font(14).draw(PX1 + 18, PY1 + 18, 'Enter: 이 단계 건너뛰기   Tab: 튜토리얼 끄기', GRAY)

    def _draw_end(self):
        font(30).draw(PX1 + 18, PY2 - 90, END_TEXT[0], GREEN)
        y = PY2 - 140
        for line in END_TEXT[1:]:
            font(14).draw(PX1 + 18, y, line, WHITE)
            y -= 26

