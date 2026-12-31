# KBO 톡톡 재료 은행 모으기 일꾼 6
# KBO 공식 일정에서 2022년부터 2026년까지 정규시즌이랑 가을야구 경기를 가져와요.
# 경기 날짜, 두 팀, 점수, 구장을 materials.json에 저장해요.
# 선발투수와 핵심 장면은 빈칸으로 두고 다음 단계에서 채워요.

import html
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
OPENING = {
    2022: date(2022, 4, 2),
    2023: date(2023, 4, 1),
    2024: date(2024, 3, 23),
    2025: date(2025, 3, 22),
    2026: date(2026, 3, 28),
}
TEAMS = ["LG", "두산", "SSG", "KIA", "삼성", "롯데", "한화", "키움", "KT", "NC"]
TEAM_RE = "|".join(TEAMS)
PLAY_RE = re.compile(r"^(" + TEAM_RE + r")(\d+)vs(\d+)(" + TEAM_RE + r")$")
DAY_RE = re.compile(r"(\d{2})\.(\d{2})")
GAME_ID_RE = re.compile(r"gameId=([A-Za-z0-9]+)")
STADIUM_SHORT = {
    "잠실": "서울 잠실",
    "고척": "서울 고척스카이돔",
    "인천": "인천 SSG랜더스필드",
    "문학": "인천 SSG랜더스필드",
    "수원": "수원 KT위즈파크",
    "대구": "대구 삼성라이온즈파크",
    "광주": "광주 기아챔피언스필드",
    "사직": "부산 사직",
    "창원": "창원 NC파크",
    "마산": "창원 마산",
    "포항": "포항",
    "울산": "울산 문수",
    "청주": "청주",
    "군산": "군산",
    "강릉": "강릉",
    "제주": "제주",
    "목동": "서울 목동",
}
HOME_STADIUM = {
    "LG": "서울 잠실",
    "두산": "서울 잠실",
    "SSG": "인천 SSG랜더스필드",
    "키움": "서울 고척스카이돔",
    "KT": "수원 KT위즈파크",
    "삼성": "대구 삼성라이온즈파크",
    "롯데": "부산 사직",
    "NC": "창원 NC파크",
    "KIA": "광주 기아챔피언스필드",
    "한화": "대전 한화생명 볼파크",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Referer": "https://www.koreabaseball.com/Schedule/Schedule.aspx",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "X-Requested-With": "XMLHttpRequest",
}

def strip_tags(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()

def stadium_name(raw, year):
    if raw == "대전":
        if year >= 2025:
            return "대전 한화생명 볼파크"
        return "대전 한화생명 이글스파크"
    return STADIUM_SHORT.get(raw, raw)

def parse_month(data, year, season_type):
    games = []
    current = None
    for row_obj in data.get("rows") or []:
        play_text = ""
        stadium_raw = ""
        game_id = ""
        for cell in row_obj.get("row") or []:
            raw = cell.get("Text") or ""
            cls = cell.get("Class") or ""
            text = strip_tags(raw)
            if cls == "day":
                match = DAY_RE.search(text)
                if match:
                    current = date(year, int(match.group(1)), int(match.group(2)))
            elif cls == "play":
                play_text = text.replace(" ", "")
            if text in STADIUM_SHORT or text == "대전":
                stadium_raw = text
            id_match = GAME_ID_RE.search(raw)
            if id_match:
                game_id = id_match.group(1)
        match = PLAY_RE.match(play_text)
        if not match or current is None or current < OPENING[year]:
            continue
        away, away_score, home_score, home = match.groups()
        if stadium_raw:
            stadium = stadium_name(stadium_raw, year)
            stadium_note = "KBO 공식 일정"
        else:
            stadium = HOME_STADIUM.get(home, "")
            stadium_note = "홈팀 대표 구장"
        games.append({
            "date": current.isoformat(),
            "year": year,
            "seasonType": season_type,
            "away": away,
            "home": home,
            "awayScore": int(away_score),
            "homeScore": int(home_score),
            "stadium": stadium,
            "stadiumNote": stadium_note,
            "awayStarter": "",
            "homeStarter": "",
            "keyScene": "",
            "gameId": game_id,
            "source": "KBO 공식 일정",
        })
    return games

def fetch_month(year, month, season_type):
    if season_type == "정규시즌":
        sr_id_list = "0"
    else:
        sr_id_list = "1,2,3,4,5,6,7,8,9"
    body = urllib.parse.urlencode({
        "leId": "1",
        "srIdList": sr_id_list,
        "seasonId": str(year),
        "gameMonth": f"{month:02d}",
        "teamId": "",
    }).encode("utf-8")
    url = "https://www.koreabaseball.com/ws/Schedule.asmx/GetScheduleList"
    last_error = None
    for _ in range(2):
        try:
            req = urllib.request.Request(url, data=body, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as res:
                data = json.loads(res.read().decode("utf-8", "ignore"))
            return parse_month(data, year, season_type)
        except Exception as e:
            last_error = e
    raise last_error

def main():
    jobs = []
    for year in range(2022, 2027):
        for month in range(3, 11):
            jobs.append((year, month, "정규시즌"))
        for month in range(9, 12):
            jobs.append((year, month, "가을야구"))
    print("달", len(jobs), "개 가져오기 시작해요", flush=True)
    years = {str(y): [] for y in range(2022, 2027)}
    seen = set()
    fail = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch_month, y, m, t): (y, m, t) for y, m, t in jobs}
        for fut in as_completed(futures):
            year, month, season_type = futures[fut]
            try:
                games = fut.result()
            except Exception as e:
                fail += 1
                print(year, month, "월", season_type, "실패", type(e).__name__, e, flush=True)
                continue
            added = 0
            for game in games:
                key = game["gameId"] or (
                    game["date"] + game["away"] + game["home"]
                    + str(game["awayScore"]) + str(game["homeScore"])
                )
                if key in seen:
                    continue
                seen.add(key)
                years[str(year)].append(game)
                added += 1
            print(year, month, "월", season_type, added, "경기 가져왔어요", flush=True)
    print("실패한 달", fail, "개예요", flush=True)
    for year in range(2022, 2027):
        years[str(year)].sort(key=lambda x: (x["date"], x["gameId"]))
        fall = sum(1 for g in years[str(year)] if g["seasonType"] == "가을야구")
        print(year, len(years[str(year)]), "경기예요 가을야구", fall, "경기예요", flush=True)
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
