"""배경음악: 게임 내내 한 곡을 이어서 재생한다. 음량은 설정 메뉴에서 바꾼다.
곡 끝에서 뚝 끊기고 처음으로 돌아가지 않도록, 끝나기 전에 서서히 줄였다가(페이드 아웃)
다시 서서히 키우며(페이드 인) 처음부터 재생한다. 화면(모드)이 바뀌어도 멈추지 않는다."""
import os
import time
from pico2d import load_music, Mix_FadeInMusic, Mix_FadeOutMusic, Mix_PlayingMusic

import settings

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sound', 'h-beats-bass-synth-effect-218534.mp3')
MAX_VOLUME = 64          # 음량 100% 일 때의 값 (0~128). 효과음(80)보다 작게 깔린다
FADE_IN_MS = 2000        # 시작할 때 / 다시 처음부터 재생할 때 서서히 커지는 시간
FADE_OUT_MS = 2500       # 곡이 끝나기 전에 서서히 줄어드는 시간

_music = None
_length = 69.0           # 곡 길이 (sec). 읽을 수 있으면 파일에서 읽는다
_started = 0.0
_fading = False


def start():
    """캔버스를 연 뒤 한 번 호출. 파일이 없거나 재생에 실패해도 게임은 계속된다"""
    global _music, _length
    try:
        _music = load_music(FILE)
    except Exception as ex:
        print('bgm load failed:', ex)
        _music = None
        return
    try:
        from pico2d import Mix_MusicDuration
        _length = Mix_MusicDuration(_music.music) or _length
    except Exception:
        pass
    apply_volume()
    _play()


def _play():
    global _started, _fading
    Mix_FadeInMusic(_music.music, 1, FADE_IN_MS)       # 한 번 재생 (반복은 update 가 맡는다)
    _started, _fading = time.time(), False


def update():
    """매 프레임 호출 (game_framework.run). 곡 끝을 페이드로 자연스럽게 이어 준다"""
    global _fading
    if not _music:
        return
    if not _fading and time.time() - _started >= _length - FADE_OUT_MS / 1000:
        Mix_FadeOutMusic(FADE_OUT_MS)
        _fading = True
    elif _fading and not Mix_PlayingMusic():
        _play()


def apply_volume():
    if _music:
        _music.set_volume(int(MAX_VOLUME * settings.bgm_volume() / 100))
