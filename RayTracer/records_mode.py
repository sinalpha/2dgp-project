"""기록 화면: 타이틀에서 T 로 열고, 지난 플레이의 스테이지별 시도 횟수를 보여준다"""
from pico2d import *

import game_framework
import raylogic as rl
import records
from gfx import AMBER, text_w, thick_line, font

data = {}


def init():
    global data
    data = records.load()


def finish():
    pass


def pause():
    pass


def resume():
    pass


def handle_events():
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN and e.key == SDLK_q:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN or e.type == SDL_MOUSEBUTTONDOWN:
            import title_mode
            game_framework.change_mode(title_mode)


def update():
    pass


def draw():
    clear_canvas()
    draw_rectangle(0, 0, rl.W - 1, rl.H - 1, 14, 20, 36, 255, True)
    font(48).draw(90, 570, '시도 기록', AMBER)
    thick_line(90, 535, 560, 535, 2, AMBER, 120)

    last, best = data.get('last'), data.get('best')
    if not last:
        font(18).draw(100, 440, '아직 기록이 없습니다. 모든 스테이지를 클리어해 보세요.', (202, 220, 252))
    else:
        font(14).draw(100, 512, '스테이지  지난 플레이 / 최고 기록', (138, 147, 168))
        for i in range(len(rl.STAGES)):            # 10줄씩 5열
            x, y = 100 + (i // 10) * 170, 480 - (i % 10) * 32
            font(14).draw(x, y, '%2d' % (i + 1), (138, 147, 168))
            font(18).draw(x + 34, y, '%s' % (last[i] if i < len(last) else '-'), (255, 255, 255))
            font(18).draw(x + 84, y, '%s' % (best[i] if best and i < len(best) else '-'), AMBER)
        y = 480 - 10 * 32
        thick_line(90, y + 12, 900, y + 12, 1, (138, 147, 168), 120)
        font(24).draw(100, y - 22, '총 시도', (255, 255, 255))
        font(24).draw(300, y - 22, '%d회' % sum(last), (255, 255, 255))
        font(24).draw(460, y - 22, '최고 %d회' % data.get('best_total', sum(last)), AMBER)
    hint = '아무 키나 누르면 메인 화면으로 돌아갑니다'                 # 화면 가운데 아래, 반짝이지 않는 안내
    f = font(16)
    f.draw((rl.W - text_w(f, hint)) / 2, 40, hint, (138, 147, 168))
    update_canvas()
