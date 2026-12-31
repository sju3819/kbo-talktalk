# KBO 톡톡 투수 표 안쪽 보기 일꾼 17
# 본문은 성공인데 투수 줄이 안 찍혀요.
# 표 안쪽 글자를 그대로 찍어서 모양을 봐요.

import json
import urllib.parse
import urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Referer": "https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx?gameDate=20220402&gameId=20220402HHOB0&leId=1&section=REVIEW",
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}
URL = "https://www.koreabaseball.com/ws/Schedule.asmx/GetBoxScoreScroll"
PARAMS = {"leId": 1, "srId": 0, "seasonId": 2022, "gameId": "20220402HHOB0"}

def main():
    req = urllib.request.Request(URL, data=urllib.parse.urlencode(PARAMS).encode(), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as res:
        body = res.read().decode("utf-8", "ignore")
    data = json.loads(body)
    if isinstance(data, dict) and "d" in data:
        data = data["d"]
    if isinstance(data, str):
        data = json.loads(data)
    print("본문", len(body), "글자 코드", data.get("code"), "말", data.get("msg"), flush=True)
    print("안쪽 이름표:", list(data.keys()), flush=True)
    tables = data.get("arrPitcher") or []
    print("투수 표", len(tables), "개예요", flush=True)
    if tables:
        first = tables[0]
        print("첫 투수 표 모양:", type(first).__name__, list(first.keys()) if isinstance(first, dict) else len(first), flush=True)
        print("첫 투수 표 글자:", json.dumps(first, ensure_ascii=False)[:900], flush=True)
    etc = data.get("tableEtc") or {}
    print("기록 표 모양:", type(etc).__name__, list(etc.keys()) if isinstance(etc, dict) else len(etc), flush=True)
    print("기록 표 글자:", json.dumps(etc, ensure_ascii=False)[:900], flush=True)
    print("안쪽 보기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
