# KBO 톡톡 기출 문제 후보 쉬운 유형 만들기 일꾼 2
# 경기 상황, 소거, 유추, 다섯 고개 40문제를 만들어요.
# 자리 100개는 1번째랑 똑같이 다시 골라요. 경기가 바뀌지 않아요.

import json
import random
import re
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
TYPES = ["셔플", "네컷 분리", "인터뷰", "비디오 판독", "유추", "소거", "A3B1", "동선", "경기 상황", "다섯 고개"]
EASY_TYPES = ["경기 상황", "소거", "유추", "다섯 고개"]
YEARS = ["2022", "2023", "2024", "2025", "2026"]
SEED = 20261231
LABELS = ["끝내기", "결승타", "홈런", "3루타", "2루타", "도루", "실책", "병살타", "주루사", "폭투", "포일", "승리투수"]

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
                    "answerIndex": -1,
                    "stars": 0,
                })
    return slots

def key_player(scene):
    text = (scene or "").split(",")[0].strip()
    for label in LABELS:
        if text.startswith(label):
            text = text[len(label):].strip()
    if not text:
        return ""
    token = text.split()[0].split("(")[0]
    token = re.sub(r"[0-9]+호$", "", token)
    token = re.sub(r"[0-9]+$", "", token)
    return token

def masked_scene(slot):
    scene = slot["keyScene"]
    player = key_player(scene)
    if player:
        scene = scene.replace(player, "□□")
    return scene

def slot_rng(slot):
    return random.Random(SEED + sum(ord(c) for c in slot["id"]))

def make_choices(slot, correct, trap_pool):
    rng = slot_rng(slot)
    traps = []
    pool = list(dict.fromkeys([t for t in trap_pool if t and t != correct]))
    rng.shuffle(pool)
    for trap in pool:
        if trap not in traps:
            traps.append(trap)
        if len(traps) == 3:
            break
    choices = traps + [correct]
    rng.shuffle(choices)
    return choices, choices.index(correct)

def build_easy(slots, years):
    made = 0
    for slot in slots:
        if slot["type"] not in EASY_TYPES:
            continue
        year_games = years.get(str(slot["year"]), [])
        teams = []
        players = []
        matchups = []
        for game in year_games:
            teams += [game.get("away", ""), game.get("home", "")]
            players += [game.get("awayStarter", ""), game.get("homeStarter", ""), key_player(game.get("keyScene", ""))]
            if game.get("away") and game.get("home"):
                matchups.append(game["away"] + " vs " + game["home"])
        player = key_player(slot["keyScene"])
        if slot["type"] == "경기 상황":
            slot["question"] = (slot["date"] + " " + slot["away"] + " vs " + slot["home"] +
                                " 경기 핵심 장면은 '" + masked_scene(slot) + "'이야. 주인공은 누구야?")
            correct = player
            slot["choices"], slot["answerIndex"] = make_choices(slot, correct, players)
            slot["stars"] = 2
        elif slot["type"] == "소거":
            slot["question"] = ("단서로 찾아줘. 날짜는 " + slot["date"] + "야. 구장은 " + slot["stadium"] +
                                "야. 선발은 " + slot["awayStarter"] + " vs " + slot["homeStarter"] +
                                "야. 원정 팀은 어디야?")
            correct = slot["away"]
            slot["choices"], slot["answerIndex"] = make_choices(slot, correct, teams)
            slot["stars"] = 3
        elif slot["type"] == "유추":
            slot["question"] = (slot["date"] + " 경기야. " + slot["home"] + " 선발은 " + slot["homeStarter"] +
                                "야. 핵심 장면은 '" + masked_scene(slot) + "'이야. 상대 팀은 어디야?")
            correct = slot["away"]
            slot["choices"], slot["answerIndex"] = make_choices(slot, correct, teams)
            slot["stars"] = 3
        else:
            slot["question"] = ("다섯 고개야. 1) " + str(slot["year"]) + "년 경기야. 2) 구장은 " + slot["stadium"] +
                                "야. 3) 원정 선발은 " + slot["awayStarter"] + "야. 4) 홈 선발은 " +
                                slot["homeStarter"] + "야. 5) 핵심 장면은 '" + masked_scene(slot) +
                                "'이야. 두 팀은 어디야?")
            correct = slot["away"] + " vs " + slot["home"]
            slot["choices"], slot["answerIndex"] = make_choices(slot, correct, matchups)
            slot["stars"] = 2
        slot["answer"] = correct
        made += 1
    return made

def main():
    with open("materials.json", encoding="utf-8") as f:
        data = json.load(f)
    years = data.get("years") or {}
    slots = pick_slots(years)
    print("전체 자리", len(slots), "개예요", flush=True)
    made = build_easy(slots, years)
    print("쉬운 유형", made, "문제 만들었어요", flush=True)
    for type_name in EASY_TYPES:
        count = sum(1 for s in slots if s["type"] == type_name and s["question"])
        print(type_name, count, "문제예요", flush=True)
    bad_choices = [s for s in slots if s["question"] and len(s["choices"]) != 4]
    print("선지 4개 아닌 문제", len(bad_choices), "개예요", flush=True)
    bad_answer = [s for s in slots if s["question"] and s["choices"][s["answerIndex"]] != s["answer"]]
    print("정답 자리 틀린 문제", len(bad_answer), "개예요", flush=True)
    dup_choices = [s for s in slots if s["question"] and len(set(s["choices"])) != 4]
    print("선지 겹치는 문제", len(dup_choices), "개예요", flush=True)
    for type_name in EASY_TYPES:
        slot = next(s for s in slots if s["type"] == type_name)
        print("보기 문제", slot["id"], slot["question"], flush=True)
        print("보기 선지", slot["choices"], "정답", slot["answer"], flush=True)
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
