# KBO 톡톡 리뷰 줄 다 보기 일꾼 12
# 리뷰새것에 타자 표만 있고 투수 표가 없어요.
# 줄을 다 찍어보고, 문 주소 목록도 다 찍어봐요.

import html
import re
import urllib.parse
import urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Referer": "https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx",
    "X-Requested-With": "XMLHttpRequest",
}
BASE = "https://www.koreabaseball.com"
PARAMS = {"leId": 1, "srId": 0, "seasonId": 2022, "gameId": "20220402HHOB0"}

def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as res:
        return res.read().decode("utf-8", "ignore")

def html_to_lines(raw):
    raw = re.sub(r"<script.*?</script>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<style.*?</style>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"</t[dh]>", " | ", raw, flags=re.I)
    raw = re.sub(r"</tr>", "\n", raw, flags=re.I)
    raw = re.sub(r"<br[^>]*>", "\n", raw, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip(" |")
        if line:
            lines.append(line)
    return lines

def main():
    main_page = fetch(BASE + "/Schedule/GameCenter/Main.aspx?gameDate=20220402&gameId=20220402HHOB0&leId=1&section=REVIEW")
    doors = sorted(set(re.findall(r"[\'\"](/Schedule/GameCenter/[^\'\"]+\.aspx)[\'\"]", main_page)))
    print("문 주소", len(doors), "개예요", flush=True)
    for door in doors:
        print("문 주소:", door, flush=True)
    for name, path in [("새것", "/Schedule/GameCenter/ReviewNew.aspx"), ("리뷰", "/Schedule/GameCenter/Review.aspx")]:
        raw = fetch(BASE + path + "?" + urllib.parse.urlencode(PARAMS))
        lines = html_to_lines(raw)
        print(name, len(raw), "글자 줄", len(lines), "개예요", flush=True)
        for i, line in enumerate(lines):
            print(name, "줄", i, "번:", line[:190], flush=True)
    print("줄 다 보기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
