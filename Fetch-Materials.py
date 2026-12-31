# KBO 톡톡 기출 문제 후보 인터뷰 판독 동선 문제 만들기 일꾼 5
# 인터뷰, 비디오 판독, 동선 30문제를 만들어요. 지어낸 말은 넣지 않아요.
# 자리 100개는 1번째랑 똑같이 다시 골라요. 경기가 바뀌지 않아요.

import json
import random
import urllib.parse
import urllib.request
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


TEXT_TYPES = ["셔플", "A3B1", "네컷 분리"]

def can_make(name, cards):
    pool = list(cards)
    for char in name:
        if char not in pool:
            return False
        pool.remove(char)
    return True

def game_infos(slot):
    return [
        slot["date"] + " 경기",
        slot["stadium"] + " 구장",
        "선발 " + slot["awayStarter"] + " vs " + slot["homeStarter"],
        slot["away"] + " " + str(slot["awayScore"]) + " 대 " + str(slot["homeScore"]) + " " + slot["home"],
    ]

def other_infos(game):
    return [
        str(game.get("date", "")) + " 경기",
        str(game.get("stadium", "")) + " 구장",
        "선발 " + str(game.get("awayStarter", "")) + " vs " + str(game.get("homeStarter", "")),
        str(game.get("away", "")) + " " + str(game.get("awayScore")) + " 대 " + str(game.get("homeScore")) + " " + str(game.get("home", "")),
    ]

def split_pieces(text):
    words = text.split()
    if len(words) >= 4:
        size = (len(words) + 3) // 4
        pieces = [" ".join(words[i:i + size]) for i in range(0, len(words), size)]
    else:
        size = max(1, (len(text) + 3) // 4)
        pieces = [text[i:i + size] for i in range(0, len(text), size)]
    while len(pieces) < 4:
        pieces.append("")
    return pieces[:4]

def build_text(slots, years):
    made = 0
    for slot in slots:
        if slot["type"] not in TEXT_TYPES:
            continue
        rng = slot_rng(slot)
        year_games = years.get(str(slot["year"]), [])
        players = []
        for game in year_games:
            players += [game.get("awayStarter", ""), game.get("homeStarter", ""), key_player(game.get("keyScene", ""))]
        player = key_player(slot["keyScene"])
        if slot["type"] == "셔플":
            cards = list(player)
            char_pool = []
            for name in players:
                if name and name != player:
                    char_pool += list(name)
            rng.shuffle(char_pool)
            for char in char_pool:
                if len(cards) >= 10:
                    break
                cards.append(char)
            rng.shuffle(cards)
            slot["cards"] = cards
            slot["question"] = ("카드 10장이야. 글자는 '" + " · ".join(cards) +
                                "'야. 카드 글자로 만들 수 있는 주인공 이름은 누구야?")
            correct = player
            trap_pool = [name for name in players if name and not can_make(name, cards)]
            slot["choices"], slot["answerIndex"] = make_choices(slot, correct, trap_pool)
            slot["stars"] = 2
        elif slot["type"] == "A3B1":
            infos = game_infos(slot)
            odd_kind = rng.randrange(4)
            odd_info = ""
            others = [g for g in year_games if g.get("gameId") != slot["gameId"]]
            rng.shuffle(others)
            for game in others:
                candidate = other_infos(game)[odd_kind]
                if candidate and candidate not in infos:
                    odd_info = candidate
                    break
            chosen = [info for index, info in enumerate(infos) if index != odd_kind]
            slot["question"] = (slot["away"] + " vs " + slot["home"] +
                                " 경기 정보 3개랑 다른 경기 정보 1개 섞여 있어. 다른 경기 정보 골라줘.")
            correct = odd_info
            choices = chosen + [correct]
            rng.shuffle(choices)
            slot["choices"] = choices
            slot["answerIndex"] = choices.index(correct)
            slot["stars"] = 3
        else:
            pieces = split_pieces(masked_scene(slot))
            order = [0, 1, 2, 3]
            rng.shuffle(order)
            shown = [pieces[index] for index in order]
            correct_order = [str(order.index(index) + 1) for index in range(4)]
            correct = "-".join(correct_order)
            slot["pieces"] = shown
            slot["question"] = ("네컷 분리야. 1조각 '" + shown[0] + "' 2조각 '" + shown[1] +
                                "' 3조각 '" + shown[2] + "' 4조각 '" + shown[3] +
                                "'야. 바른 순서 골라줘.")
            perms = [correct]
            while len(perms) < 4:
                perm = [1, 2, 3, 4]
                rng.shuffle(perm)
                text = "-".join(str(n) for n in perm)
                if text not in perms:
                    perms.append(text)
            rng.shuffle(perms)
            slot["choices"] = perms
            slot["answerIndex"] = perms.index(correct)
            slot["stars"] = 3
        slot["answer"] = correct
        made += 1
    return made



HARD_TYPES = ["인터뷰", "비디오 판독", "동선"]

def base_answer(scene):
    match = re.search(r"([123])루서", scene or "")
    if match:
        return match.group(1) + "루"
    if "홈런" in (scene or ""):
        return "홈"
    match = re.search(r"([123])루", scene or "")
    if match:
        return match.group(1) + "루"
    return ""

def build_hard(slots, years):
    made = 0
    for slot in slots:
        if slot["type"] not in HARD_TYPES:
            continue
        rng = slot_rng(slot)
        year_games = years.get(str(slot["year"]), [])
        players = []
        scenes = []
        for game in year_games:
            players += [game.get("awayStarter", ""), game.get("homeStarter", ""), key_player(game.get("keyScene", ""))]
            if game.get("keyScene"):
                scenes.append(game["keyScene"])
        player = key_player(slot["keyScene"])
        if slot["type"] == "인터뷰":
            slot["question"] = (slot["date"] + " " + slot["away"] + " vs " + slot["home"] +
                                " 경기 끝나고 인터뷰 주인공은 누구야? 단서는 핵심 장면 '" +
                                masked_scene(slot) + "'이야.")
            correct = player
            slot["choices"], slot["answerIndex"] = make_choices(slot, correct, players)
            slot["stars"] = 2
        elif slot["type"] == "비디오 판독":
            slot["question"] = (slot["date"] + " " + slot["away"] + " vs " + slot["home"] +
                                " 경기 비디오 판독 화면이야. 핵심 장면 설명으로 맞는 거 골라줘.")
            correct = slot["keyScene"]
            slot["choices"], slot["answerIndex"] = make_choices(slot, correct, scenes)
            slot["stars"] = 3
        else:
            answer_base = base_answer(slot["keyScene"])
            if answer_base:
                slot["question"] = (slot["date"] + " " + slot["away"] + " vs " + slot["home"] +
                                    " 경기 동선 문제야. 핵심 장면은 '" + masked_scene(slot) +
                                    "'이야. 주인공은 어디에서 움직였어?")
                correct = answer_base
                choices = ["1루", "2루", "3루", "홈"]
                rng.shuffle(choices)
                slot["choices"] = choices
                slot["answerIndex"] = choices.index(correct)
            else:
                slot["question"] = (slot["date"] + " " + slot["away"] + " vs " + slot["home"] +
                                    " 경기 동선 문제야. 주인공 " + player +
                                    " 움직인 길 설명으로 맞는 거 골라줘.")
                correct = slot["keyScene"]
                slot["choices"], slot["answerIndex"] = make_choices(slot, correct, scenes)
            slot["stars"] = 3
        slot["answer"] = correct
        made += 1
    return made

def main():
    with open("materials.json", encoding="utf-8") as f:
        data = json.load(f)
    years = data.get("years") or {}
    slots = pick_slots(years)
    print("전체 자리", len(slots), "개예요", flush=True)
    made_easy = build_easy(slots, years)
    print("쉬운 유형", made_easy, "문제 만들었어요", flush=True)
    made_text = build_text(slots, years)
    print("글자 틀 유형", made_text, "문제 만들었어요", flush=True)
    made_hard = build_hard(slots, years)
    print("인터뷰 판독 동선", made_hard, "문제 만들었어요", flush=True)
    print("문제 다 합치면", made_easy + made_text + made_hard, "문제예요", flush=True)
    for type_name in TYPES:
        count = sum(1 for s in slots if s["type"] == type_name and s["question"])
        print(type_name, count, "문제예요", flush=True)
    bad_choices = [s for s in slots if s["question"] and len(s["choices"]) != 4]
    print("선지 4개 아닌 문제", len(bad_choices), "개예요", flush=True)
    bad_answer = [s for s in slots if s["question"] and s["choices"][s["answerIndex"]] != s["answer"]]
    print("정답 자리 틀린 문제", len(bad_answer), "개예요", flush=True)
    dup_choices = [s for s in slots if s["question"] and len(set(s["choices"])) != 4]
    print("선지 겹치는 문제", len(dup_choices), "개예요", flush=True)
    empty = [s for s in slots if not s["question"]]
    print("빈 문제", len(empty), "개예요", flush=True)
    for type_name in HARD_TYPES:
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
