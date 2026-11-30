"""RAY TRACER - Python + pico2d 퍼즐 게임
실행: python main.py
"""
import os
import sys
import pico2d

import bgm
import game_framework
import raylogic as rl

pico2d.open_canvas(rl.W, rl.H)
# 반투명 선/도형을 그리기 위한 알파 블렌딩
pico2d.SDL_SetRenderDrawBlendMode(sys.modules['pico2d.pico2d'].renderer, pico2d.SDL_BLENDMODE_BLEND)
# 전체 화면으로 시작 (F11 / Alt+Enter: 창 모드와 오가기). 자동 검증 · 시연은 창 모드 그대로
import display
display.setup(full=not (os.environ.get('RT_SMOKE') or os.environ.get('RT_SHOW')))

if not os.environ.get('RT_SMOKE'):          # 자동 검증 때는 음악 없이
    bgm.start()

if os.environ.get('RT_SMOKE') or os.environ.get('RT_SHOW'):      # 자동 검증은 타이틀을 건너뛴다
    import play_mode as start_mode
elif os.environ.get('RT_CELEBRATE'):          # 모두 클리어 축하 연출만 보기
    import stage_select_mode as start_mode
else:
    import title_mode as start_mode

game_framework.run(start_mode)
pico2d.close_canvas()

 