# KBO 톡톡 기출 문제 후보 인터뷰 판독 동선 재료 찾기 일꾼 4
# KBO 경기 자료 안에 인터뷰, 판독, 수훈 글자가 숨어 있는지 찾아요.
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


BOX_URL = "https://www.koreabaseball.com/ws/Schedule.asmx/GetBoxScoreScroll"
SR_IDS = [0, 7, 3, 4, 5, 6, 9, 1, 2, 8, 10]
KEYWORDS = ["인터뷰", "판독", "수훈", "MVP", "소감", "동선"]

def headers_for(slot):
    date = slot["gameId"][:8]
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
        "Referer": "https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx?gameDate=" + date + "&gameId=" + slot["gameId"] + "&leId=1&section=REVIEW",
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    }

def unwrap(body):
    data = json.loads(body)
    if isinstance(data, dict) and "d" in data:
        data = data["d"]
    if isinstance(data, str):
        data = json.loads(data)
    return data

def fetch_boxscore(slot):
    for sr_id in SR_IDS:
        try:
            params = {"leId": 1, "srId": sr_id, "seasonId": slot["year"], "gameId": slot["gameId"]}
            req = urllib.request.Request(BOX_URL, data=urllib.parse.urlencode(params).encode(), headers=headers_for(slot))
            with urllib.request.urlopen(req, timeout=15) as res:
                body = res.read().decode("utf-8", "ignore")
            data = unwrap(body)
            if isinstance(data, dict) and str(data.get("code")) == "100":
                return sr_id, data
        except Exception:
            pass
    return None, None

def find_keyword_texts(obj, path=""):
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            found += find_keyword_texts(value, path + "/" + str(key))
    elif isinstance(obj, list):
        for index, value in enumerate(obj[:20]):
            found += find_keyword_texts(value, path + "/" + str(index))
    elif isinstance(obj, str):
        for keyword in KEYWORDS:
            if keyword in obj and len(obj) < 500:
                found.append((path, obj[:200]))
                break
    return found

def fetch_review_contexts(slot):
    date = slot["gameId"][:8]
    url = ("https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx?gameDate=" + date +
           "&gameId=" + slot["gameId"] + "&leId=1&section=REVIEW")
    req = urllib.request.Request(url, headers=headers_for(slot))
    with urllib.request.urlopen(req, timeout=15) as res:
        html = res.read().decode("utf-8", "ignore")
    contexts = []
    for keyword in KEYWORDS:
        start = 0
        count = 0
        while count < 2:
            index = html.find(keyword, start)
            if index < 0:
                break
            piece = html[max(0, index - 80):index + 120]
            piece = re.sub(r"<[^>]+>", " ", piece)
            piece = re.sub(r"\s+", " ", piece).strip()
            contexts.append(keyword + ": " + piece[:200])
            start = index + len(keyword)
            count += 1
    return len(html), contexts

def main():
    with open("materials.json", encoding="utf-8") as f:
        data = json.load(f)
    years = data.get("years") or {}
    slots = pick_slots(years)
    print("전체 자리", len(slots), "개예요", flush=True)
    for type_name in ["인터뷰", "비디오 판독", "동선"]:
        slot = next(s for s in slots if s["type"] == type_name)
        print("보기 경기", slot["id"], slot["date"], slot["away"], "vs", slot["home"], slot["gameId"], flush=True)
        sr_id, box = fetch_boxscore(slot)
        if box is None:
            print("박스스코어 못 열었어요", flush=True)
        else:
            print("박스스코어 srId", sr_id, "자료 이름", list(box.keys()), flush=True)
            found = find_keyword_texts(box)
            print("박스스코어에서 찾은 글자", len(found), "개예요", flush=True)
            for path, text in found[:10]:
                print("찾은 글자", path, text, flush=True)
        try:
            size, contexts = fetch_review_contexts(slot)
            print("리뷰 페이지", size, "글자 찾은 글자", len(contexts), "개예요", flush=True)
            for context in contexts[:10]:
                print("리뷰 찾은 글자", context, flush=True)
        except Exception as e:
            print("리뷰 페이지 실패", type(e).__name__, e, flush=True)
    print("재료 찾기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
