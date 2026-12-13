#!/usr/bin/env python3
"""코스피·나스닥100 선물·SOXL ETF 1시간봉(2026-01-01~)을 Yahoo Finance에서 받아 chart/data/hourly/<이름>.js 로 저장 (표준 라이브러리만).
형식: const H=[[시작시각(유닉스 '분'), 시가, 고가, 저가, 종가, 거래량(, 정규장=1 — soxl만)], ...]
soxl은 프리·애프터마켓 포함(미국 동부 04:00~20:00), 마지막 칸 1 = 정규장(09:30~16:00 ET) 봉  시작시각은 UTC 기준 유닉스 분(한국시간 = +540분)
Yahoo 1시간봉은 최근 730일까지만 주므로 2026년치는 매번 전부 다시 받아 덮어씀. 실패하면 기존 파일 유지.
(시장 환경 비교 사이트 chart/env/ 용)"""
from zoneinfo import ZoneInfo
import json, os, time, urllib.request, urllib.parse, datetime as dt
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "chart", "data", "hourly")
TICKERS = {"kospi": "^KS11", "nq": "NQ=F", "soxl": "SOXL"}
ET = ZoneInfo("America/New_York")
START = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)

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
p1, p2 = int(START.timestamp()), int(time.time()) + 3600
for name, tk in TICKERS.items():
    raw = None
    for host in ("query1", "query2"):
        raw = get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(tk)}?period1={p1}&period2={p2}&interval=1h" + ("&includePrePost=true" if name == "soxl" else ""))
        if raw: break
    if not raw:
        print(name, "받기 실패 → 기존 파일 유지"); continue
    try:
        r = json.loads(raw)["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    except Exception as e:
        print(name, "형식 오류", e, "→ 기존 파일 유지"); continue
    rows, seen = [], set()
    for t, o, h, l, c, v in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]):
        if None in (o, h, l, c) or o <= 0: continue
        m = t // 60
        m -= m % 60 if name == "nq" else 0          # 선물 마지막 봉(21:59:59 등)은 정시로 맞춤
        if m in seen: continue
        row = [m, round(o, 2), round(h, 2), round(l, 2), round(c, 2), int(v or 0)]
        if name == "soxl":
            e = dt.datetime.fromtimestamp(t, ET); hm = e.hour * 60 + e.minute
            row.append(1 if 570 <= hm < 960 else 0)
        seen.add(m); rows.append(row)
    rows.sort()
    if len(rows) < 500:
        print(name, "데이터가 너무 적음", len(rows), "→ 기존 파일 유지"); continue
    with open(os.path.join(ROOT, name + ".js"), "w", encoding="utf-8") as f:
        f.write(f"// {name} 1시간봉 (Yahoo Finance) [시작시각(유닉스 분, UTC), 시가, 고가, 저가, 종가, 거래량" + (", 정규장" if name == "soxl" else "") + "]\nconst H="
                + json.dumps(rows, separators=(",", ":")) + ";")
    kst = lambda m: (dt.datetime.fromtimestamp(m * 60, dt.timezone.utc) + dt.timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")
    print(name, len(rows), "봉", kst(rows[0][0]), "~", kst(rows[-1][0]), "(KST)")
