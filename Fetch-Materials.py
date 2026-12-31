# KBO 톡톡 투수 표 모양 보기 일꾼 11
# 리뷰새것 페이지에 결승타는 있는데 선발 글자가 없어요.
# 투수 표가 어떤 모양인지 찍어서 봐요.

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
    params = {"leId": 1, "srId": 0, "seasonId": 2022, "gameId": "20220402HHOB0"}
    url = BASE + "/Schedule/GameCenter/ReviewNew.aspx?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as res:
        raw = res.read().decode("utf-8", "ignore")
    lines = html_to_lines(raw)
    print("리뷰새것", len(raw), "글자 줄", len(lines), "개예요", flush=True)
    for i, line in enumerate(lines):
        if "투수" in line or "타자" in line or "주요기록" in line:
            print("표 제목", i, "번 줄:", line[:170], flush=True)
    shown = set()
    for i, line in enumerate(lines):
        if "투수" in line:
            for j in range(i, min(i + 18, len(lines))):
                if j not in shown:
                    shown.add(j)
                    print("투수 표", j, "번 줄:", lines[j][:190], flush=True)
    for i, line in enumerate(lines):
        if "결승타" in line:
            for j in range(max(0, i - 2), min(i + 8, len(lines))):
                print("결승타 근처", j, "번 줄:", lines[j][:190], flush=True)
            break
    print("표 모양 보기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
