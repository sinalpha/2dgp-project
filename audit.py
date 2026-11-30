"""Git 개발 활동 보고서 생성기

저장소 루트에서 `python audit.py` 로 실행하면 git-audit-report.html 을 만들고 브라우저로 연다.
(`--no-open` 을 주면 브라우저를 열지 않는다.)

보고서 항목: 첫 커밋, 보고서 기준일, 관찰 기간, 전체 커밋, 일별 커밋 추이(0회 날짜 포함),
가장 활발한 날, 활동일, 하루 / 활동일 평균, 시각 이상 신호(미래 작성 또는 작성·반영 시각 24시간 이상 차이).
"""
import datetime as dt
import html
import os
import subprocess
import sys
import webbrowser

REPORT = 'git-audit-report.html'


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, encoding='utf-8', check=True).stdout


def collect():
    root = git('rev-parse', '--show-toplevel').strip()
    os.chdir(root)
    branch = git('rev-parse', '--abbrev-ref', 'HEAD').strip()
    commits = []
    for line in git('log', '--format=%H|%aI|%cI|%s').splitlines():
        h, a, c, s = line.split('|', 3)
        commits.append((h, dt.datetime.fromisoformat(a), dt.datetime.fromisoformat(c), s))
    return root, branch, commits


def build(root, branch, commits):
    now = dt.datetime.now().astimezone()
    today = now.date()
    first = min(a for _, a, _, _ in commits).date()
    days = (today - first).days + 1

    per_day = {first + dt.timedelta(d): 0 for d in range(days)}
    for _, a, _, _ in commits:
        per_day[a.date()] = per_day.get(a.date(), 0) + 1
    total = len(commits)
    active = sum(1 for v in per_day.values() if v)
    top_day, top_n = max(per_day.items(), key=lambda kv: (kv[1], kv[0]))
    anomalies = sum(1 for _, a, c, _ in commits
                    if a > now or c > now or abs((c - a).total_seconds()) >= 24 * 3600)

    # 일별 막대 그래프 (SVG)
    W, H, L, B, T = 640, 300, 36, 26, 12
    n = len(per_day)
    step = (W - L - 8) / n
    bw = max(2.0, step * 0.6)
    ymax = max(per_day.values())
    ticks = sorted({0, round(ymax / 4), round(ymax / 2), round(ymax * 3 / 4), ymax})
    y = lambda v: H - B - (H - B - T) * v / ymax
    parts = []
    for t in ticks:
        parts.append(f'<line x1="{L}" x2="{W - 4}" y1="{y(t):.1f}" y2="{y(t):.1f}" class="grid"/>'
                     f'<text x="{L - 6}" y="{y(t) + 4:.1f}" class="ax" text-anchor="end">{t}</text>')
    keys = list(per_day)
    for i, (d, v) in enumerate(per_day.items()):
        x = L + i * step + (step - bw) / 2
        if v:
            parts.append(f'<rect x="{x:.1f}" y="{y(v):.1f}" width="{bw:.1f}" height="{H - B - y(v):.1f}" rx="1.5" fill="url(#g)">'
                         f'<title>{d.isoformat()} · {v}회</title></rect>')
            parts.append(f'<text x="{x + bw / 2:.1f}" y="{y(v) - 5:.1f}" class="val" text-anchor="middle">{v}</text>')
    for i in sorted({0, n // 2, n - 1}):
        x = L + i * step + step / 2
        parts.append(f'<text x="{x:.1f}" y="{H - 6}" class="ax" text-anchor="middle">{keys[i]:%m-%d}</text>')
    svg = (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="일별 커밋 추이">'
           '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
           '<stop offset="0" stop-color="#3157d5"/><stop offset="1" stop-color="#22a6b3"/></linearGradient></defs>'
           + ''.join(parts) + '</svg>')

    rows = ''.join(f'<tr><td>{a:%Y-%m-%d %H:%M}</td><td>{html.escape(s)}</td></tr>'
                   for _, a, _, s in commits)
    name = os.path.basename(root)
    fmt = lambda d: f'{d.year}. {d.month}. {d.day}.'
    sig_cls = 'ok' if anomalies == 0 else 'warn'

    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Git 개발 활동 보고서 · {html.escape(name)}</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;font-family:"Pretendard","Malgun Gothic",system-ui,sans-serif;background:#eef2fb;color:#141a2e}}
main{{max-width:1040px;margin:0 auto;padding:36px 24px 60px}}
.eyebrow{{font-size:12px;font-weight:800;letter-spacing:.14em;color:#3157d5}}
h1{{font-size:38px;margin:6px 0 4px}}
.sub{{color:#5b6580;font-size:13px}}
header{{display:flex;justify-content:space-between;align-items:flex-end}}
button{{border:0;background:#e3e9fb;color:#24409f;font-weight:700;padding:9px 14px;border-radius:8px;cursor:pointer}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:22px 0 14px}}
.card{{background:#fff;border-radius:14px;padding:18px 20px;box-shadow:0 1px 3px rgba(20,30,70,.08)}}
.k{{font-size:12px;color:#5b6580}}
.v{{font-size:28px;font-weight:800;margin-top:8px;font-variant-numeric:tabular-nums}}
.v small{{font-size:14px;font-weight:600;color:#5b6580;margin-left:3px}}
.grid2{{display:grid;grid-template-columns:2fr 1fr;gap:14px}}
.card h2{{font-size:16px;margin:0 0 12px;display:flex;justify-content:space-between}}
.card h2 span{{font-size:12px;font-weight:500;color:#5b6580}}
svg .grid{{stroke:#e6eaf3}} svg .ax{{font-size:11px;fill:#6b7590}} svg .val{{font-size:11px;font-weight:700;fill:#24409f}}
.mini{{border:1px solid #e6eaf3;border-radius:10px;padding:12px 14px;margin-bottom:10px}}
.mini b{{display:block;font-size:20px;margin-top:4px}}
.mini p{{margin:4px 0 0;font-size:12px;color:#5b6580}}
.ok{{color:#1a8a4a}} .warn{{color:#c2410c}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
td{{padding:7px 8px;border-top:1px solid #eef1f7;vertical-align:top}}
td:first-child{{white-space:nowrap;color:#5b6580;font-variant-numeric:tabular-nums;width:140px}}
details{{margin-top:14px}} summary{{cursor:pointer;font-weight:700}}
@media print{{button{{display:none}} body{{background:#fff}}}}
@media (max-width:760px){{.kpis{{grid-template-columns:repeat(2,1fr)}} .grid2{{grid-template-columns:1fr}}}}
</style></head><body><main>
<header><div><div class="eyebrow">GIT REPOSITORY AUDIT</div><h1>Git 개발 활동 보고서</h1>
<div class="sub">{html.escape(name)} · {html.escape(branch)} 브랜치</div></div>
<button onclick="print()">PDF / 인쇄</button></header>
<section class="kpis">
<div class="card"><div class="k">첫 커밋</div><div class="v">{fmt(first)}</div></div>
<div class="card"><div class="k">보고서 기준일</div><div class="v">{fmt(today)}</div></div>
<div class="card"><div class="k">관찰 기간</div><div class="v">{days}<small>일</small></div></div>
<div class="card"><div class="k">전체 커밋</div><div class="v">{total}<small>회</small></div></div>
</section>
<section class="grid2">
<div class="card"><h2>일별 커밋 추이 <span>0회 날짜 포함</span></h2>{svg}</div>
<div class="card"><h2>활동 요약</h2>
<div class="mini"><span class="k">가장 활발한 날</span><b>{top_day.isoformat()} · {top_n}회</b></div>
<div class="mini"><span class="k">활동일</span><b>{active}일 ({active / days * 100:.1f}%)</b><p>전체 관찰 기간 대비</p></div>
<div class="mini"><span class="k">하루 / 활동일 평균</span><b>{total / days:.2f} / {total / active:.2f}회</b></div>
<div class="mini"><span class="k">시각 이상 신호</span><b class="{sig_cls}">{anomalies}건</b>
<p>미래 작성 또는 작성·반영 시각 24시간 이상 차이. 이상 신호가 곧 조작을 의미하지는 않습니다.</p></div>
</div></section>
<details class="card"><summary>전체 커밋 목록 ({total}개)</summary><table>{rows}</table></details>
</main></body></html>
'''


def main():
    try:
        root, branch, commits = collect()
    except (subprocess.CalledProcessError, FileNotFoundError):
        print('Git 저장소를 찾지 못했습니다. 저장소 루트 폴더에서 실행하세요.')
        sys.exit(1)
    if not commits:
        print('커밋이 없습니다.')
        sys.exit(1)
    with open(REPORT, 'w', encoding='utf-8') as f:
        f.write(build(root, branch, commits))
    path = os.path.abspath(REPORT)
    print('보고서 생성:', path)
    if '--no-open' not in sys.argv:
        webbrowser.open('file:///' + path.replace('\\', '/'))


if __name__ == '__main__':
    main()
