"""커스텀 스테이지 목록: 타이틀에서 C 로 연다.
플레이 · 편집 · 새로 만들기 · 불러오기(클립보드 / 폴더에 넣은 파일) · 내보내기(클립보드로 복사) · 삭제."""
from pico2d import *

import custom_stages as cs
import game_framework
import raylogic as rl
from gfx import AMBER, BLOCK_COLOR, font, text_w, thick_line

ROW_H = 44
ROWS = 8                 # 한 화면에 보이는 줄 수
LIST_TOP = 500           # 첫 줄의 위쪽 y
LEFT, RIGHT = 70, rl.W - 70
GREEN = (120, 236, 96)
GRAY = (138, 147, 168)
MSG_TIME = 4.0

entries = []             # [(경로, data 또는 None, 문제 글자 또는 None)]
cursor = 0
top = 0                  # 맨 위에 보이는 줄 번호
confirm_delete = None    # Del 을 한 번 누른 줄 (한 번 더 누르면 삭제)
msg = None               # (글자, 색, 시각)


def say(text, col=(230, 236, 250)):
    global msg
    msg = (text, col, get_time())


def reload(select_path=None):
    global entries, cursor
    entries = cs.list_all()
    if select_path:
        for i, (p, _, _) in enumerate(entries):
            if p == select_path:
                cursor = i
    cursor = max(0, min(cursor, len(entries) - 1))
    scroll()


def scroll():
    global top
    if cursor < top:
        top = cursor
    elif cursor >= top + ROWS:
        top = cursor - ROWS + 1


def current():
    return entries[cursor] if entries else None


def row_at(x, y):
    if not (LEFT <= x <= RIGHT):
        return None
    for r in range(ROWS):
        i = top + r
        y2 = LIST_TOP - r * ROW_H
        if i < len(entries) and y2 - ROW_H + 4 <= y <= y2:
            return i
    return None


# ---------------------------------------------------------------- 동작
def play():
    e = current()
    if not e:
        return
    path, data, why = e
    if data is None or why:
        return say('깰 수 없는 스테이지라 플레이할 수 없습니다. E 로 고쳐 보세요' if data else why, BLOCK_COLOR)
    import play_mode
    play_mode.custom = cs.to_stage(data)
    play_mode.custom_path = path
    play_mode.start_idx = 0
    game_framework.change_mode(play_mode)


def edit(new=False):
    import editor_mode
    e = current()
    if new:
        editor_mode.start_data, editor_mode.start_path = None, None
    elif e and e[1] is not None:
        editor_mode.start_data, editor_mode.start_path = e[1], e[0]
    else:
        return say('읽을 수 없는 파일이라 편집할 수 없습니다', BLOCK_COLOR)
    game_framework.change_mode(editor_mode)


def import_clipboard():
    text = cs.clipboard_text().strip()
    if not text:
        return say('클립보드가 비어 있습니다. 스테이지 글자(JSON)를 복사한 뒤 V', BLOCK_COLOR)
    try:
        path, data = cs.import_text(text)
    except cs.StageError as e:
        return say(str(e), BLOCK_COLOR)
    except OSError:
        return say('파일을 저장하지 못했습니다', BLOCK_COLOR)
    reload(path)
    say('불러옴: %s' % data['name'], GREEN)


def copy_clipboard():
    e = current()
    if not e or e[1] is None or e[2]:
        return say('깰 수 있는 스테이지만 내보낼 수 있습니다', BLOCK_COLOR)
    cs.copy_to_clipboard(cs.to_json(e[1]))
    say('클립보드에 복사했습니다. 다른 사람이 V 로 불러올 수 있습니다', GREEN)


def delete():
    global confirm_delete
    e = current()
    if not e:
        return
    if confirm_delete != cursor:
        confirm_delete = cursor
        return say('Del 을 한 번 더 누르면 삭제합니다', AMBER)
    cs.delete(e[0])
    confirm_delete = None
    reload()
    say('삭제했습니다', GRAY)


# ---------------------------------------------------------------- 모드 인터페이스
def init():
    global msg, confirm_delete
    msg, confirm_delete = None, None
    reload()


def finish():
    pass


def pause():
    pass


def resume():
    reload()


def handle_events():
    global cursor, confirm_delete
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_MOUSEMOTION:
            i = row_at(e.x, rl.H - 1 - e.y)
            if i is not None:
                cursor = i
        elif e.type == SDL_MOUSEWHEEL and entries:
            cursor = max(0, min(len(entries) - 1, cursor - (1 if e.y > 0 else -1)))
            scroll()
        elif e.type == SDL_MOUSEBUTTONDOWN and e.button == SDL_BUTTON_LEFT:
            i = row_at(e.x, rl.H - 1 - e.y)
            if i is not None:
                cursor = i
                play()
        elif e.type == SDL_KEYDOWN:
            k = e.key
            if k != SDLK_DELETE:
                confirm_delete = None
            if k == SDLK_q:
                game_framework.quit()
            elif k == SDLK_ESCAPE:
                import title_mode
                game_framework.change_mode(title_mode)
            elif k == SDLK_UP and entries:
                cursor = (cursor - 1) % len(entries)
                scroll()
            elif k == SDLK_DOWN and entries:
                cursor = (cursor + 1) % len(entries)
                scroll()
            elif k in (SDLK_RETURN, SDLK_SPACE):
                play()
            elif k == SDLK_n:
                edit(new=True)
            elif k == SDLK_e:
                edit()
            elif k == SDLK_v:
                import_clipboard()
            elif k == SDLK_c:
                copy_clipboard()
            elif k == SDLK_o:
                cs.open_folder()
                say('폴더에 스테이지 파일(.json)을 넣으면 목록에 나타납니다 (F5 새로고침)', GRAY)
            elif k == SDLK_F5:
                reload()
            elif k == SDLK_DELETE:
                delete()


def update():
    pass


def draw():
    clear_canvas()
    draw_rectangle(0, 0, rl.W - 1, rl.H - 1, 14, 20, 36, 255, True)
    font(48).draw(LEFT, 585, '커스텀 스테이지', AMBER)
    thick_line(LEFT, 553, RIGHT, 553, 2, AMBER, 120)
    f14, f18 = font(14), font(18)
    if not entries:
        f18.draw(LEFT + 10, 470, '아직 커스텀 스테이지가 없습니다.', (202, 220, 252))
        f14.draw(LEFT + 10, 436, 'N 으로 새로 만들거나, 받은 스테이지 글자를 복사한 뒤 V 로 불러오세요.', GRAY)
    for r in range(ROWS):
        i = top + r
        if i >= len(entries):
            break
        path, data, why = entries[i]
        y2 = LIST_TOP - r * ROW_H
        y1 = y2 - ROW_H + 4
        on = i == cursor
        draw_rectangle(LEFT, y1, RIGHT, y2, 30, 42, 70 if on else 52, 255, True)
        draw_rectangle(LEFT, y1, RIGHT, y2, *(AMBER if on else (60, 72, 100)), 255)
        cy = (y1 + y2) // 2
        if data is None:
            f18.draw(LEFT + 16, cy, path.replace('\\', '/').split('/')[-1], BLOCK_COLOR)
            f14.draw(LEFT + 300, cy, why, BLOCK_COLOR)
            continue
        f18.draw(LEFT + 16, cy, data['name'], AMBER if on else (255, 255, 255))
        f14.draw(LEFT + 200, cy, cs.hint(data), (202, 220, 252))
        state, col = ('깰 수 있음', GREEN) if not why else ('깰 수 없음: ' + why, BLOCK_COLOR)
        f14.draw(RIGHT - 16 - text_w(f14, state), cy, state, col)
    if len(entries) > ROWS:
        f14.draw(RIGHT - 120, LIST_TOP - ROWS * ROW_H - 4, '%d / %d' % (cursor + 1, len(entries)), GRAY)

    if msg and get_time() - msg[2] < MSG_TIME:
        text, col, _ = msg
        f18.draw((rl.W - text_w(f18, text)) / 2, 112, text, col)
    lines = ['Enter / 클릭: 플레이   ·   N: 새로 만들기   ·   E: 편집   ·   Del: 삭제',
             'C: 클립보드로 내보내기   ·   V: 클립보드에서 불러오기   ·   O: 스테이지 폴더 열기   ·   ESC: 타이틀']
    for j, line in enumerate(lines):
        f14.draw((rl.W - text_w(f14, line)) / 2, 66 - j * 26, line, GRAY)
    update_canvas()
