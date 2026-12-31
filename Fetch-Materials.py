# KBO 톡톡 기출 문제 확정 저장 일꾼 9
# 통과한 100문제를 questions.json 기출 칸에 넣어요.

import json
import os
import random
import re
import subprocess
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
TYPES = ["셔플", "네컷 분리", "인터뷰", "비디오 판독", "유추", "소거", "A3B1", "동선", "경기 상황", "다섯 고개"]
EASY_TYPES = ["경기 상황", "소거", "유추", "다섯 고개"]
TEXT_TYPES = ["셔플", "A3B1", "네컷 분리"]
HARD_TYPES = ["인터뷰", "비디오 판독", "동선"]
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

def short_scene(scene):
    return (scene or "").split(",")[0].strip()

def masked_scene(slot):
    scene = short_scene(slot["keyScene"])
    player = key_player(scene)
    if player:
        scene = scene.replace(player, "□□")
    scene = re.sub(r"[가-힣]{2,4}([0-9]+호)", r"□□\1", scene)
    for name in [slot.get("awayStarter", ""), slot.get("homeStarter", ""),
                 slot.get("winPitcher", ""), slot.get("losePitcher", ""), slot.get("savePitcher", "")]:
        if name and name != player:
            scene = scene.replace(name, "□□")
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
    size = max(1, (len(text) + 3) // 4)
    pieces = [text[i:i + size] for i in range(0, len(text), size)]
    while len(pieces) < 4:
        pieces.append("·")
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
            correct = short_scene(slot["keyScene"])
            slot["choices"], slot["answerIndex"] = make_choices(slot, correct, [short_scene(s) for s in scenes])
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
                correct = short_scene(slot["keyScene"])
                slot["choices"], slot["answerIndex"] = make_choices(slot, correct, [short_scene(s) for s in scenes])
            slot["stars"] = 3
            slot["hint30"] = str(slot["year"]) + "년 " + slot["stadium"] + " 경기야."
            slot["hint45"] = slot["home"] + " 선발은 " + slot["homeStarter"] + "야."
        slot["answer"] = correct
        made += 1
    return made

def ambiguous_dongseon(scene):
    return "만루" in (scene or "") or ("홈런" in (scene or "") and "루서" in (scene or ""))

def fix_dongseon_slots(slots, years):
    used = set(s["gameId"] for s in slots)
    changed = 0
    for slot in slots:
        if slot["type"] != "동선" or not ambiguous_dongseon(slot["keyScene"]):
            continue
        for game in years.get(str(slot["year"]), []):
            if game.get("gameId") in used or not good_game(game):
                continue
            if ambiguous_dongseon(game.get("keyScene", "")) or not base_answer(game.get("keyScene", "")):
                continue
            used.discard(slot["gameId"])
            used.add(game["gameId"])
            for field in ["gameId", "date", "away", "home", "awayScore", "homeScore", "stadium",
                          "awayStarter", "homeStarter", "keyScene", "winPitcher", "losePitcher", "savePitcher"]:
                slot[field] = game.get(field, "")
            changed += 1
            break
    return changed

MASKED_TYPES = ["경기 상황", "유추", "다섯 고개", "인터뷰", "동선"]

def inspect(slots, years):
    issues = {}
    def add(slot, reason):
        issues.setdefault(slot["id"], []).append(reason)
    game_ids = [s["gameId"] for s in slots]
    for slot in slots:
        if not slot["question"]:
            add(slot, "문제 글자 비어 있어")
        if len(slot["choices"]) != 4:
            add(slot, "선지 4개 아니야")
        if len(set(slot["choices"])) != len(slot["choices"]):
            add(slot, "선지 겹쳐")
        if slot["choices"] and slot["choices"][slot["answerIndex"]] != slot["answer"]:
            add(slot, "정답 자리 틀렸어")
        if game_ids.count(slot["gameId"]) > 1:
            add(slot, "경기 겹쳐")
        if len(slot["question"]) > 200:
            add(slot, "문제 글자 너무 길어")
        if len(short_scene(slot["keyScene"])) > 60:
            add(slot, "핵심 장면 너무 길어")
        player = key_player(slot["keyScene"])
        if slot["type"] in MASKED_TYPES and player and player in slot["question"]:
            add(slot, "주인공 이름 안 가려졌어")
        if slot["type"] in MASKED_TYPES:
            for name in re.findall(r"([가-힣]{2,4})[0-9]+호", slot["question"]):
                if name != player:
                    add(slot, "다른 선수 이름 새어 나왔어")
                    break
        if slot["type"] == "동선" and "만루" in slot["keyScene"]:
            add(slot, "동선 정답 애매해")
        if slot["type"] == "동선" and "홈런" in slot["keyScene"] and "루서" in slot["keyScene"]:
            add(slot, "동선 정답 애매해")
        if slot["type"] == "네컷 분리":
            pieces = slot.get("pieces") or []
            if len(pieces) != 4 or len(set(pieces)) != 4 or any(not p for p in pieces):
                add(slot, "네컷 조각 이상해")
        if slot["type"] == "셔플":
            cards = slot.get("cards") or []
            if len(cards) != 10:
                add(slot, "카드 10장 아니야")
            for choice in slot["choices"]:
                if choice != slot["answer"] and can_make(choice, cards):
                    add(slot, "카드로 다른 선지도 만들 수 있어")
                    break
        if slot["type"] in ["비디오 판독", "동선"] and slot["answer"] == short_scene(slot["keyScene"]):
            for choice in slot["choices"]:
                if choice != slot["answer"] and key_player(choice) == player and player:
                    add(slot, "선지 장면 주인공 똑같아")
                    break
    return issues

def load_questions():
    for path in ["questions.json", "Questions.json"]:
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
    return {"daily": [], "gichul": [], "live": {"lotte": [], "lg": []},
            "liveReserve": {"lotte": [], "lg": []}}

def save_questions(slots):
    data = load_questions()
    data["gichul"] = slots
    data.setdefault("daily", [])
    data.setdefault("live", {"lotte": [], "lg": []})
    data.setdefault("liveReserve", {"lotte": [], "lg": []})
    with open("questions.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    if os.path.exists("Questions.json"):
        os.remove("Questions.json")
        print("대문자 Questions.json 지웠어요", flush=True)
    return data

def push_files():
    try:
        subprocess.run(["git", "config", "user.name", "github-actions"], check=True)
        subprocess.run(["git", "config", "user.email", "github-actions@github.com"], check=True)
        subprocess.run(["git", "add", "-A", "questions.json", "candidates.json", "Questions.json"], check=False)
        status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
        print("바뀐 파일", status.stdout.strip() or "없어요", flush=True)
        if not status.stdout.strip():
            print("저장소에 올리기 이미 최신이에요", flush=True)
            return True
        subprocess.run(["git", "commit", "-m", "기출 문제 100개 확정"], check=True)
        subprocess.run(["git", "push"], check=True)
        print("저장소에 올리기 성공이에요", flush=True)
        return True
    except Exception as error:
        print("저장소에 올리기 실패예요", error, flush=True)
        return False

def main():
    with open("materials.json", encoding="utf-8") as f:
        data = json.load(f)
    years = data.get("years") or {}
    slots = pick_slots(years)
    changed = fix_dongseon_slots(slots, years)
    print("동선 경기 바꾼 문제", changed, "개예요", flush=True)
    build_easy(slots, years)
    build_text(slots, years)
    build_hard(slots, years)
    issues = inspect(slots, years)
    print("이상한 문제", len(issues), "개예요", flush=True)
    print("통과 문제", len(slots) - len(issues), "개예요", flush=True)
    if issues:
        print("이상한 문제 있어서 확정 안 해요", flush=True)
        return
    output = {
        "updatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
        "total": len(slots),
        "slots": slots,
    }
    with open("candidates.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=1)
    save_questions(slots)
    print("questions.json 기출 문제", len(slots), "개 넣었어요", flush=True)
    for type_name in TYPES:
        count = sum(1 for s in slots if s["type"] == type_name)
        print(type_name, count, "문제예요", flush=True)
    for year in YEARS:
        count = sum(1 for s in slots if s["year"] == int(year))
        print(year, "년 문제", count, "문제예요", flush=True)
    push_files()
    print("확정 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
