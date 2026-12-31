# KBO 톡톡 재료 은행 상세 채우기 일꾼 10
# 진짜 문은 Review.aspx랑 ReviewNew.aspx예요.
# leId, srId, seasonId, gameId를 보내야 선발투수가 나와요.
# 보기 경기로 먼저 읽어보고, 읽히면 3677경기를 다 채워요.
# 이미 채운 경기는 건너뛰어요. 다시 돌리면 못 채운 경기만 다시 해봐요.

import html
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Referer": "https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx",
    "X-Requested-With": "XMLHttpRequest",
}
BASE = "https://www.koreabaseball.com"
WAYS = [
    ("리뷰새것 보내기", "POST", BASE + "/Schedule/GameCenter/ReviewNew.aspx"),
    ("리뷰 보내기", "POST", BASE + "/Schedule/GameCenter/Review.aspx"),
    ("리뷰새것 열기", "GET", BASE + "/Schedule/GameCenter/ReviewNew.aspx"),
    ("리뷰 열기", "GET", BASE + "/Schedule/GameCenter/Review.aspx"),
]
SR_IDS = [0, 3, 4, 5, 6, 9, 1]
STARTER_RE = re.compile(r"^([^|]{2,20}?)\s*\|\s*선발(?:\s*\||\s|$)")
RESULT_RE = re.compile(r"^([^|]{2,20}?)\s*\|\s*(?:선발|구원|마무리)\s*\|\s*(승|패|세)(?:\s*\||\s|$)")
NEXT_LABELS = ["2루타", "3루타", "도루자", "도루", "실책", "병살타", "잔루", "심판", "관중", "경기시간", "폭투", "보크", "포일", "홈런", "결승타"]

def html_to_lines(raw):
    raw = re.sub(r"<script.*?</script>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<style.*?</style>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"</t[dh]>", " | ", raw, flags=re.I)
    raw = re.sub(r"</tr>", "\n", raw, flags=re.I)
    raw = re.sub(r"<br[^>]*>", "\n", raw, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip(" |")
        if line:
            lines.append(line)
    return lines

def label_value(text, label, start=0):
    match = re.search(label + r"\s*[:：|]?\s*([^\n|]+)", text[start:])
    if not match:
        return ""
    value = match.group(1).strip()
    for next_label in NEXT_LABELS:
        if next_label == label:
            continue
        pos = value.find(next_label)
        if pos > 0:
            value = value[:pos].strip(" ,")
    return value

def parse_detail(raw, game):
    lines = html_to_lines(raw)
    text = "\n".join(lines)
    away, home = game["away"], game["home"]
    starters = []
    results = {}
    current_team = None
    for line in lines:
        for team in (away, home):
            if team in line and "투수" in line:
                current_team = team
        match = STARTER_RE.search(line)
        if match:
            name = match.group(1).strip()
            if name and name != "선수명":
                starters.append((current_team, name))
        result = RESULT_RE.search(line)
        if result:
            results[result.group(2)] = result.group(1).strip()
    if len(starters) < 2:
        return None
    by_team = {team: name for team, name in starters if team in (away, home)}
    if away in by_team and home in by_team:
        away_starter, home_starter = by_team[away], by_team[home]
    else:
        away_starter, home_starter = starters[0][1], starters[1][1]
    start = text.find("주요기록")
    if start < 0:
        start = max(0, text.find("결승타"))
    winning_hit = label_value(text, "결승타", start)
    home_runs = label_value(text, "홈런", start)
    parts = []
    if winning_hit and winning_hit not in ("없음", "-"):
        prefix = ""
        if game.get("homeScore", 0) > game.get("awayScore", 0) and re.search(r"(9|10|11|12)회말", winning_hit):
            prefix = "끝내기 "
        parts.append(prefix + "결승타 " + winning_hit)
    if home_runs and home_runs not in ("없음", "-"):
        parts.append("홈런 " + home_runs)
    key_scene = ", ".join(parts)
    if not key_scene and game.get("awayScore") == game.get("homeScore"):
        key_scene = "무승부"
    return {
        "awayStarter": away_starter,
        "homeStarter": home_starter,
        "keyScene": key_scene,
        "winPitcher": results.get("승", ""),
        "losePitcher": results.get("패", ""),
        "savePitcher": results.get("세", ""),
    }

def fetch_way(way, game, sr_id):
    name, method, url = way
    params = {
        "leId": 1,
        "srId": sr_id,
        "seasonId": int(game["date"][:4]),
        "gameId": game["gameId"],
    }
    last_error = None
    for _ in range(2):
        try:
            if method == "POST":
                data = urllib.parse.urlencode(params).encode()
                headers = {**HEADERS, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
                req = urllib.request.Request(url, data=data, headers=headers)
            else:
                req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12) as res:
                return res.read().decode("utf-8", "ignore")
        except Exception as e:
            last_error = e
    raise last_error

def fetch_detail(game, ways):
    for way in ways:
        for sr_id in SR_IDS:
            try:
                detail = parse_detail(fetch_way(way, game, sr_id), game)
            except Exception:
                detail = None
            if detail:
                return detail
            if sr_id == 0 and way != ways[0]:
                break
    return None

def needs_fill(game):
    return not (game.get("awayStarter") and game.get("homeStarter") and game.get("keyScene"))

def main():
    with open("materials.json", encoding="utf-8") as f:
        data = json.load(f)
    years = data.get("years") or {}
    all_games = [g for year in sorted(years) for g in years[year]]
    print("전체", len(all_games), "경기예요", flush=True)
    todo = [g for g in all_games if needs_fill(g) and g.get("gameId")]
    print("채울 경기", len(todo), "경기예요", flush=True)
    if not todo:
        print("다 채워져 있어요", flush=True)
        return
    test_game = todo[0]
    print("보기 경기", test_game["date"], test_game["away"], test_game["home"], test_game["gameId"], flush=True)
    good_ways = []
    for way in WAYS:
        try:
            raw = fetch_way(way, test_game, 0)
            lines = html_to_lines(raw)
            print("방식", way[0], "성공", len(raw), "글자 선발포함", "선발" in raw, "결승타포함", "결승타" in raw, flush=True)
            for line in [x for x in lines if "선발" in x or "결승타" in x][:5]:
                print("방식", way[0], "줄:", line[:170], flush=True)
            detail = parse_detail(raw, test_game)
            print("방식", way[0], "읽은 결과:", detail, flush=True)
            if detail:
                good_ways.append(way)
        except Exception as e:
            print("방식", way[0], "실패", type(e).__name__, e, flush=True)
    if not good_ways:
        print("아직 못 읽어요 위에 방식 줄 사진 보내주세요", flush=True)
        return
    ways = good_ways + [w for w in WAYS if w not in good_ways]
    done = 0
    filled = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {pool.submit(fetch_detail, g, ways): g for g in todo}
        for fut in as_completed(futures):
            game = futures[fut]
            done += 1
            try:
                detail = fut.result()
            except Exception:
                detail = None
            if detail:
                game.update(detail)
                filled += 1
            if done % 200 == 0 or done == len(todo):
                print(done, "경기 봤어요 채운 경기", filled, "경기예요", flush=True)
    still = [g for g in all_games if needs_fill(g)]
    print("이번에 채운 경기", filled, "경기예요", flush=True)
    print("아직 빈칸인 경기", len(still), "경기예요", flush=True)
    for year in sorted(years):
        games = years[year]
        ok = sum(1 for g in games if not needs_fill(g))
        print(year, ok, "/", len(games), "경기 채워졌어요", flush=True)
    for game in all_games[:2] + all_games[-2:]:
        print("보기", game["date"], game["away"], game.get("awayStarter"), "vs", game["home"], game.get("homeStarter"), game.get("keyScene"), flush=True)
    data["updatedAt"] = datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    data["counts"] = {y: len(v) for y, v in years.items()}
    with open("materials.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("materials.json 저장 완료예요", flush=True)

if __name__ == "__main__":
    main()
