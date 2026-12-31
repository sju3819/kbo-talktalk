# KBO 톡톡 기출 문제 후보 자리 만들기 일꾼 1
# 자리 100개를 만들어요. 10유형마다 10문제, 해마다 유형마다 2문제예요.
# 경기는 겹치지 않게 골라요. 같은 씨앗이라 다시 돌려도 같은 경기가 나와요.

import json
import random
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
TYPES = ["셔플", "네컷 분리", "인터뷰", "비디오 판독", "유추", "소거", "A3B1", "동선", "경기 상황", "다섯 고개"]
YEARS = ["2022", "2023", "2024", "2025", "2026"]
SEED = 20261231

def good_game(game):
    if not game.get("gameId"):
        return False
    if not (game.get("awayStarter") and game.get("homeStarter") and game.get("keyScene")):
        return False
    if game.get("awayScore") == game.get("homeScore"):
        return False
    return True

def pick_slots(years):
    rng = random.Random(SEED)
    pools = {}
    for year in YEARS:
        pool = [g for g in years.get(year, []) if good_game(g)]
        rng.shuffle(pool)
        pools[year] = pool
    used = set()
    slots = []
    for type_name in TYPES:
        for year in YEARS:
            picked = []
            for game in pools[year]:
                if game["gameId"] in used:
                    continue
                picked.append(game)
                used.add(game["gameId"])
                if len(picked) == 2:
                    break
            for index, game in enumerate(picked, start=1):
                slots.append({
                    "id": type_name + "-" + year + "-" + str(index),
                    "type": type_name,
                    "year": int(year),
                    "gameId": game["gameId"],
                    "date": game.get("date", ""),
                    "away": game.get("away", ""),
                    "home": game.get("home", ""),
                    "awayScore": game.get("awayScore"),
                    "homeScore": game.get("homeScore"),
                    "stadium": game.get("stadium", ""),
                    "awayStarter": game.get("awayStarter", ""),
                    "homeStarter": game.get("homeStarter", ""),
                    "keyScene": game.get("keyScene", ""),
                    "winPitcher": game.get("winPitcher", ""),
                    "losePitcher": game.get("losePitcher", ""),
                    "savePitcher": game.get("savePitcher", ""),
                    "question": "",
                    "choices": [],
                    "answer": "",
                })
    return slots

def main():
    with open("materials.json", encoding="utf-8") as f:
        data = json.load(f)
    years = data.get("years") or {}
    slots = pick_slots(years)
    print("전체 자리", len(slots), "개예요", flush=True)
    for type_name in TYPES:
        count = sum(1 for s in slots if s["type"] == type_name)
        print(type_name, count, "개예요", flush=True)
    for year in YEARS:
        count = sum(1 for s in slots if s["year"] == int(year))
        print(year, "년 자리", count, "개예요", flush=True)
    game_ids = [s["gameId"] for s in slots]
    print("겹치는 경기", len(game_ids) - len(set(game_ids)), "개예요", flush=True)
    for type_name in TYPES:
        slot = next(s for s in slots if s["type"] == type_name)
        print("보기 자리", slot["id"], slot["date"], slot["away"], slot["awayScore"], "vs",
              slot["home"], slot["homeScore"], slot["awayStarter"], slot["homeStarter"], slot["keyScene"], flush=True)
    output = {
        "updatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
        "total": len(slots),
        "slots": slots,
    }
    with open("candidates.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=1)
    print("candidates.json 저장 완료예요", flush=True)

if __name__ == "__main__":
    main()
