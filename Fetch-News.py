# KBO 톡톡 뉴스 일꾼
# 5분마다 실행돼서 야구 뉴스를 모아 news.json 파일에 저장해.
import json
import re
import html
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

KST = timezone(timedelta(hours=9))

FEEDS = [
    ("연합뉴스", "https://www.yna.co.kr/rss/sports.xml"),
    ("구글뉴스", "https://news.google.com/rss/search?q=KBO%20%EC%95%BC%EA%B5%AC&hl=ko&gl=KR&ceid=KR:ko"),
    ("구글뉴스", "https://news.google.com/rss/search?q=%ED%94%84%EB%A1%9C%EC%95%BC%EA%B5%AC&hl=ko&gl=KR&ceid=KR:ko"),
]

BASEBALL_WORDS = ["KBO", "프로야구", "야구", "LG", "KT", "SSG", "NC", "두산", "KIA",
                  "롯데", "삼성", "한화", "키움", "트윈스", "위즈", "랜더스", "다이노스",
                  "베어스", "타이거즈", "자이언츠", "라이온즈", "이글스", "히어로즈"]

# 위에 있는 카테고리부터 먼저 검사해. 순서가 중요해.
RULES = [
    ("부상·복귀", ["부상", "복귀", "재활", "수술", "통증", "염좌", "골절", "인대", "말소"]),
    ("이적·FA·트레이드", ["FA", "트레이드", "이적", "영입", "방출", "웨이버", "보류선수", "자유계약"]),
    ("응원·팬·구장", ["팬", "응원", "구장", "관중", "매진", "티켓", "치어리더", "홈구장"]),
    ("룰·역사·레전드", ["룰", "규칙", "역사", "레전드", "명예의전당", "피치클록", "ABS", "비디오판독"]),
    ("순위·기록", ["순위", "1위", "기록", "최다", "통산", "달성", "신기록", "타율", "평균자책", "승률", "게임차"]),
    ("경기 결과", ["승리", "패배", "홈런", "완봉", "완투", "끝내기", "연승", "연패", "대승", "역전", "무승부", "선발승", "세이브", "홀드"]),
    ("구단 소식", ["구단", "감독", "코치", "단장", "프런트", "스프링캠프", "훈련", "전지훈련", "계약"]),
]

CATEGORIES = ["경기 결과", "순위·기록", "선수 소식", "이적·FA·트레이드",
              "부상·복귀", "구단 소식", "응원·팬·구장", "룰·역사·레전드"]


def clean(text):
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def classify(title, summary):
    blob = title + " " + summary
    for cat, words in RULES:
        if any(w in blob for w in words):
            return cat
    return "선수 소식"


def fetch(source, url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as res:
        root = ET.fromstring(res.read())
    items = []
    for item in root.iter("item"):
        title = clean(item.findtext("title"))
        link = clean(item.findtext("link"))
        summary = clean(item.findtext("description"))
        pub = item.findtext("pubDate") or ""
        try:
            when = parsedate_to_datetime(pub).astimezone(KST)
        except Exception:
            continue
        if not title or not link:
            continue
        blob = title + " " + summary
        if not any(w in blob for w in BASEBALL_WORDS):
            continue
        # 구글뉴스 제목 뒤에 붙는 " - 언론사" 떼어내기
        src = source
        m = re.search(r"\s-\s([^-]+)$", title)
        if source == "구글뉴스" and m:
            src = m.group(1).strip()
            title = title[:m.start()].strip()
        if len(summary) > 120:
            summary = summary[:120].rstrip() + "..."
        items.append({
            "title": title,
            "summary": summary,
            "link": link,
            "date": when.strftime("%Y년 %m월 %d일 %H:%M"),
            "source": src,
            "_when": when,
        })
    return items


def main():
    now = datetime.now(KST)
    seen = set()
    buckets = {c: [] for c in CATEGORIES}
    for source, url in FEEDS:
        try:
            items = fetch(source, url)
        except Exception as e:
            print("가져오기 실패:", source, e)
            continue
        for it in items:
            key = re.sub(r"[^0-9A-Za-z가-힣]", "", it["title"])[:40]
            if key in seen:
                continue
            if now - it["_when"] > timedelta(days=7):
                continue
            seen.add(key)
            buckets[classify(it["title"], it["summary"])].append(it)
    for cat in CATEGORIES:
        buckets[cat].sort(key=lambda x: x["_when"], reverse=True)
        buckets[cat] = [{k: v for k, v in it.items() if k != "_when"}
                        for it in buckets[cat][:5]]
    out = {"updatedAt": now.strftime("%Y-%m-%d %H:%M"), "categories": buckets}
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("저장 완료:", {c: len(v) for c, v in buckets.items()})


if __name__ == "__main__":
    main()
