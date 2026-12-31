# KBO 톡톡 재료 은행 문 두드리기 일꾼 4
# 경기 기록을 가져올 수 있는 문 5개를 빠르게 두드려봐요.
# 문마다 성공인지 실패인지, 답 앞부분을 찍어줘요.
# 1분 안에 끝나요. materials.json은 건드리지 않아요.

import json
import os
import re
import time
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"

def knock(name, url, data=None, headers=None):
    print("문", name, "두드려요", flush=True)
    start = time.time()
    try:
        req = urllib.request.Request(url, data=data, headers=headers or {"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=8) as res:
            body = res.read().decode("utf-8", "ignore")
            status = res.status
        took = round(time.time() - start, 1)
        print("문", name, "성공", status, len(body), "글자", took, "초 걸렸어요", flush=True)
        preview = re.sub(r"\s+", " ", body)[:600]
        print("문", name, "앞부분:", preview, flush=True)
    except Exception as e:
        took = round(time.time() - start, 1)
        print("문", name, "실패", type(e).__name__, e, took, "초 걸렸어요", flush=True)

def main():
    knock("1 MyKBO", "https://mykbostats.com/schedule/week_of/2024-04-30")
    kbo_data = urllib.parse.urlencode({
        "leId": "1",
        "srIdList": "0,9",
        "seasonId": "2024",
        "gameMonth": "04",
        "teamId": "",
    }).encode("utf-8")
    knock(
        "2 KBO공식",
        "https://www.koreabaseball.com/ws/Schedule.asmx/GetScheduleList",
        data=kbo_data,
        headers={
            "User-Agent": UA,
            "Referer": "https://www.koreabaseball.com/Schedule/Schedule.aspx",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "X-Requested-With": "XMLHttpRequest",
        },
    )
    knock("3 ESPN", "https://site.api.espn.com/apis/site/v2/sports/baseball/kbo/scoreboard?dates=20240430")
    knock("4 TheSportsDB", "https://www.thesportsdb.com/api/v1/json/3/search_all_leagues.php?c=South%20Korea&s=Baseball")
    knock("5 다음", "https://sports.daum.net/schedule/kbo?date=20240430")
    if not os.path.exists("materials.json"):
        with open("materials.json", "w", encoding="utf-8") as f:
            json.dump({"counts": {}, "years": {}}, f, ensure_ascii=False)
    print("문 두드리기 끝났어요", flush=True)

if __name__ == "__main__":
    main()
