# KBO 톡톡 안쪽 글 보기 일꾼 13
# 리뷰새것에 표 제목만 있고 선수 이름이 없어요.
# 안쪽 글에 자료가 숨어 있는지 찾아 찍어봐요.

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

def snippets(text, keyword, cap=4):
    out = []
    for match in re.finditer(re.escape(keyword), text, flags=re.I):
        piece = re.sub(r"\s+", " ", text[max(0, match.start() - 110):match.start() + 210]).strip()
        if piece not in out:
            out.append(piece)
        if len(out) >= cap:
            break
    return out

def main():
    main_page = fetch(BASE + "/Schedule/GameCenter/Main.aspx?gameDate=20220402&gameId=20220402HHOB0&leId=1&section=REVIEW")
    doors = sorted(set(re.findall(r"[\'\"](/Schedule/GameCenter/[^\'\"]+\.aspx)[\'\"]", main_page)))
    print("문 주소 목록:", " , ".join(doors), flush=True)
    raw = fetch(BASE + "/Schedule/GameCenter/ReviewNew.aspx?" + urllib.parse.urlencode(PARAMS))
    print("리뷰새것", len(raw), "글자예요", flush=True)
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", raw, flags=re.S | re.I)
    print("안쪽 글", len(scripts), "개 길이", [len(s) for s in scripts], "예요", flush=True)
    urls = sorted(set(re.findall(r"[\'\"]([^\'\"]*(?:\.aspx|\.asmx)[^\'\"]*)[\'\"]", raw)))
    for url in urls:
        print("안쪽 문 주소:", url, flush=True)
    for keyword in ["결승타", "등판", "ajax", "선발", "주요기록"]:
        for piece in snippets(raw, keyword):
            print("조각", keyword, ":", piece[:320], flush=True)
    print("안쪽 글 보기 끝났어요 위에서부터 사진 보내주세요", flush=True)

if __name__ == "__main__":
    main()
