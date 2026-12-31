# KBO 톡톡 재료 은행 상세 채우기 일꾼 21
# 한국시리즈 문 번호 7번도 두드려요.
# 결승타랑 홈런이 없으면 3루타 같은 다른 기록을 핵심 장면으로 넣어요.
# 빈칸 경기만 다시 채워요.

import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
URL = "https://www.koreabaseball.com/ws/Schedule.asmx/GetBoxScoreScroll"
SR_IDS = [0, 7, 3, 4, 5, 6, 9, 1, 2, 8, 10]
FALLBACK_LABELS = ["3루타", "2루타", "도루", "실책", "병살타", "주루사", "폭투", "포일"]

def headers_for(game):
    date = game["gameId"][:8]
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
        "Referer": "https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx?gameDate=" + date + "&gameId=" + game["gameId"] + "&leId=1&section=REVIEW",
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    }

def cell_text(cell):
    if isinstance(cell, dict):
        return str(cell.get("Text") or "").strip()
    return str(cell or "").strip()

def unwrap_table(table):
    if isinstance(table, str):
        table = json.loads(table)
    if isinstance(table, dict) and "table" in table:
        table = table["table"]
        if isinstance(table, str):
            table = json.loads(table)
    return table if isinstance(table, dict) else {}

def table_rows(table):
    table = unwrap_table(table)
    rows = []
    for row in table.get("rows") or []:
        cells = row.get("row") if isinstance(row, dict) else row
        if isinstance(cells, list):
            rows.append([cell_text(c) for c in cells])
    return rows

def unwrap(body):
    data = json.loads(body)
    if isinstance(data, dict) and "d" in data:
        data = data["d"]
    if isinstance(data, str):
        data = json.loads(data)
    return data

def good_value(value):
    return bool(value) and value not in ("없음", "-")

def parse_detail(body, game):
    data = unwrap(body)
    if not isinstance(data, dict):
        return None
    pitcher_tables = data.get("arrPitcher") or []
    if isinstance(pitcher_tables, dict):
        pitcher_tables = [pitcher_tables]
    starters = []
    results = {}
    for table in pitcher_tables:
        rows = [cells for cells in table_rows(table) if cells and cells[0] and cells[0] != "선수명"]
        starter = None
        for cells in rows:
            if any("선발" in cell for cell in cells):
                starter = cells[0]
            for cell in cells:
                if cell in ("승", "패", "세") and cell not in results:
                    results[cell] = cells[0]
        if starter is None and rows:
            starter = rows[0][0]
        if starter:
            starters.append(starter)
    if len(starters) < 2:
        return None
    etc = {}
    for cells in table_rows(data.get("tableEtc") or {}):
        if len(cells) >= 2 and cells[0]:
            etc[cells[0]] = cells[1]
    parts = []
    winning_hit = etc.get("결승타", "")
    if good_value(winning_hit):
        prefix = ""
        if game.get("homeScore", 0) > game.get("awayScore", 0) and re.search(r"(9|10|11|12)회말", winning_hit):
            prefix = "끝내기 "
        parts.append(prefix + "결승타 " + winning_hit)
    home_runs = etc.get("홈런", "")
    if good_value(home_runs):
        parts.append("홈런 " + home_runs)
    if not parts:
        for label in FALLBACK_LABELS:
            if good_value(etc.get(label, "")):
                parts.append(label + " " + etc[label])
                break
    key_scene = ", ".join(parts)
    if not key_scene and game.get("awayScore") == game.get("homeScore"):
        key_scene = "무승부"
    if not key_scene and results.get("승"):
        key_scene = "승리투수 " + results["승"]
    return {
        "awayStarter": starters[0],
        "homeStarter": starters[1],
        "keyScene": key_scene,
        "winPitcher": results.get("승", ""),
        "losePitcher": results.get("패", ""),
        "savePitcher": results.get("세", ""),
    }

def fetch_body(game, sr_id):
    params = {
        "leId": 1,
        "srId": sr_id,
        "seasonId": int(game["date"][:4]),
        "gameId": game["gameId"],
    }
    req = urllib.request.Request(URL, data=urllib.parse.urlencode(params).encode(), headers=headers_for(game))
    with urllib.request.urlopen(req, timeout=15) as res:
        return res.read().decode("utf-8", "ignore")

def fetch_detail(game):
    for sr_id in SR_IDS:
        for _ in range(2):
            try:
                detail = parse_detail(fetch_body(game, sr_id), game)
            except Exception:
                detail = None
            if detail:
                return detail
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
    detail = fetch_detail(test_game)
    print("보기 경기 읽은 결과:", detail, flush=True)
    if not detail:
        print("아직 못 읽어요 사진 보내주세요", flush=True)
        return
    done = 0
    filled = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {pool.submit(fetch_detail, g): g for g in todo}
        for fut in as_completed(futures):
            game = futures[fut]
            done += 1
            try:
                result = fut.result()
            except Exception:
                result = None
            if result:
                game.update(result)
                filled += 1
            if done % 200 == 0 or done == len(todo):
                print(done, "경기 봤어요 채운 경기", filled, "경기예요", flush=True)
    still = [g for g in all_games if needs_fill(g)]
    print("이번에 채운 경기", filled, "경기예요", flush=True)
    print("아직 빈칸인 경기", len(still), "경기예요", flush=True)
    no_starter = [g for g in still if not (g.get("awayStarter") and g.get("homeStarter"))]
    no_scene = [g for g in still if g.get("awayStarter") and g.get("homeStarter") and not g.get("keyScene")]
    print("선발 빈칸", len(no_starter), "경기 핵심장면 빈칸", len(no_scene), "경기예요", flush=True)
    for game in still[:30]:
        print("빈칸 보기", game["date"], game["away"], game.get("awayScore"), "vs", game["home"], game.get("homeScore"),
              "선발", game.get("awayStarter"), game.get("homeStarter"), "장면", game.get("keyScene"), flush=True)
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
