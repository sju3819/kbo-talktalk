# KBO 톡톡 상세 문 찾기 일꾼 9
# 메인에서 찾은 문 GetKboGameList부터 두드려봐요.
# 페이지 안쪽 글에서 Review랑 ajax 조각도 찾아 찍어요.
# 쿠키 들고 후보 문도 다시 두드려봐요.

import html
import http.cookiejar
import json
import re
import urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Referer": "https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx?gameDate=20220402&gameId=20220402HHOB0&leId=1&section=REVIEW",
}
BASE = "https://www.koreabaseball.com"
GAME_ID = "20220402HHOB0"
GAME_DATE = "20220402"
JAR = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(JAR))

def fetch(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={**HEADERS, **(headers or {})})
    with OPENER.open(req, timeout=15) as res:
        return res.read().decode("utf-8", "ignore")

def post_json(url, payload):
    return fetch(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json; charset=utf-8"})

def snippets(text, keywords, cap):
    seen = set()
    out = []
    for keyword in keywords:
        for match in re.finditer(re.escape(keyword), text, flags=re.I):
            piece = re.sub(r"\s+", " ", text[max(0, match.start() - 90):match.start() + 160]).strip()
            if piece not in seen:
                seen.add(piece)
                out.append(piece)
            if len(out) >= cap:
                return out
    return out

def main():
    main_url = BASE + "/Schedule/GameCenter/Main.aspx?gameDate=" + GAME_DATE + "&gameId=" + GAME_ID + "&leId=1&section=REVIEW"
    main_page = fetch(main_url)
    print("메인 페이지", len(main_page), "글자 쿠키", len(JAR), "개예요", flush=True)
    for piece in snippets(main_page, ["Review.aspx", "AjaxHtml", "section=REVIEW", "data-url"], 12):
        print("메인 조각:", piece[:240], flush=True)
    scripts = re.findall(r"<script[^>]+src=[\'\"]([^\'\"]+)[\'\"]", main_page, flags=re.I)
    for src in scripts:
        if "AjaxHtml" in src or "GameList" in src:
            try:
                js = fetch(src)
                print("파일", src.split("/")[-1].split("?")[0], len(js), "글자예요", flush=True)
                for piece in snippets(js, ["ajax", "url"], 5):
                    print("파일 조각:", piece[:240], flush=True)
            except Exception as e:
                print("파일 실패", src, type(e).__name__, e, flush=True)
    payloads = [
        {},
        {"gameDate": GAME_DATE},
        {"leId": 1, "gameDate": GAME_DATE},
        {"date": GAME_DATE},
    ]
    for payload in payloads:
        try:
            body = post_json(BASE + "/ws/Main.asmx/GetKboGameList", payload)
            print("GetKboGameList", payload, "성공", len(body), "글자 선발포함", "선발" in body, flush=True)
            print("GetKboGameList 보기:", body[:400].replace("\n", " "), flush=True)
        except Exception as e:
            print("GetKboGameList", payload, "실패", type(e).__name__, e, flush=True)
    try:
        body = post_json(BASE + "/ws/Schedule.asmx/GetScheduleList", {"leId": 1, "srIdList": "0,9", "seasonId": 2022, "gameMonth": "04", "teamId": ""})
        print("GetScheduleList 대조 성공", len(body), "글자예요", flush=True)
    except Exception as e:
        print("GetScheduleList 대조 실패", type(e).__name__, e, flush=True)
    payload = {"leId": 1, "srId": 0, "seasonId": 2022, "gameId": GAME_ID, "gameDate": GAME_DATE}
    for name in ["GetGameScore", "GetGameRecord", "GetBoxScore", "GetReview"]:
        try:
            body = post_json(BASE + "/ws/Schedule.asmx/" + name, payload)
            print("후보", name, "성공", len(body), "글자 선발포함", "선발" in body, "결승타포함", "결승타" in body, flush=True)
            print("후보", name, "보기:", body[:300].replace("\n", " "), flush=True)
        except Exception as e:
            print("후보", name, "실패", type(e).__name__, e, flush=True)
    print("문 찾기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
