"""시도 횟수 · 클리어한 스테이지 기록 저장/불러오기 (records.json)"""
import json
import os
import sys

# exe 로 실행하면 exe 옆에 저장 (exe 안쪽은 실행할 때마다 지워지는 임시 폴더)
_DIR = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(_DIR, 'records.json')


def load():
    """{'last': [스테이지별 횟수], 'best_total': 최소 총 시도} 또는 {}"""
    try:
        with open(PATH, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(stage_attempts):
    data = load()
    if len(data.get('best', [])) != len(stage_attempts):     # 스테이지 구성이 바뀌었으면 최고 기록 초기화
        data.pop('best', None)
        data.pop('best_total', None)
    total = sum(stage_attempts)
    data['last'] = list(stage_attempts)
    if 'best_total' not in data or total < data['best_total']:
        data['best_total'] = total
        data['best'] = list(stage_attempts)
    _write(data)


def _write(data):
    try:
        with open(PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f)
    except OSError:
        pass


def cleared():
    """클리어한 스테이지 번호(0부터) 집합"""
    return set(load().get('cleared', []))


def mark_cleared(idx):
    """스테이지 idx 를 클리어로 기록 (이미 있으면 그대로)"""
    data = load()
    done = set(data.get('cleared', []))
    if idx not in done:
        done.add(idx)
        data['cleared'] = sorted(done)
        _write(data)


def celebrated():
    """모두 클리어 축하 연출을 이미 보여 줬는가"""
    return bool(load().get('celebrated'))


def mark_celebrated():
    data = load()
    data['celebrated'] = True
    _write(data)


def tutorials_seen():
    """이미 본 튜토리얼 (기능 이름 집합)"""
    return set(load().get('tutorials', []))


def mark_tutorials(kinds):
    data = load()
    seen = set(data.get('tutorials', [])) | set(kinds)
    data['tutorials'] = sorted(seen)
    _write(data)


def reset():
    """모든 기록 초기화: 시도 횟수 · 최고 기록 · 클리어한 스테이지 · 축하 연출 · 본 튜토리얼"""
    _write({})
