# KBO 톡톡 재료 은행 모으기 일꾼
# 2022년부터 2026년까지 경기 날짜, 두 팀, 점수, 구장을 모아 materials.json에 저장해요.
# 선발투수와 핵심 장면은 빈칸으로 두고, 다음 단계에서 경기별 상세로 채워요.

import json
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
TEAM_NAMES = {
    "LG": "LG", "OB": "두산", "SK": "SSG", "HT": "KIA", "SS": "삼성",
    "LT": "롯데", "HH": "한화", "WO": "키움", "KT": "KT", "NC": "NC",
    "DO": "두산", "SSG": "SSG", "KIA": "KIA", "SAM": "삼성",
    "LOT": "롯데", "HAN": "한화", "KIW": "키움",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}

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
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.loads(res.read().decode("utf-8"))
    return (data.get("result") or {}).get("games") or []

def team_name(game, side):
    name = game.get(side + "TeamName") or ""
    code = (game.get(side + "TeamCode") or "").upper()
    return name or TEAM_NAMES.get(code, code), code

def main():
    years = {}
    seen = set()
    for year in range(2022, 2027):
        games_out = []
        for month in range(1, 13):
            try:
                games = fetch_month(year, month)
            except Exception as e:
                print(year, month, "가져오기 실패", e)
                continue
            for g in games:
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
            time.sleep(0.3)
        games_out.sort(key=lambda x: x["date"])
        years[str(year)] = games_out
        print(year, len(games_out), "경기")
    total = sum(len(v) for v in years.values())
    print("전체", total, "경기")
    if total == 0:
        raise SystemExit("경기를 하나도 못 가져왔어요. 옛날 materials.json을 그대로 둬요.")
    out = {
        "updatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
        "counts": {y: len(v) for y, v in years.items()},
        "years": years,
    }
    with open("materials.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("materials.json 저장 완료")

if __name__ == "__main__":
    main()
