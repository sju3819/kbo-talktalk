# KBO 톡톡 박스스코어 문 두드리기 일꾼 14
# 진짜 문은 /ws/Schedule.asmx/GetBoxScoreScroll이에요.
# 보내는 방법 3가지로 두드려보고 어떤 방법이 읽히는지 봐요.

import json
import urllib.parse
import urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Referer": "https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx?gameDate=20220402&gameId=20220402HHOB0&leId=1&section=REVIEW",
    "X-Requested-With": "XMLHttpRequest",
}
URL = "https://www.koreabaseball.com/ws/Schedule.asmx/GetBoxScoreScroll"
PARAMS = {"leId": 1, "srId": 0, "seasonId": 2022, "gameId": "20220402HHOB0"}

def try_way(name, data, headers):
    try:
        req = urllib.request.Request(URL, data=data, headers={**HEADERS, **headers})
        with urllib.request.urlopen(req, timeout=15) as res:
            body = res.read().decode("utf-8", "ignore")
        print("방식", name, "성공", len(body), "글자 선발포함", "선발" in body, "결승타포함", "결승타" in body, flush=True)
        print("방식", name, "보기:", body[:700].replace("\n", " "), flush=True)
        try:
            parsed = json.loads(body)
            inner = parsed.get("d", parsed)
            if isinstance(inner, str):
                inner = json.loads(inner)
            print("방식", name, "안쪽 모양:", type(inner).__name__, list(inner.keys()) if isinstance(inner, dict) else len(inner), flush=True)
        except Exception as e:
            print("방식", name, "안쪽 읽기 실패", type(e).__name__, flush=True)
    except Exception as e:
        print("방식", name, "실패", type(e).__name__, e, flush=True)

def main():
    try_way("폼 보내기", urllib.parse.urlencode(PARAMS).encode(),
            {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"})
    try_way("제이슨 보내기", json.dumps(PARAMS).encode(),
            {"Content-Type": "application/json; charset=utf-8"})
    try_way("글자 제이슨 보내기", json.dumps({k: str(v) for k, v in PARAMS.items()}).encode(),
            {"Content-Type": "application/json; charset=utf-8"})
    print("문 두드리기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
