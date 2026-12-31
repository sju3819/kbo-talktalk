# KBO 톡톡 상세 문 찾기 일꾼 8
# 상세 페이지 안에 선발투수가 없어서 진짜 자료 문을 찾아요.
# 페이지가 쓰는 자바스크립트 파일을 열어서 자료 문 주소를 찾아 찍어요.
# 후보 문도 같이 두드려봐요.

import html
import json
import re
import urllib.parse
import urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Referer": "https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx",
}
BASE = "https://www.koreabaseball.com"
GAME_ID = "20220402HHOB0"
GAME_DATE = "20220402"

def fetch(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={**HEADERS, **(headers or {})})
    with urllib.request.urlopen(req, timeout=15) as res:
        return res.read().decode("utf-8", "ignore")

def to_lines(raw):
    raw = re.sub(r"<script.*?</script>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<style.*?</style>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"</t[dh]>", " | ", raw, flags=re.I)
    raw = re.sub(r"</tr>", "\n", raw, flags=re.I)
    raw = re.sub(r"<br[^>]*>", "\n", raw, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return [re.sub(r"\s+", " ", x).strip(" |") for x in text.split("\n") if x.strip(" |")]

def main():
    review_url = BASE + "/Schedule/GameCenter/Review.aspx?gameDate=" + GAME_DATE + "&gameId=" + GAME_ID + "&leId=1"
    try:
        review = fetch(review_url)
        print("리뷰 페이지", len(review), "글자예요", flush=True)
        for line in to_lines(review)[:25]:
            print("리뷰 줄:", line[:150], flush=True)
    except Exception as e:
        print("리뷰 페이지 실패", type(e).__name__, e, flush=True)
    main_url = BASE + "/Schedule/GameCenter/Main.aspx?gameDate=" + GAME_DATE + "&gameId=" + GAME_ID + "&leId=1&section=REVIEW"
    main_page = fetch(main_url)
    print("메인 페이지", len(main_page), "글자예요", flush=True)
    inline = sorted(set(re.findall(r"[\'\"]([^\'\"]*\.asmx[^\'\"]*)[\'\"]", main_page)))
    for url in inline:
        print("메인에서 찾은 문:", url, flush=True)
    scripts = re.findall(r"<script[^>]+src=[\'\"]([^\'\"]+)[\'\"]", main_page, flags=re.I)
    scripts = [urllib.parse.urljoin(main_url, s) for s in scripts]
    print("자바스크립트 파일", len(scripts), "개예요", flush=True)
    for src in scripts:
        print("파일:", src, flush=True)
    scripts.sort(key=lambda s: (0 if ("gamecenter" in s.lower() or "schedule" in s.lower()) else 1))
    found = set()
    for src in scripts[:10]:
        try:
            js = fetch(src)
        except Exception as e:
            print("파일 실패", src, type(e).__name__, flush=True)
            continue
        hits = set(re.findall(r"[^\'\"\s]*\.asmx/\w+", js))
        hits |= set(re.findall(r"url\s*:\s*[\'\"]([^\'\"]+)[\'\"]", js))
        for hit in sorted(hits):
            if hit not in found:
                found.add(hit)
                print("찾은 문:", hit, "파일:", src.split("/")[-1], flush=True)
    print("찾은 문 다 해서", len(found), "개예요", flush=True)
    candidates = [
        "GetGameScore", "GetGameRecord", "GetGameInfo", "GetReview",
        "GetBoxScore", "GetLineUp", "GetGameLineUp", "GetPreview",
    ]
    payload = json.dumps({"leId": 1, "srId": 0, "seasonId": 2022, "gameId": GAME_ID, "gameDate": GAME_DATE}).encode()
    for name in candidates:
        url = BASE + "/ws/Schedule.asmx/" + name
        try:
            body = fetch(url, data=payload, headers={"Content-Type": "application/json; charset=utf-8"})
            print("후보", name, "성공", len(body), "글자 선발포함", "선발" in body, "결승타포함", "결승타" in body, flush=True)
            print("후보", name, "보기:", body[:250].replace("\n", " "), flush=True)
        except Exception as e:
            print("후보", name, "실패", type(e).__name__, e, flush=True)
    print("문 찾기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
