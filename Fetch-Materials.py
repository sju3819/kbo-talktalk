# KBO 톡톡 재료 은행 모으기 일꾼 2
# 2022년부터 2026년까지 경기 날짜, 두 팀, 점수, 구장을 모아 materials.json에 저장해요.
# 달마다 글자를 찍어줘서 어디서 막히는지 바로 보여요.
# 한 달이 8초 넘게 막히면 건너뛰어요.

import json
import urllib.request
import urllib.parse
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
TEAM_NAMES = {
    "LG": "LG", "OB": "두산", "SK": "SSG", "HT": "KIA", "SS": "삼성",
    "LT": "롯데", "HH": "한화", "WO": "키움", "KT": "KT", "NC": "NC",
    "DO": "두산", "SSG": "SSG", "KIA": "KIA", "SAM": "삼성",
    "LOT": "롯데", "HAN": "한화", "KIW": "키움",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Referer": "https://m.sports.naver.com/",
    "Accept": "application/json",
}

def fetch_month(year, month):
    first = f"{year}-{month:02d}-01"
    if month == 12:
        last = f"{year}-12-31"
    else:
        last_day = (datetime(year, month + 1, 1) - timedelta(days=1)).day
        last = f"{year}-{month:02d}-{last_day:02d}"
    params = {
        "fields": "basic,stadium,statusNum",
        "upperCategoryId": "kbaseball",
        "categoryId": "kbo",
        "fromDate": first,
        "toDate": last,
        "size": "500",
    }
    url = "https://api-gw.sports.naver.com/schedule/games?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=8) as res:
        data = json.loads(res.read().decode("utf-8"))
    return (data.get("result") or {}).get("games") or []

def team_name(game, side):
    name = game.get(side + "TeamName") or ""
    code = (game.get(side + "TeamCode") or "").upper()
    return name or TEAM_NAMES.get(code, code), code

def main():
    jobs = [(y, m) for y in range(2022, 2027) for m in range(1, 13)]
    print("달 60개 가져오기 시작해요", flush=True)
    raw = {}
    fail = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch_month, y, m): (y, m) for y, m in jobs}
        for fut in as_completed(futures):
            y, m = futures[fut]
            try:
                games = fut.result()
                raw[(y, m)] = games
                print(y, m, "월", len(games), "경기 가져왔어요", flush=True)
            except Exception as e:
                fail += 1
                raw[(y, m)] = []
                print(y, m, "월 실패", type(e).__name__, e, flush=True)
    print("실패한 달", fail, "개예요", flush=True)

    years = {}
    seen = set()
    for year in range(2022, 2027):
        games_out = []
        for month in range(1, 13):
            for g in raw.get((year, month), []):
                if g.get("statusCode") != "RESULT" or g.get("cancel"):
                    continue
                away, away_code = team_name(g, "away")
                home, home_code = team_name(g, "home")
                if away_code not in TEAM_NAMES and away not in TEAM_NAMES.values():
                    continue
                if home_code not in TEAM_NAMES and home not in TEAM_NAMES.values():
                    continue
                dt = g.get("gameDateTime") or ""
                date = dt[:10]
                if not date.startswith(str(year)):
                    continue
                key = g.get("gameId") or (date + away + home + dt)
                if key in seen:
                    continue
                seen.add(key)
                games_out.append({
                    "date": date,
                    "year": year,
                    "away": away,
                    "home": home,
                    "awayScore": g.get("awayTeamScore"),
                    "homeScore": g.get("homeTeamScore"),
                    "stadium": g.get("stadium") or "",
                    "awayStarter": g.get("awayStarterPitcherName") or g.get("awayPitcherName") or "",
                    "homeStarter": g.get("homeStarterPitcherName") or g.get("homePitcherName") or "",
                    "keyScene": "",
                    "gameId": g.get("gameId") or "",
                    "source": "네이버 스포츠 경기 기록",
                })
        games_out.sort(key=lambda x: x["date"])
        years[str(year)] = games_out
        print(year, len(games_out), "경기예요", flush=True)
    total = sum(len(v) for v in years.values())
    print("전체", total, "경기예요", flush=True)
    if total == 0:
        raise SystemExit("경기를 하나도 못 가져왔어요. 옛날 materials.json을 그대로 둬요.")
    out = {
        "updatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
        "counts": {y: len(v) for y, v in years.items()},
        "years": years,
    }
    with open("materials.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("materials.json 저장 완료예요", flush=True)

if __name__ == "__main__":
    main()
