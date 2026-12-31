# KBO 톡톡 빈칸 이유 보기 일꾼 20
# 핵심장면 빈칸 경기랑 선발 빈칸 경기를 하나씩 열어서 봐요.

import json
import urllib.parse
import urllib.request

URL = "https://www.koreabaseball.com/ws/Schedule.asmx/GetBoxScoreScroll"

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

def fetch(game, sr_id):
    params = {"leId": 1, "srId": sr_id, "seasonId": int(game["date"][:4]), "gameId": game["gameId"]}
    req = urllib.request.Request(URL, data=urllib.parse.urlencode(params).encode(), headers=headers_for(game))
    with urllib.request.urlopen(req, timeout=15) as res:
        body = res.read().decode("utf-8", "ignore")
    data = json.loads(body)
    if isinstance(data, dict) and "d" in data:
        data = data["d"]
    if isinstance(data, str):
        data = json.loads(data)
    return body, data

def main():
    with open("materials.json", encoding="utf-8") as f:
        data = json.load(f)
    games = [g for year in sorted(data["years"]) for g in data["years"][year]]
    scene_empty = [g for g in games if g.get("awayStarter") and g.get("homeStarter") and not g.get("keyScene")]
    starter_empty = [g for g in games if not (g.get("awayStarter") and g.get("homeStarter"))]
    print("핵심장면 빈칸", len(scene_empty), "경기 선발 빈칸", len(starter_empty), "경기예요", flush=True)
    if scene_empty:
        game = scene_empty[0]
        print("장면 빈칸 보기", game["date"], game["away"], game["home"], game["gameId"], flush=True)
        body, inner = fetch(game, 0)
        print("본문", len(body), "글자 코드", inner.get("code"), "말", inner.get("msg"), flush=True)
        for cells in table_rows(inner.get("tableEtc") or {}):
            print("기록 줄:", cells[:4], flush=True)
    if starter_empty:
        game = starter_empty[0]
        print("선발 빈칸 보기", game["date"], game["away"], game["home"], game["gameId"], flush=True)
        for sr_id in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]:
            try:
                body, inner = fetch(game, sr_id)
                tables = inner.get("arrPitcher") or []
                rows = sum(len(table_rows(t)) for t in tables)
                print("srId", sr_id, "본문", len(body), "글자 코드", inner.get("code"), "말", inner.get("msg"),
                      "투수 표", len(tables), "개 투수 줄", rows, "개예요", flush=True)
            except Exception as e:
                print("srId", sr_id, "실패", type(e).__name__, e, flush=True)
    print("빈칸 이유 보기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
