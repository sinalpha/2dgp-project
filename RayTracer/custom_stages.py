"""커스텀 스테이지: 파일로 저장 / 불러오기, 클립보드로 주고받기, 깰 수 있는지 확인.

파일은 custom_stages 폴더에 JSON 으로 저장한다 (exe 로 실행하면 exe 옆).
JSON 형식 (좌표는 화면 1000x640 기준, y 는 아래가 0):
  {"game": "RAY TRACER", "version": 1, "name": "커스텀 1",
   "sources":  [[x, y, 방향]],              광원 1~3개
   "targets":  [[x, y]],                    목적지 1~4개
   "walls":    [[x1, y1, x2, y2]],
   "portals":  [[[x1, y1], [x2, y2]]],      포털 쌍 0~2개
   "solution": [["metal", x, y, 각도]]}     해답 판 (플레이할 때 쓸 수 있는 판 = 해답 판 수)
"""
import json
import os
import sys

import raylogic as rl
from background import blocked, NO_PLACE_TOP

_BASE = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(_BASE, 'custom_stages')
GAME = 'RAY TRACER'

MAX_SOURCES = 3
MAX_TARGETS = 4
MAX_PORTALS = 2
MAX_PIECES = 10
MAX_WALLS = 40
TOP_Y = rl.H - NO_PLACE_TOP          # 이보다 위는 상단 표시줄 (아무것도 둘 수 없다)


class StageError(Exception):
    """잘못된 스테이지 (글자: 이유)"""


def empty(name):
    return {'name': name, 'sources': [], 'targets': [], 'walls': [], 'portals': [], 'solution': []}


# ---------------------------------------------------------------- 변환
def inventory(data):
    inv = {}
    for kind in rl.MATERIALS:                          # 금속 · 유리 · 매트 순서
        n = sum(1 for p in data['solution'] if p[0] == kind)
        if n:
            inv[kind] = n
    return inv


def hint(data):
    names = {'metal': '금속', 'glass': '유리', 'matte': '매트'}
    parts = ['%s %d' % (names[k], n) for k, n in inventory(data).items()]
    if len(data['sources']) > 1:
        parts.insert(0, '광원 %d개' % len(data['sources']))
    if data['portals']:
        parts.append('포털 %d쌍' % len(data['portals']))
    if len(data['targets']) > 1:
        parts.append('목적지 %d곳' % len(data['targets']))
    return ' · '.join(parts) or '판 없음'


def to_stage(data):
    """raylogic / play_mode 가 쓰는 스테이지 dict"""
    return {
        'name': data['name'],
        'hint': '커스텀 · ' + hint(data),
        'sources': [tuple(s) for s in data['sources']],
        'targets': [tuple(t) for t in data['targets']],
        'walls': [tuple(w) for w in data['walls']],
        'portals': [(tuple(a), tuple(b)) for a, b in data['portals']],
        'inventory': inventory(data),
        'solution': [tuple(p) for p in data['solution']],
        'custom': True,
    }


def to_json(data):
    out = {'game': GAME, 'version': 1}
    out.update({k: data[k] for k in ('name', 'sources', 'targets', 'walls', 'portals', 'solution')})
    return json.dumps(out, ensure_ascii=False)


# ---------------------------------------------------------------- 검사
def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise StageError('좌표가 숫자가 아닙니다')
    return int(round(v))


def _point(v, n=2):
    if not isinstance(v, (list, tuple)) or len(v) != n:
        raise StageError('좌표 형식이 잘못되었습니다')
    return [_num(x) for x in v]


def parse(text):
    """JSON 글자 -> data. 형식이 틀리면 StageError"""
    try:
        raw = json.loads(text)
    except (ValueError, TypeError):
        raise StageError('스테이지 파일(JSON)이 아닙니다')
    if not isinstance(raw, dict) or raw.get('game') != GAME:
        raise StageError('RAY TRACER 스테이지가 아닙니다')
    name = raw.get('name')
    name = name.strip()[:24] if isinstance(name, str) and name.strip() else '커스텀'
    try:
        data = {
            'name': name,
            'sources': [_point(s, 3) for s in raw.get('sources', [])],
            'targets': [_point(t) for t in raw.get('targets', [])],
            'walls': [_point(w, 4) for w in raw.get('walls', [])],
            'portals': [[_point(p[0]), _point(p[1])] for p in raw.get('portals', [])],
            'solution': [],
        }
        for p in raw.get('solution', []):
            if not isinstance(p, (list, tuple)) or len(p) != 4 or p[0] not in rl.MATERIALS:
                raise StageError('해답 판 형식이 잘못되었습니다')
            data['solution'].append([p[0]] + [_num(x) for x in p[1:]])
    except (TypeError, IndexError, KeyError):
        raise StageError('스테이지 형식이 잘못되었습니다')
    return data


def problems(data):
    """해답을 발사해 보기 전에 알 수 있는 문제 (없으면 None)"""
    if not data['sources']:
        return '광원을 하나 이상 놓으세요'
    if not data['targets']:
        return '목적지를 하나 이상 놓으세요'
    if not data['solution']:
        return '해답 판을 하나 이상 놓으세요'
    if len(data['sources']) > MAX_SOURCES:
        return '광원은 %d개까지 놓을 수 있습니다' % MAX_SOURCES
    if len(data['targets']) > MAX_TARGETS:
        return '목적지는 %d개까지 놓을 수 있습니다' % MAX_TARGETS
    if len(data['portals']) > MAX_PORTALS:
        return '포털은 %d쌍까지 놓을 수 있습니다' % MAX_PORTALS
    if len(data['solution']) > MAX_PIECES:
        return '해답 판은 %d장까지 놓을 수 있습니다' % MAX_PIECES
    if len(data['walls']) > MAX_WALLS:
        return '벽은 %d개까지 놓을 수 있습니다' % MAX_WALLS
    spots = [s[:2] for s in data['sources']] + data['targets'] + [c for pair in data['portals'] for c in pair]
    for x, y in spots:
        if not (0 <= x < rl.W and 0 <= y < TOP_Y):
            return '화면 밖이나 상단 표시줄에 놓인 것이 있습니다'
    stage = to_stage(data)
    for kind, x, y, a in data['solution']:
        if blocked(stage, x, y) or not (0 <= x < rl.W and 0 <= y < rl.H):
            return '해답 판이 놓을 수 없는 자리(빨간 원 안)에 있습니다'
    if rl.trace(stage, [])['success']:
        return '판 없이도 깨지는 스테이지입니다. 벽으로 막아 보세요'
    return None


def check(data):
    """깰 수 있는 스테이지인가: (True, trace 결과) 또는 (False, 이유)"""
    why = problems(data)
    if why:
        return False, why
    result = rl.trace(to_stage(data), [tuple(p) for p in data['solution']])
    if not result['success']:
        return False, '해답 판으로 모든 목적지에 빛이 닿지 않습니다'
    return True, result


# ---------------------------------------------------------------- 파일
def _ensure_dir():
    os.makedirs(DIR, exist_ok=True)


def list_all():
    """[(파일 경로, data 또는 None, 오류 글자 또는 None)] 이름순"""
    if not os.path.isdir(DIR):
        return []
    out = []
    for fn in sorted(os.listdir(DIR)):
        if not fn.lower().endswith('.json'):
            continue
        path = os.path.join(DIR, fn)
        try:
            with open(path, encoding='utf-8') as f:
                data = parse(f.read())
            ok, why = check(data)
            out.append((path, data, None if ok else why))
        except (OSError, StageError) as e:
            out.append((path, None, str(e) or '읽을 수 없습니다'))
    return out


def _next_number():
    used = set()
    if os.path.isdir(DIR):
        for fn in os.listdir(DIR):
            stem = os.path.splitext(fn)[0]
            if stem.startswith('stage_') and stem[6:].isdigit():
                used.add(int(stem[6:]))
    n = 1
    while n in used:
        n += 1
    return n


def new_name():
    return '커스텀 %d' % _next_number()


def export(data, path=None):
    """깰 수 있을 때만 파일로 저장하고 클립보드에도 복사한다. 반환: 저장한 경로. 못 깨면 StageError"""
    ok, why = check(data)
    if not ok:
        raise StageError(why)
    _ensure_dir()
    if path is None:
        path = os.path.join(DIR, 'stage_%d.json' % _next_number())
    text = to_json(data)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    copy_to_clipboard(text)
    return path


def import_text(text):
    """클립보드 등에서 받은 글자를 검사해 새 파일로 저장. 반환: (경로, data). 못 깨거나 형식이 틀리면 StageError"""
    data = parse(text)
    ok, why = check(data)
    if not ok:
        raise StageError('깰 수 없는 스테이지라 불러오지 않았습니다: ' + why)
    _ensure_dir()
    path = os.path.join(DIR, 'stage_%d.json' % _next_number())
    with open(path, 'w', encoding='utf-8') as f:
        f.write(to_json(data))
    return path, data


def delete(path):
    try:
        os.remove(path)
    except OSError:
        pass


def open_folder():
    _ensure_dir()
    try:
        os.startfile(DIR)
    except (OSError, AttributeError):
        pass


# ---------------------------------------------------------------- 클립보드
def copy_to_clipboard(text):
    from sdl2 import SDL_SetClipboardText
    SDL_SetClipboardText(text.encode('utf-8'))


def clipboard_text():
    from sdl2 import SDL_GetClipboardText
    raw = SDL_GetClipboardText()
    return raw.decode('utf-8', 'replace') if raw else ''
