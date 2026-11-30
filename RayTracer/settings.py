"""게임 설정 (settings.json 에 저장): 빛의 속도 배율, 배경음악 음량"""
import json
import os
import sys

# exe 로 실행하면 exe 옆에 저장 (exe 안쪽은 실행할 때마다 지워지는 임시 폴더)
_DIR = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(_DIR, 'settings.json')
SPEEDS = [0.5, 0.75, 1.0, 1.5, 2.0, 3.0]     # 빛의 속도 배율 선택지
VOLUMES = [0, 25, 50, 75, 100]               # 배경음악 음량 (%) 선택지

_data = None


def _load():
    global _data
    if _data is None:
        try:
            with open(PATH, encoding='utf-8') as f:
                _data = json.load(f)
        except (OSError, ValueError):
            _data = {}
        if _data.get('speed') not in SPEEDS:
            _data['speed'] = 1.0
        if _data.get('bgm') not in VOLUMES:
            _data['bgm'] = 50
    return _data


def _save():
    try:
        with open(PATH, 'w', encoding='utf-8') as f:
            json.dump(_data, f)
    except OSError:
        pass


def _step(key, choices, step):
    d = _load()
    i = choices.index(d[key])
    d[key] = choices[max(0, min(len(choices) - 1, i + step))]     # 선택지 끝에서는 더 바뀌지 않는다
    _save()
    return d[key]


def speed():
    """빛의 속도 배율 (1.0 = 기본)"""
    return _load()['speed']


def change_speed(step):
    """step: -1 느리게 / +1 빠르게"""
    return _step('speed', SPEEDS, step)


def bgm_volume():
    """배경음악 음량 (0~100 %)"""
    return _load()['bgm']


def change_bgm_volume(step):
    return _step('bgm', VOLUMES, step)
