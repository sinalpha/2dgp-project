"""플레이 모드: 배치 -> 발사 -> 결과"""
import math
import os
import sys
from pico2d import *

import game_framework
import game_world
import effects
import guide
import hud
import shake_view
import tutorial
import records
import raylogic as rl
import sound
import stage_data
from background import Background, blocked
from beam import Beam
from board import Board
from gfx import BLOCK_COLOR, thick_line
from piece import Piece

H = rl.H
SMOKE_DIR = os.environ.get('RT_SMOKE')   # 자동 검증용 (README 참고)
SMOKE_SOLUTIONS = stage_data.SOLUTIONS
SHOW_STAGE = int(os.environ.get('RT_SHOW', '0'))   # 시연: 이 번호의 스테이지 해답을 화면에서 하나씩 놓고 발사한 뒤 종료

stage_idx = 0
show_help = False       # ? 키로 여닫는 조작 안내
answer_used = False     # 이 스테이지에서 H 정답 보기를 썼는가 (쓰면 클리어 기록에 안 넣는다)
tut = None              # 열려 있는 튜토리얼 (tutorial.Tutorial). 열려 있는 동안 게임은 멈춘다
key_guide = None        # 1번 스테이지 키 조작 튜토리얼 (guide.Guide). 게임은 멈추지 않는다
asking = None           # 튜토리얼을 할지 묻는 창 (guide.Ask). 떠 있는 동안 게임은 멈춘다
answer = None           # H 키 정답 보기 진행 상태 {'step': 놓은 개수, 't': 마지막 시각} (없으면 None)
start_idx = 0          # 스테이지 선택 화면에서 고른 시작 스테이지
custom = None          # 커스텀 스테이지를 플레이 중이면 그 스테이지 dict (custom_stages.to_stage)
custom_path = None     # 그 스테이지 파일
sel = 'metal'
angle = 45
mouse = (rl.W // 2, H // 2)
beam = None            # 발사된 빛 (없으면 None)
board = None
attempts = 0
total_attempts = 0
redo_stack = []        # Z 로 되돌린 오브젝트들 (Y 로 다시 놓는다)
shoot_ch = None        # 발사음 재생 채널 (None 이면 발사 준비 중 아님)
charge_t = 0.0         # Space 를 눌러 발사 준비를 시작한 시각 (테두리 효과용)
charge_end = None      # 빛이 다 날아간 시각 (테두리가 서서히 사라진다)
stage_attempts = []    # 스테이지별 누적 시도 횟수 (결과 화면용)
_smoke = {'step': 0, 't': 0.0}


# ---------------------------------------------------------------- 상태 도우미
def stage():
    return custom if custom else rl.STAGES[stage_idx]


def solution():
    """지금 스테이지의 해답 판 (H 정답 보기 · 자동 검증)"""
    return custom['solution'] if custom else SMOKE_SOLUTIONS[stage_idx]


def to_select():
    """스테이지 선택 화면으로 (커스텀이면 커스텀 목록으로)"""
    if custom:
        import custom_mode
        game_framework.change_mode(custom_mode)
    else:
        import stage_select_mode
        game_framework.change_mode(stage_select_mode)


def pieces():
    return game_world.objects(game_world.PIECES)


def remaining(kind):
    used = sum(1 for p in pieces() if p.kind == kind)
    return stage()['inventory'].get(kind, 0) - used


def load_stage(idx):
    global stage_idx, sel, beam, board, attempts, shoot_ch, answer, answer_used
    stage_idx = idx
    shoot_ch = None
    answer = None
    answer_used = False
    redo_stack.clear()
    game_world.clear()
    beam = None
    attempts = 0
    sel = next(iter(stage()['inventory']))
    board = Board(stage())
    game_world.add_object(Background(stage()), game_world.BACK)
    game_world.add_object(board, game_world.STAGE)
    effects.fx.reset()
    hud.reset()
    game_world.add_object(effects.fx, game_world.EFFECT)
    open_guide(only_new=True)
    if key_guide:                       # 1번 스테이지 처음: 튜토리얼을 바로 띄우지 않고 먼저 물어본다
        ask_tutorial()
    else:
        close_ask()
        open_tutorial(tutorial.introduced_at(idx), only_new=True)


def edited():
    """배치가 바뀌면 이전 발사 결과는 무효 (발사 준비 중이면 취소)"""
    global beam, shoot_ch, answer
    shoot_ch = None
    answer = None
    if beam:
        game_world.remove_object(beam)
        beam = None
    board.reached = set()


def fire():
    """발사음을 먼저 재생하고, 소리가 끝나면 launch() 로 실제 빛을 쏜다"""
    global shoot_ch, charge_t
    if shoot_ch is not None:      # 이미 발사 준비 중
        return
    edited()
    notify('fire')
    shoot_ch = sound.play('shoot')
    charge_t = get_time()


def launch():
    global beam, attempts, total_attempts
    result = rl.trace(stage(), [p.as_tuple() for p in pieces()])
    beam = Beam(result)
    effects.fx.new_shot()          # 흔들림 콤보는 발사마다 새로 센다
    game_world.add_object(beam, game_world.BEAM)
    attempts += 1
    total_attempts += 1
    stage_attempts[stage_idx] += 1


def next_stage():
    if custom:                       # 커스텀 스테이지는 한 판뿐: 목록으로 돌아간다
        to_select()
        return
    import stage_select_mode
    if stage_select_mode.celebrate_next:
        # 1~40 을 처음 모두 깼다: 바로 스테이지 선택 화면으로 가서 축하 연출 (한 번만)
        if stage_idx + 1 >= len(rl.STAGES) and start_idx == 0:
            records.save(stage_attempts)
        game_framework.change_mode(stage_select_mode)
    elif stage_idx + 1 < len(rl.STAGES):
        load_stage(stage_idx + 1)
    else:
        import ending_mode
        game_framework.change_mode(ending_mode)


# ---------------------------------------------------------------- 입력
def place(x, y):
    global sel, angle
    # 놓인 오브젝트를 클릭하면 집어 올린다 (옮겨 놓기)
    for p in reversed(pieces()):
        if p.hit(x, y, 35):
            sel, angle = p.kind, p.angle
            game_world.remove_object(p)
            redo_stack.clear()
            edited()
            notify('pickup')
            return
    if remaining(sel) <= 0 or blocked(stage(), x, y):
        return
    game_world.add_object(Piece(sel, round(x / 10) * 10, round(y / 10) * 10, angle), game_world.PIECES)
    redo_stack.clear()
    edited()
    notify('place')


def remove_near(x, y):
    best, bd = None, 45
    for p in pieces():
        d = math.hypot(p.x - x, p.y - y)
        if d < bd:
            best, bd = p, d
    if best:
        game_world.remove_object(best)
        redo_stack.clear()
        edited()
        notify('remove')


def handle_events():
    global mouse, angle, sel, show_help
    if asking:
        ask_events()
        return
    if tut:
        tutorial_events()
        return
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_MOUSEMOTION:
            new = (e.x, H - 1 - e.y)
            notify('move', math.hypot(new[0] - mouse[0], new[1] - mouse[1]))
            mouse = new
        elif e.type == SDL_MOUSEWHEEL:
            angle = (angle + 15 * (1 if e.y > 0 else -1)) % 180
            notify('rotate')
        elif e.type == SDL_MOUSEBUTTONDOWN:
            mouse = (e.x, H - 1 - e.y)
            if e.button == SDL_BUTTON_LEFT:
                if hud.on_skip_button(*mouse):
                    next_stage()
                else:
                    place(*mouse)
            elif e.button == SDL_BUTTON_RIGHT:
                remove_near(*mouse)
        elif e.type == SDL_KEYDOWN:
            k = e.key
            if k in (SDLK_SLASH, SDLK_QUESTION):
                show_help = not show_help
            elif k == SDLK_q:
                game_framework.quit()
            elif k == SDLK_ESCAPE:
                if show_help:
                    show_help = False
                else:
                    to_select()
            elif k == SDLK_m:
                to_select()
            elif k == SDLK_p:
                import pause_mode
                game_framework.push_mode(pause_mode)
            elif k == SDLK_h:
                show_answer()
            elif k == SDLK_i and not custom:
                open_tutorial(tutorial.used_in(stage_idx))       # 지금 스테이지 기능 튜토리얼 다시 보기
                open_guide()                                     # (1번 스테이지면 키 조작 튜토리얼도 처음부터)
            elif k == SDLK_TAB and key_guide:
                close_guide()
            elif k == SDLK_k:
                next_stage()
            elif k == SDLK_r:
                angle = (angle + 15) % 180
                notify('rotate')
            elif k == SDLK_SPACE:
                fire()
            elif k == SDLK_z and pieces():
                undone = pieces()[-1]
                game_world.remove_object(undone)
                redo_stack.append(undone)
                edited()
                notify('undo')
            elif k == SDLK_y and redo_stack:
                game_world.add_object(redo_stack.pop(), game_world.PIECES)
                edited()
                notify('redo')
            elif k == SDLK_x:
                game_world.clear_layer(game_world.PIECES)
                redo_stack.clear()
                edited()
            elif k in (SDLK_n, SDLK_RETURN):
                if beam and beam.success:
                    next_stage()
                elif key_guide and k == SDLK_RETURN:
                    key_guide.skip_step()                        # 키 조작 튜토리얼: 이 단계 건너뛰기
            else:
                for key, kind in hud.KIND_KEYS:
                    if k == key and kind in stage()['inventory']:
                        sel = kind
                        notify('select')


# ---------------------------------------------------------------- 모드 인터페이스
def init():
    global total_attempts, stage_attempts
    global show_help
    show_help = False
    total_attempts = 0
    stage_attempts = [0] * len(rl.STAGES)
    load_stage(SHOW_STAGE - 1 if SHOW_STAGE else start_idx)
    _smoke['step'], _smoke['t'] = 0, get_time()


def finish():
    effects.fx.reset()
    game_world.clear()


def pause():
    pass


def resume():
    pass


def update():
    global shoot_ch
    if asking:
        return                                       # 튜토리얼을 할지 묻는 동안 게임은 멈춘다
    if tut:
        tut.update(game_framework.frame_time)        # 튜토리얼이 열려 있으면 게임은 멈춘다
        return
    if answer is not None:
        answer_step()
    if key_guide:
        if beam and beam.success:
            key_guide.on('success')
        key_guide.update(game_framework.frame_time)
        if key_guide.closed:
            close_guide()
    if shoot_ch is not None and not sound.is_playing(shoot_ch):
        shoot_ch = None
        launch()
    game_world.update()
    hud.update(beam.energy if beam else None)
    board.reached = set(beam.result['reached']) if beam and beam.done else set()
    # 직접 클리어하면 기록 (정답 보기 / 자동 검증 / 시연은 제외)
    if beam and beam.success and not getattr(beam, 'recorded', False):
        beam.recorded = True
        if not (answer_used or SMOKE_DIR or SHOW_STAGE or custom):
            records.mark_cleared(stage_idx)
            if len(records.cleared()) >= len(rl.STAGES) and not records.celebrated():
                import stage_select_mode
                stage_select_mode.celebrate_next = True      # 다음에 선택 화면으로 가면 축하 연출 (한 번만)
    if SMOKE_DIR:
        smoke_test()
    elif SHOW_STAGE:
        show_test()


def draw():
    clear_canvas()
    shake_view.begin(*effects.fx.offset())      # 화면 흔들림: 월드만 흔들고 HUD 는 고정
    game_world.render()
    draw_ghost()
    shake_view.end()
    hud.draw(sys.modules[__name__])
    # Space 를 눌러 곧 발사될 때부터 빛이 날아가는 동안: 화면 테두리에 얇은 회색 효과
    global charge_end
    now = get_time()
    if asking:
        asking.draw()
        update_canvas()
        return
    if key_guide and not tut and not show_help:
        key_guide.draw(bool(pieces()), beam)        # 키 조작 튜토리얼 창 (게임은 계속 진행)
    if tut:
        tut.draw()
    elif shoot_ch is not None or (beam and not beam.done):
        charge_end = None
        hud.draw_charge_border(now - charge_t)
    elif beam and beam.done and now - charge_t < 60:
        if charge_end is None:
            charge_end = now
        out = 1.0 - (now - charge_end) / 0.3                     # 다 날아가면 0.3초에 걸쳐 사라진다
        if out > 0:
            hud.draw_charge_border(now - charge_t, out)
    update_canvas()


def draw_ghost():
    """마우스 위치에 놓일 오브젝트 미리보기"""
    if remaining(sel) <= 0:
        return
    mx, my = mouse
    if blocked(stage(), mx, my):
        draw_circle(mx, my, 10, *BLOCK_COLOR, 200)
        thick_line(mx - 7, my - 7, mx + 7, my + 7, 2, BLOCK_COLOR)
        thick_line(mx - 7, my + 7, mx + 7, my - 7, 2, BLOCK_COLOR)
    else:
        Piece(sel, round(mx / 10) * 10, round(my / 10) * 10, angle, ghost=True).draw()


# ---------------------------------------------------------------- 튜토리얼
def open_tutorial(kinds, only_new=False):
    """kinds 기능의 튜토리얼을 연다. only_new 면 아직 안 본 것만 (자동 검증 / 시연 중에는 열지 않음)"""
    global tut
    if SMOKE_DIR or SHOW_STAGE or custom:
        return
    if only_new:
        tut = None                                    # 새 스테이지: 이전 튜토리얼은 닫는다
        seen = records.tutorials_seen()
        kinds = [k for k in kinds if k not in seen]
    if kinds:
        tut = tutorial.Tutorial(kinds)
        records.mark_tutorials(kinds)


def tutorial_events():
    """튜토리얼이 열려 있을 때의 입력: Space / Enter / 클릭 / ESC 로 넘기기, Q 종료"""
    global tut, mouse
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_MOUSEMOTION:
            mouse = (e.x, H - 1 - e.y)
        elif e.type == SDL_KEYDOWN and e.key == SDLK_q:
            game_framework.quit()
        elif (e.type == SDL_KEYDOWN and e.key in (SDLK_SPACE, SDLK_RETURN, SDLK_ESCAPE, SDLK_i)) or \
                (e.type == SDL_MOUSEBUTTONDOWN and e.button == SDL_BUTTON_LEFT):
            tut.next()
            if tut.finished:
                tut = None
                return


# ---------------------------------------------------------------- 키 조작 튜토리얼 (1번 스테이지)
def open_guide(only_new=False):
    """1번 스테이지면 키 조작 튜토리얼을 연다. only_new 면 아직 안 봤을 때만"""
    global key_guide
    if key_guide and key_guide.completed:      # 완료 창이 떠 있는 동안 N 으로 넘어갔다
        records.mark_tutorials(['controls'])
    key_guide = None
    if stage_idx != 0 or SMOKE_DIR or SHOW_STAGE or custom:
        return
    if only_new and 'controls' in records.tutorials_seen():
        return
    key_guide = guide.Guide()


def ask_tutorial():
    """튜토리얼을 할지 묻는 창을 띄운다 (답할 때까지 튜토리얼은 열지 않는다)"""
    global asking, key_guide, tut
    key_guide, tut = None, None
    asking = guide.Ask()


def close_ask():
    global asking
    asking = None


def answer_tutorial(yes):
    """예: 이 스테이지 기능 설명 + 키 조작 튜토리얼 / 아니오: 둘 다 본 것으로 기록 (I 키로 다시 볼 수 있음)"""
    global key_guide
    close_ask()
    if yes:
        open_tutorial(tutorial.introduced_at(stage_idx), only_new=True)
        key_guide = guide.Guide()
    else:
        records.mark_tutorials(['controls'] + tutorial.introduced_at(stage_idx))


def ask_events():
    """묻는 창의 입력: ←/→ 로 고르고 Enter / Space, 또는 버튼 클릭. Y / N 바로 답하기, ESC 는 건너뛰기"""
    global mouse
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_MOUSEMOTION:
            mouse = (e.x, H - 1 - e.y)
            b = asking.button_at(*mouse)
            if b is not None:
                asking.sel = b
        elif e.type == SDL_MOUSEBUTTONDOWN and e.button == SDL_BUTTON_LEFT:
            mouse = (e.x, H - 1 - e.y)
            b = asking.button_at(*mouse)
            if b is not None:
                answer_tutorial(b == 0)
                return
        elif e.type == SDL_KEYDOWN:
            if e.key == SDLK_q:
                game_framework.quit()
            elif e.key in (SDLK_LEFT, SDLK_RIGHT, SDLK_a, SDLK_d, SDLK_TAB):
                asking.sel = 1 - asking.sel
            elif e.key in (SDLK_RETURN, SDLK_SPACE):
                answer_tutorial(asking.sel == 0)
                return
            elif e.key == SDLK_y:
                answer_tutorial(True)
                return
            elif e.key in (SDLK_n, SDLK_ESCAPE):
                answer_tutorial(False)
                return


def close_guide():
    """끝까지 했거나 Tab 으로 껐다: 다음부터는 자동으로 열지 않는다 (I 키로 다시 보기)"""
    global key_guide
    key_guide = None
    records.mark_tutorials(['controls'])


def notify(action, amount=1.0):
    """조작이 일어났음을 키 조작 튜토리얼에 알린다"""
    if key_guide and not tut:
        key_guide.on(action, amount)


# ---------------------------------------------------------------- 정답 보기 (H)
def show_answer():
    """놓아 둔 판을 치우고, 정답 판을 0.5초마다 하나씩 놓은 뒤 발사한다"""
    global answer, answer_used
    game_world.clear_layer(game_world.PIECES)
    redo_stack.clear()
    edited()
    answer = {'step': 0, 't': get_time()}
    answer_used = True


def answer_step():
    global answer, sel, angle
    sol = solution()
    now = get_time()
    if answer['step'] < len(sol):
        if now - answer['t'] > 0.5:
            piece = sol[answer['step']]
            game_world.add_object(Piece(*piece), game_world.PIECES)
            sel, angle = piece[0], piece[3]
            answer['step'], answer['t'] = answer['step'] + 1, now
    elif now - answer['t'] > 0.6:
        answer = None
        fire()


# ---------------------------------------------------------------- 자동 검증
def screenshot(path):
    mod = sys.modules['pico2d.pico2d']
    surf = SDL_CreateRGBSurface(0, rl.W, H, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    SDL_RenderReadPixels(mod.renderer, None, SDL_PIXELFORMAT_ARGB8888, surf.contents.pixels, surf.contents.pitch)
    SDL_SaveBMP(surf, path.encode())
    SDL_FreeSurface(surf)


def smoke_test():
    """해법을 자동 배치/발사하고 화면을 BMP 로 저장"""
    now = get_time()
    if _smoke['step'] % 2 == 0 and now - _smoke['t'] > 0.3:
        game_world.clear_layer(game_world.PIECES)
        game_world.add_objects([Piece(*o) for o in SMOKE_SOLUTIONS[stage_idx]], game_world.PIECES)
        fire()
        _smoke['step'], _smoke['t'] = _smoke['step'] + 1, now
    elif _smoke['step'] % 2 == 1 and beam and beam.done and now - _smoke['t'] > 1.2:
        draw()
        screenshot(os.path.join(SMOKE_DIR, 'shot%d.bmp' % (stage_idx + 1)))
        print('stage', stage_idx + 1, 'success', beam.result['success'], 'energy', beam.result['best'], flush=True)
        if stage_idx + 1 >= len(rl.STAGES):
            game_framework.quit()
            return
        load_stage(stage_idx + 1)
        _smoke['step'], _smoke['t'] = _smoke['step'] + 1, now


def show_test():
    """RT_SHOW: 해답 조각을 0.5초마다 하나씩 놓고, 다 놓으면 발사, 결과를 보여 준 뒤 종료"""
    now = get_time()
    sol = SMOKE_SOLUTIONS[stage_idx]
    step = _smoke['step']
    if step == 0 and not _smoke.get('raised'):        # 시연 창을 다른 창들 앞으로 올린다
        SDL_RaiseWindow(sys.modules['pico2d.pico2d'].window)
        _smoke['raised'] = True
    if step < len(sol):
        if now - _smoke['t'] > 0.5:
            game_world.add_object(Piece(*sol[step]), game_world.PIECES)
            _smoke['step'], _smoke['t'] = step + 1, now
    elif step == len(sol):
        if now - _smoke['t'] > 0.6:
            fire()
            _smoke['step'], _smoke['t'] = step + 1, now
    elif beam and beam.done:
        if step == len(sol) + 1:
            print('stage', stage_idx + 1, 'success', beam.result['success'], 'energy', round(beam.result['best'], 1), flush=True)
            if os.environ.get('RT_SHOT'):
                draw()
                screenshot(os.environ['RT_SHOT'])
            _smoke['step'], _smoke['t'] = step + 2, now
        elif now - _smoke['t'] > 2.5:
            game_framework.quit()
