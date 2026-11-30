"""스테이지 편집기: 광원 · 목적지 · 벽 · 포털과 해답 판을 놓아 커스텀 스테이지를 만든다.
Space 로 해답 판에 빛을 쏘아 깰 수 있는지 확인해야 E 로 내보낼 수 있다 (custom_stages 폴더 + 클립보드)."""
import copy
import math
import os
from pico2d import *

import board as board_mod
import custom_stages as cs
import effects
import game_framework
import raylogic as rl
from background import Background, blocked, NO_PLACE_R
from beam import Beam
from board import Board
from gfx import AMBER, BEAM_COLORS, BLOCK_COLOR, CYAN, KIND_COLOR, PORTAL_COLORS, font, text_w, thick_line
from piece import Piece

H = rl.H
TOP_Y = cs.TOP_Y
SPOT_GAP = 45            # 광원 · 목적지 · 포털끼리 떨어져야 하는 거리
PICK_R = 25              # 이 거리 안을 클릭하면 놓인 것을 집어 든다
WALL_MIN = 20            # 벽의 최소 길이
MSG_TIME = 4.0           # 알림 글자가 떠 있는 시간 (sec)
GREEN = (120, 236, 96)
GRAY = (138, 147, 168)

# (도구, 이름, 키)
TOOLS = [('source', '광원', SDLK_1), ('target', '목적지', SDLK_2), ('wall', '벽', SDLK_3),
         ('portal', '포털', SDLK_4), ('metal', '금속 판', SDLK_5), ('glass', '유리 프리즘', SDLK_6),
         ('matte', '매트 블록', SDLK_7)]
TOOL_W, TOOL_GAP, TOOL_X = 132, 6, 14

# 다른 모드가 편집기를 열기 전에 정한다
start_data = None        # 편집할 스테이지 (None 이면 새로 만들기)
start_path = None        # 그 스테이지 파일 (None 이면 내보낼 때 새 파일)

data = None
path = None
tool = 'source'
src_angle = 0            # 광원 방향 (0 ~ 345, 15도씩)
piece_angle = 45         # 해답 판 각도 (0 ~ 165)
mouse = (rl.W // 2, H // 2)
drag = None              # 벽을 그리기 시작한 점
pending = None           # 포털 첫 번째 자리 (짝을 기다리는 중)
history = []             # Z 되돌리기용 이전 상태
beam = None              # 확인 발사한 빛
verified = False         # 지금 배치로 깰 수 있음을 확인했는가
checking = False         # 확인 발사한 빛이 날아가는 중
dirty = False            # 내보내지 않은 변경이 있는가
leaving = False          # ESC 를 한 번 눌러 나가기를 확인하는 중
msg = None               # (글자, 색, 시각)


# ---------------------------------------------------------------- 도우미
def say(text, col=(230, 236, 250)):
    global msg
    msg = (text, col, get_time())


def stage():
    return cs.to_stage(data)


def snap(v):
    return int(round(v / 10) * 10)


def spots(skip=None):
    """광원 · 목적지 · 포털 위치 (skip 은 빼고)"""
    pts = [s[:2] for s in data['sources']] + list(data['targets']) + [c for pair in data['portals'] for c in pair]
    if pending:
        pts.append(pending)
    return [p for p in pts if p is not skip]


def spot_ok(x, y):
    """광원 · 목적지 · 포털을 놓을 수 있는 자리인가"""
    if not (20 <= x <= rl.W - 20 and 20 <= y <= TOP_Y - 20):
        return False
    if any(math.hypot(x - px, y - py) < SPOT_GAP for px, py in spots()):
        return False
    return not any(math.hypot(x - p[1], y - p[2]) < NO_PLACE_R for p in data['solution'])


def piece_ok(x, y):
    return 0 <= x < rl.W and 0 <= y < H and not blocked(stage(), x, y)


def changed():
    """배치가 바뀌었다: 확인 결과는 무효"""
    global beam, verified, dirty, leaving, checking
    beam = None
    verified = checking = False
    dirty = True
    leaving = False


def remember():
    history.append(copy.deepcopy(data))
    del history[:-100]


def limit_reached(kind):
    if kind == 'source' and len(data['sources']) >= cs.MAX_SOURCES:
        return '광원은 %d개까지 놓을 수 있습니다' % cs.MAX_SOURCES
    if kind == 'target' and len(data['targets']) >= cs.MAX_TARGETS:
        return '목적지는 %d개까지 놓을 수 있습니다' % cs.MAX_TARGETS
    if kind == 'portal' and len(data['portals']) >= cs.MAX_PORTALS:
        return '포털은 %d쌍까지 놓을 수 있습니다' % cs.MAX_PORTALS
    if kind in rl.MATERIALS and len(data['solution']) >= cs.MAX_PIECES:
        return '해답 판은 %d장까지 놓을 수 있습니다' % cs.MAX_PIECES
    if kind == 'wall' and len(data['walls']) >= cs.MAX_WALLS:
        return '벽은 %d개까지 놓을 수 있습니다' % cs.MAX_WALLS
    return None


# ---------------------------------------------------------------- 편집
def click(x, y):
    global src_angle, piece_angle, pending, drag
    gx, gy = snap(x), snap(y)
    if tool == 'source':
        for s in data['sources']:
            if math.hypot(x - s[0], y - s[1]) < PICK_R:           # 놓인 광원을 집어 든다
                remember()
                data['sources'].remove(s)
                src_angle = s[2]
                changed()
                return
        if limit_reached('source'):
            return say(limit_reached('source'), BLOCK_COLOR)
        if not spot_ok(gx, gy):
            return say('여기에는 놓을 수 없습니다', BLOCK_COLOR)
        remember()
        data['sources'].append([gx, gy, src_angle])
        changed()
    elif tool == 'target':
        for t in data['targets']:
            if math.hypot(x - t[0], y - t[1]) < PICK_R:
                remember()
                data['targets'].remove(t)
                changed()
                return
        if limit_reached('target'):
            return say(limit_reached('target'), BLOCK_COLOR)
        if not spot_ok(gx, gy):
            return say('여기에는 놓을 수 없습니다', BLOCK_COLOR)
        remember()
        data['targets'].append([gx, gy])
        changed()
    elif tool == 'wall':
        if limit_reached('wall'):
            return say(limit_reached('wall'), BLOCK_COLOR)
        drag = (gx, min(gy, TOP_Y))
    elif tool == 'portal':
        if pending is None and limit_reached('portal'):
            return say(limit_reached('portal'), BLOCK_COLOR)
        if not spot_ok(gx, gy):
            return say('여기에는 놓을 수 없습니다', BLOCK_COLOR)
        if pending is None:
            pending = [gx, gy]
            say('짝이 될 두 번째 포털 자리를 클릭하세요', CYAN)
        else:
            remember()
            data['portals'].append([pending, [gx, gy]])
            pending = None
            changed()
    else:                                                         # 해답 판
        for p in data['solution']:
            if math.hypot(x - p[1], y - p[2]) < 35:
                remember()
                data['solution'].remove(p)
                piece_angle = p[3]
                changed()
                return
        if limit_reached(tool):
            return say(limit_reached(tool), BLOCK_COLOR)
        if not piece_ok(gx, gy):
            return say('판은 빨간 원 안이나 상단 표시줄에 놓을 수 없습니다', BLOCK_COLOR)
        remember()
        data['solution'].append([tool, gx, gy, piece_angle])
        changed()


def release(x, y):
    """벽 그리기를 끝낸다"""
    global drag
    if drag is None:
        return
    x2, y2 = snap(x), min(snap(y), TOP_Y)
    if math.hypot(x2 - drag[0], y2 - drag[1]) >= WALL_MIN:
        remember()
        data['walls'].append([drag[0], drag[1], x2, y2])
        changed()
    drag = None


def _seg_dist(px, py, w):
    x1, y1, x2, y2 = w
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + dx * u), py - (y1 + dy * u))


def erase(x, y):
    """가장 가까운 것을 지운다 (포털은 쌍으로)"""
    global pending
    if pending and math.hypot(x - pending[0], y - pending[1]) < PICK_R:
        pending = None
        return
    best, bd = None, None
    for s in data['sources']:
        cand = (math.hypot(x - s[0], y - s[1]), PICK_R, ('sources', s))
        best, bd = _closer(best, bd, cand)
    for t in data['targets']:
        best, bd = _closer(best, bd, (math.hypot(x - t[0], y - t[1]), PICK_R, ('targets', t)))
    for pair in data['portals']:
        for c in pair:
            best, bd = _closer(best, bd, (math.hypot(x - c[0], y - c[1]), PICK_R, ('portals', pair)))
    for p in data['solution']:
        best, bd = _closer(best, bd, (math.hypot(x - p[1], y - p[2]), 40, ('solution', p)))
    for w in data['walls']:
        best, bd = _closer(best, bd, (_seg_dist(x, y, w), 12, ('walls', w)))
    if best:
        remember()
        data[best[0]].remove(best[1])
        changed()


def _closer(best, bd, cand):
    d, limit, item = cand
    if d < limit and (bd is None or d < bd):
        return item, d
    return best, bd


def rotate(step):
    global src_angle, piece_angle
    if tool == 'source':
        src_angle = (src_angle + 15 * step) % 360
    elif tool in rl.MATERIALS:
        piece_angle = (piece_angle + 15 * step) % 180


def undo():
    global data, pending, drag
    pending, drag = None, None
    if history:
        data = history.pop()
        changed()


def test_fire():
    """해답 판에 빛을 쏘아 깰 수 있는지 확인한다"""
    global beam, verified, checking
    why = cs.problems(data)
    if why:
        beam, verified, checking = None, False, False
        return say(why, BLOCK_COLOR)
    beam = Beam(rl.trace(stage(), [tuple(p) for p in data['solution']]))
    effects.fx.new_shot()
    verified, checking = False, True
    say('빛을 쏘아 확인하는 중...', GRAY)


def export():
    global path, dirty
    if not verified:
        return say('먼저 Space 로 빛을 쏘아 깰 수 있는지 확인하세요', BLOCK_COLOR)
    try:
        path = cs.export(data, path)
    except (cs.StageError, OSError) as e:
        return say('내보내지 못했습니다: %s' % e, BLOCK_COLOR)
    dirty = False
    say('내보냄: custom_stages/%s  (클립보드에도 복사됨)' % os.path.basename(path), GREEN)


def leave():
    import custom_mode
    game_framework.change_mode(custom_mode)


# ---------------------------------------------------------------- 모드 인터페이스
def init():
    global data, path, tool, history, beam, verified, dirty, leaving, pending, drag, msg, checking
    data = copy.deepcopy(start_data) if start_data else cs.empty(cs.new_name())
    path = start_path
    tool = 'source' if not data['sources'] else 'metal'
    history = []
    beam, pending, drag = None, None, None
    verified = dirty = leaving = checking = False
    msg = None
    effects.fx.reset()
    say('1~7 로 도구를 고르고 클릭해서 놓으세요. 해답 판까지 놓은 뒤 Space 로 확인', GRAY)


def finish():
    effects.fx.reset()


def pause():
    pass


def resume():
    pass


def tool_at(x, y):
    if y < H - 62 or y > H - 8:
        return None
    for i, (t, _, _) in enumerate(TOOLS):
        x1 = TOOL_X + i * (TOOL_W + TOOL_GAP)
        if x1 <= x <= x1 + TOOL_W:
            return t
    return None


def pick_tool(t):
    global tool, pending, drag
    tool, pending, drag = t, None, None


def handle_events():
    global mouse, leaving
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_MOUSEMOTION:
            mouse = (e.x, H - 1 - e.y)
        elif e.type == SDL_MOUSEWHEEL:
            rotate(1 if e.y > 0 else -1)
        elif e.type == SDL_MOUSEBUTTONDOWN:
            mouse = (e.x, H - 1 - e.y)
            if e.button == SDL_BUTTON_LEFT:
                t = tool_at(*mouse)
                if t:
                    pick_tool(t)
                elif mouse[1] < TOP_Y:
                    click(*mouse)
            elif e.button == SDL_BUTTON_RIGHT:
                erase(*mouse)
        elif e.type == SDL_MOUSEBUTTONUP and e.button == SDL_BUTTON_LEFT:
            mouse = (e.x, H - 1 - e.y)
            release(*mouse)
        elif e.type == SDL_KEYDOWN:
            k = e.key
            if k == SDLK_ESCAPE:
                if pending or drag:
                    pick_tool(tool)
                elif dirty and not leaving:
                    leaving = True
                    say('내보내지 않은 변경이 있습니다. ESC 를 한 번 더 누르면 나갑니다', AMBER)
                else:
                    leave()
                continue
            leaving = False
            if k == SDLK_q and SDL_GetModState() & KMOD_CTRL:
                game_framework.quit()
            elif k == SDLK_r:
                rotate(1)
            elif k == SDLK_z:
                undo()
            elif k == SDLK_SPACE:
                test_fire()
            elif k == SDLK_e:
                export()
            else:
                for t, _, key in TOOLS:
                    if k == key:
                        pick_tool(t)


def update():
    global verified, checking
    effects.fx.update()
    if beam:
        beam.update()
        if checking and beam.done:
            checking = False
            if beam.result['success']:
                verified = True
                say('깰 수 있는 스테이지입니다! E 로 내보내기', GREEN)
            else:
                say('해답 판으로 모든 목적지에 빛이 닿지 않습니다. 고쳐서 다시 Space', BLOCK_COLOR)


def draw():
    clear_canvas()
    st = stage()
    Background(st).draw()
    b = Board(st)
    b.reached = set(beam.result['reached']) if beam and beam.done else set()
    b.draw()
    for p in data['solution']:
        Piece(*p).draw()
    if beam:
        beam.draw()
    effects.fx.draw()
    draw_ghost()
    draw_toolbar()
    draw_status()
    update_canvas()


def draw_ghost():
    mx, my = mouse
    gx, gy = snap(mx), snap(my)
    if pending:
        col = PORTAL_COLORS[len(data['portals']) % len(PORTAL_COLORS)]
        draw_circle(pending[0], pending[1], rl.PORTAL_R, *col, 255, False)
        draw_circle(pending[0], pending[1], 6, *col, 255, True)
        thick_line(pending[0], pending[1], gx, gy, 1, col, 90)
    if drag:
        thick_line(drag[0], drag[1], gx, min(gy, TOP_Y), 8, (58, 69, 104), 200)
        return
    if my >= TOP_Y and tool != 'wall':
        return
    if tool == 'source':
        col = BEAM_COLORS[len(data['sources']) % len(BEAM_COLORS)][0]
        alpha = 120 if spot_ok(gx, gy) else 50
        draw_circle(gx, gy, 12, *col, alpha, True)
        board_mod.draw_direction(gx, gy, src_angle, col)
    elif tool == 'target':
        draw_circle(gx, gy, rl.TARGET_R, *CYAN, 120 if spot_ok(gx, gy) else 50)
    elif tool == 'portal':
        col = PORTAL_COLORS[len(data['portals']) % len(PORTAL_COLORS)]
        draw_circle(gx, gy, rl.PORTAL_R, *col, 120 if spot_ok(gx, gy) else 50)
    elif tool == 'wall':
        draw_circle(gx, min(gy, TOP_Y), 4, 140, 150, 180, 200, True)
    elif piece_ok(gx, gy):
        Piece(tool, gx, gy, piece_angle, ghost=True).draw()
    else:
        draw_circle(mx, my, 10, *BLOCK_COLOR, 200)


def draw_toolbar():
    draw_rectangle(0, H - 70, rl.W - 1, H - 1, 20, 28, 48, 255, True)
    counts = {'source': len(data['sources']), 'target': len(data['targets']), 'wall': len(data['walls']),
              'portal': len(data['portals'])}
    for kind in rl.MATERIALS:
        counts[kind] = sum(1 for p in data['solution'] if p[0] == kind)
    f14, f18 = font(14), font(18)
    for i, (t, name, _) in enumerate(TOOLS):
        x1 = TOOL_X + i * (TOOL_W + TOOL_GAP)
        on = t == tool
        col = KIND_COLOR.get(t, AMBER if t == 'source' else CYAN if t == 'target' else
                             PORTAL_COLORS[0] if t == 'portal' else (140, 150, 180))
        draw_rectangle(x1, H - 62, x1 + TOOL_W, H - 8, *(col if on else (58, 69, 104)), 70 if on else 255, True)
        draw_rectangle(x1, H - 62, x1 + TOOL_W, H - 8, *(col if on else (58, 69, 104)), 255)
        f14.draw(x1 + 8, H - 22, '[%d]' % (i + 1), GRAY)
        f14.draw(x1 + 36, H - 22, name, (255, 255, 255))
        f18.draw(x1 + 8, H - 46, '%d' % counts[t], col)


def draw_status():
    f14 = font(14)
    # 왼쪽 아래: 스테이지 이름 · 상태
    font(18).draw(16, 62, data['name'] + ('  ·  ' + os.path.basename(path) if path else '  ·  새 스테이지'), (255, 255, 255))
    if verified:
        f14.draw(16, 38, '확인됨: 깰 수 있음 · E 로 내보내기', GREEN)
    else:
        f14.draw(16, 38, '아직 확인 안 됨 · 해답 판까지 놓고 Space', GRAY)
    if tool == 'source':
        state = '광원 방향 %d도' % src_angle
    elif tool in rl.MATERIALS:
        state = '판 각도 %d도' % piece_angle
    elif tool == 'wall':
        state = '끌어서 벽 그리기'
    elif tool == 'portal':
        state = '두 자리를 차례로 클릭'
    else:
        state = '클릭해서 놓기'
    f14.draw(rl.W - 16 - text_w(f14, state), 62, state, AMBER)
    keys = '클릭 놓기/집기 · R/휠 회전 · 우클릭 지우기 · Z 되돌리기 · Space 확인 · E 내보내기 · ESC 목록'
    f14.draw(16, 14, keys, GRAY)
    if msg and get_time() - msg[2] < MSG_TIME:
        text, col, _ = msg
        f = font(18)
        w = text_w(f, text) + 40
        x1 = (rl.W - w) // 2
        draw_rectangle(x1, 92, x1 + w, 128, 14, 20, 36, 230, True)
        draw_rectangle(x1, 92, x1 + w, 128, *col, 255)
        f.draw(x1 + 20, 110, text, col)
