#!/usr/bin/env python3
"""코스피·나스닥 종합지수 일봉을 Yahoo Finance에서 받아 chart/data/index/<이름>.js 로 저장 (표준 라이브러리만).
형식: const IDX=[["YYYY-MM-DD", 시가, 고가, 저가, 종가], ...]  (날짜 = 그 거래소 현지 날짜)
매번 1997년부터 전부 다시 받아 덮어씀(작아서 괜찮음). 실패하면 기존 파일 유지."""
import json, os, sys, time, urllib.request, datetime as dt
from zoneinfo import ZoneInfo
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "chart", "data", "index")
TICKERS = {"kospi": ("^KS11", "Asia/Seoul"), "nasdaq": ("^IXIC", "America/New_York")}

def get(url):
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except Exception as e:
            print("재시도", k + 1, e); time.sleep(3 * (k + 1))
    return None

os.makedirs(ROOT, exist_ok=True)
p1, p2 = int(dt.datetime(1997, 1, 1, tzinfo=dt.timezone.utc).timestamp()), int(time.time()) + 86400
for name, (tk, tz) in TICKERS.items():
    raw = None
    for host in ("query1", "query2"):
        raw = get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(tk)}?period1={p1}&period2={p2}&interval=1d")
        if raw: break
    if not raw:
        print(name, "받기 실패 → 기존 파일 유지"); continue
    r = json.loads(raw)["chart"]["result"][0]; q = r["indicators"]["quote"][0]; z = ZoneInfo(tz)
    rows, seen = [], set()
    for t, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]):
        if None in (o, h, l, c) or o <= 0: continue
        d = dt.datetime.fromtimestamp(t, z).date().isoformat()
        if d in seen: continue
        seen.add(d); rows.append([d, round(o, 2), round(h, 2), round(l, 2), round(c, 2)])
    rows.sort()
    if len(rows) < 1000:
        print(name, "데이터가 너무 적음", len(rows), "→ 기존 파일 유지"); continue
    with open(os.path.join(ROOT, name + ".js"), "w", encoding="utf-8") as f:
        f.write(f"// {tk} 일봉 (Yahoo Finance) [날짜(현지), 시가, 고가, 저가, 종가]\nconst IDX=" + json.dumps(rows, separators=(",", ":")) + ";")
    print(name, len(rows), "일", rows[0][0], "~", rows[-1][0])
