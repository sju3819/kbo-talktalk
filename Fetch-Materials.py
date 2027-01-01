import html
import json
import os
import random
import re
import subprocess
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

# 1단계 100문제까지: 경기 상황, 다섯 고개까지 출처 채우기, 올리기 고치기
# 셔플은 확인해 둔 기사 2개씩 넣어.
# 네컷은 KBO 공식 기록 링크 1개랑, 날짜/두 팀/점수를 확인한 기사 1개를 찾아서 넣어.
# 확인 안 되면 빈칸으로 두고 실패라고 찍어. 지어내지 않아.

SOURCES = {
    "셔플-2022-1": {
        "source1Name": "연합뉴스",
        "source1Url": "https://cb.yna.co.kr/gate/big5/m-cn.yna.co.kr/view/AKR20220517174800007",
        "source2Name": "OSEN",
        "source2Url": "http://www.osen.co.kr/article/G1111845262",
    },
    "셔플-2022-2": {
        "source1Name": "OSEN",
        "source1Url": "http://www.osen.co.kr/article/G1111842566",
        "source2Name": "스포츠조선",
        "source2Url": "https://www.sportschosun.com/baseball/2022-05-14/202205150100116000007894",
    },
    "셔플-2023-1": {
        "source1Name": "MK스포츠",
        "source1Url": "https://m.mksports.co.kr/amp/10766085",
        "source2Name": "스포키",
        "source2Url": "https://sporki.com/kbaseball/news/604153",
    },
    "셔플-2023-2": {
        "source1Name": "연합뉴스",
        "source1Url": "https://www.yna.co.kr/amp/view/AKR20231002034200007",
        "source2Name": "OSEN",
        "source2Url": "https://www.osen.co.kr/article/G1112195046",
    },
    "셔플-2024-1": {
        "source1Name": "OSEN",
        "source1Url": "http://www.osen.co.kr/article/G1112419757",
        "source2Name": "스포티비뉴스",
        "source2Url": "https://www.spotvnews.co.kr/news/articleView.html?idxno=704644",
    },
    "셔플-2024-2": {
        "source1Name": "OSEN",
        "source1Url": "http://www.osen.co.kr/article/G1112356545",
        "source2Name": "네이트스포츠",
        "source2Url": "https://sports.news.nate.com/view/20240613n38757?isq=8588&mid=s0101",
    },
    "셔플-2025-1": {
        "source1Name": "일간스포츠",
        "source1Url": "https://isplus.com/article/view/isp202504080405",
        "source2Name": "스포티비뉴스",
        "source2Url": "https://www.spotvnews.co.kr/news/articleView.html?idxno=740238",
    },
    "셔플-2025-2": {
        "source1Name": "연합뉴스",
        "source1Url": "https://www.yna.co.kr/view/AKR20250815057200007?input=feed_secretk",
        "source2Name": "OSEN",
        "source2Url": "http://www.osen.co.kr/article/G1112635961",
    },
    "셔플-2026-1": {
        "source1Name": "뉴스핌",
        "source1Url": "https://global.newspim.com/news/view/20260804001462",
        "source2Name": "스타뉴스",
        "source2Url": "https://www.starnewskorea.com/en/sports/2026/08/04/2026080414590324286",
    },
    "셔플-2026-2": {
        "source1Name": "뉴센",
        "source1Url": "https://m.newsen.com/news_view.php?uid=202605082136281031",
        "source2Name": "스타뉴스",
        "source2Url": "https://www.starnewskorea.com/en/sports/2026/05/10/2026050815492516087",
    },
}

FIELDS = ["source1Name", "source1Url", "source2Name", "source2Url"]
TARGET_TYPES = ["셔플", "네컷 분리", "인터뷰", "비디오 판독", "유추", "소거", "A3B1", "동선", "경기 상황", "다섯 고개"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
LABELS = ["끝내기", "결승타", "홈런", "3루타", "2루타", "도루", "실책", "병살타", "주루사", "폭투", "포일", "승리투수"]


def fetch(url, headers=None, limit=400000):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=15) as res:
        final_url = res.geturl()
        body = res.read(limit)
    return final_url, body.decode("utf-8", errors="ignore")


def strip_tags(text):
    text = re.sub(r"<script.*?</script>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text))


def date_parts(q):
    nums = re.findall(r"\d+", str(q.get("date", "")))
    if len(nums) >= 3:
        return int(nums[0]), int(nums[1]), int(nums[2])
    gid = str(q.get("gameId", ""))
    if len(gid) >= 8 and gid[:8].isdigit():
        return int(gid[:4]), int(gid[4:6]), int(gid[6:8])
    return int(q.get("year") or 0), 0, 0


def key_player(q):
    scene = str(q.get("keyScene", "")).split(",")[0].strip()
    for label in LABELS:
        if scene.startswith(label):
            scene = scene[len(label):].strip()
    if not scene:
        return ""
    token = scene.split()[0].split("(")[0]
    return re.sub(r"[0-9]+(호)?$", "", token)


def score_variants(q):
    a, h = q.get("awayScore"), q.get("homeScore")
    if a is None or h is None:
        return []
    return [f"{a}-{h}", f"{h}-{a}", f"{a} - {h}", f"{h} - {a}",
            f"{a}대{h}", f"{h}대{a}", f"{a} 대 {h}", f"{h} 대 {a}",
            f"{a}대 {h}", f"{h}대 {a}", f"{a}:{h}", f"{h}:{a}"]


def article_ok(q, title, body_text, mode="game"):
    away, home = str(q.get("away", "")), str(q.get("home", ""))
    player = key_player(q)
    text = title + " " + body_text
    if mode == "interview":
        if not player or player not in text:
            return False
        if not any(w in text for w in ["인터뷰", "말했다", "밝혔다", "소감", "수훈선수"]):
            return False
        return away in text or home in text
    if mode == "video":
        if away not in text or home not in text:
            return False
        return any(w in text for w in ["비디오 판독", "비디오판독", "판독"])
    if not away or not home:
        return False
    if away not in text or home not in text:
        return False
    if any(v in text for v in score_variants(q)):
        return True
    extra = [q.get("stadium", ""), q.get("awayStarter", ""), q.get("homeStarter", ""), player]
    return any(e and str(e) in body_text for e in extra)


def google_news_items(query):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": query, "hl": "ko", "gl": "KR", "ceid": "KR:ko"})
    time.sleep(3)
    try:
        _, xml_text = fetch(url)
    except Exception as error:
        if "429" in str(error):
            print("검색이 막혔어 30초 쉬고 다시 찾아", flush=True)
            time.sleep(30)
            _, xml_text = fetch(url)
        else:
            raise
    root = ET.fromstring(xml_text)
    items = []
    for item in root.iter("item"):
        title = item.findtext("title", "")
        link = item.findtext("link", "")
        source_el = item.find("source")
        source = source_el.text if source_el is not None and source_el.text else ""
        pub = item.findtext("pubDate", "")
        items.append({"title": title, "link": link, "source": source, "pubDate": pub})
    return items


def pub_near_game(q, pub):
    try:
        y, m, d = date_parts(q)
        game_day = datetime(y, m, d).date()
        pub_day = parsedate_to_datetime(pub).date()
        return abs((pub_day - game_day).days) <= 2
    except Exception:
        return False


def site_name(raw, domain):
    m = re.search(r'property="og:site_name"[^>]*content="([^"]+)"', raw)
    if not m:
        m = re.search(r'content="([^"]+)"[^>]*property="og:site_name"', raw)
    if m:
        return html.unescape(m.group(1)).strip()
    return domain


def find_articles(q, need=2, mode="game"):
    y, m, d = date_parts(q)
    away, home = q.get("away", ""), q.get("home", "")
    a, h = q.get("awayScore"), q.get("homeScore")
    player = key_player(q)
    winner = away if (a or 0) > (h or 0) else home
    loser = home if winner == away else away
    if mode == "interview":
        queries = [
            f"{player} 인터뷰 {y}년 {m}월 {d}일",
            f"{player} 수훈선수 인터뷰 {away} {home}",
            f"{player} 경기 후 인터뷰 {m}월 {d}일 {away} {home}",
            f"{away} {home} {player} 말했다 {y}년 {m}월 {d}일",
            f"{player} 소감 {away} {home} {m}월 {d}일",
            f"{player} 인터뷰 {away}",
            f"{player} 인터뷰 {home}",
            f"{player} 수훈선수 {y}년 {m}월",
            f"{player} 경기 후 소감 {y}년",
        ]
    elif mode == "video":
        queries = [
            f"{away} {home} 비디오 판독 {y}년 {m}월 {d}일",
            f"{player} 비디오 판독 {away} {home}" if player else "",
            f"{away} {home} 판독 번복 {m}월 {d}일",
            f"{away} {home} 판독 유지 {m}월 {d}일",
            f"{away} {home} 비디오판독 {y}.{m}.{d}",
        ]
    else:
        queries = [
            f"{away} {home} {a}대{h} {y}년 {m}월 {d}일 야구",
            f"{player} {away} {home} {y}년 {m}월 {d}일" if player else "",
            f"{winner} {loser} 승리 {y}년 {m}월 {d}일 {player}",
            f"{away} {home} {q.get('stadium','')} {y}.{m}.{d} 경기 결과",
            f"{away} {home} {y}년 {m}월 {d}일 경기 결과",
            f"{q.get('awayStarter','')} {q.get('homeStarter','')} {away} {home} {m}월 {d}일",
            f"{home} {away} {m}월 {d}일 {q.get('stadium','')} 승리",
        ]
    found = []
    seen = set()

    def try_link(link, title, source, pub):
        if len(found) >= need or link in seen:
            return
        seen.add(link)
        try:
            final_url, raw = fetch(link)
        except Exception:
            return
        domain = urllib.parse.urlparse(final_url).netloc
        if "google." in domain or "youtube." in domain:
            return
        if any(domain == urllib.parse.urlparse(u).netloc for _, u in found):
            return
        body_text = strip_tags(raw)
        title_ok = (away in title and home in title
                    and any(v in title for v in score_variants(q))
                    and pub_near_game(q, pub))
        if article_ok(q, title, body_text, mode) or (mode == "game" and title_ok):
            name = source or site_name(raw, domain)
            if any(name == n for n, _ in found):
                return
            found.append((name, final_url))

    for query in [x for x in queries if x.strip()]:
        if len(found) >= need:
            break
        try:
            items = google_news_items(query)
        except Exception as error:
            print("검색 실패야", query, error, flush=True)
            continue
        for item in items[:8]:
            try_link(item["link"], item["title"], item["source"], item["pubDate"])

    if len(found) < need:
        for query in [x for x in queries if x.strip()]:
            if len(found) >= need:
                break
            try:
                url = "https://search.naver.com/search.naver?" + urllib.parse.urlencode(
                    {"where": "news", "query": query})
                _, raw = fetch(url)
            except Exception as error:
                print("네이버 검색 실패야", query, error, flush=True)
                continue
            links = re.findall(r'href="(https://n\.news\.naver\.com[^"]+)"', raw)
            links += re.findall(r'href="(https?://(?:www\.)?(?:osen|spotvnews|mksports|sportschosun|isplus|starnewskorea|newsen|yna|news1|mydaily|xsportsnews|sportsseoul|sportalkorea|footballist|interfootball)[^"]+)"', raw)
            for link in links[:10]:
                try_link(html.unescape(link), "", "", "")
    if len(found) < need:
        for query in [x for x in queries if x.strip()]:
            if len(found) >= need:
                break
            try:
                url = "https://www.bing.com/search?" + urllib.parse.urlencode({"q": query})
                _, raw = fetch(url)
            except Exception as error:
                print("빙 검색 실패야", query, error, flush=True)
                continue
            links = re.findall(r'href="(https?://[^"]+)"', raw)
            for link in links[:30]:
                link = html.unescape(link)
                domain = urllib.parse.urlparse(link).netloc
                if any(s in domain for s in ["bing.", "microsoft.", "google.", "youtube.", "naver.com"]):
                    continue
                try_link(link, "", "", "")
    return found


def kbo_link(q):
    gid = str(q.get("gameId", ""))
    y, m, d = date_parts(q)
    if not gid or not y:
        return ""
    date = f"{y:04d}{m:02d}{d:02d}"
    url = ("https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx"
           f"?gameDate={date}&gameId={gid}&leId=1&section=REVIEW")
    try:
        final_url, _ = fetch(url, headers={"Referer": "https://www.koreabaseball.com/"}, limit=50000)
        return final_url
    except Exception as error:
        print("KBO 링크 확인 실패야", q.get("id"), error, flush=True)
        return ""


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


with open("questions.json", encoding="utf-8") as f:
    data = json.load(f)

gichul = data.get("gichul", [])
targets = [q for q in gichul if q.get("type") in TARGET_TYPES]
print("100문제까지 대상", len(targets), "개야", flush=True)

for q in gichul:
    for field in FIELDS:
        if field not in q or q[field] is None:
            q[field] = ""

for type_name in TARGET_TYPES:
    type_qs = sorted([q for q in gichul if q.get("type") == type_name], key=lambda q: q.get("id", ""))
    star_list = [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    random.Random(20270101 + sum(ord(c) for c in type_name)).shuffle(star_list)
    for q, star in zip(type_qs, star_list):
        q["stars"] = star
        print(q.get("id"), "별", star, "개야", flush=True)

shuffle_qs = sorted([q for q in gichul if q.get("type") == "셔플"], key=lambda q: q.get("id", ""))
kind_list = ["순서", "순서", "순서", "카드", "카드", "카드", "카드", "단어", "단어", "단어"]
random.Random(20270102).shuffle(kind_list)
for q, kind in zip(shuffle_qs, kind_list):
    q["shuffleKind"] = kind
    print(q.get("id"), kind, "셔플이야", flush=True)

failed = []
for q in targets:
    qid = q.get("id", "")
    if qid in SOURCES:
        q.update(SOURCES[qid])
        print(qid, "출처 넣었어", flush=True)
        continue
    if all(q.get(field) for field in FIELDS):
        print(qid, "출처 이미 있어 건너뛰어", flush=True)
        continue
    if q.get("type") in ["네컷 분리", "인터뷰", "비디오 판독", "유추", "소거", "A3B1", "동선", "경기 상황", "다섯 고개"]:
        mode = {"네컷 분리": "game", "인터뷰": "interview", "비디오 판독": "video", "유추": "game", "소거": "game", "A3B1": "game", "동선": "game", "경기 상황": "game", "다섯 고개": "game"}[q.get("type")]
        print(qid, q.get("date"), q.get("away"), "대", q.get("home"), "기사 찾는 중이야", flush=True)
        link1 = kbo_link(q)
        articles = find_articles(q, need=1 if link1 else 2, mode=mode)
        if link1:
            q["source1Name"] = "KBO 공식 기록"
            q["source1Url"] = link1
            if articles:
                q["source2Name"], q["source2Url"] = articles[0]
        elif len(articles) >= 2:
            q["source1Name"], q["source1Url"] = articles[0]
            q["source2Name"], q["source2Url"] = articles[1]
        elif len(articles) == 1:
            q["source1Name"], q["source1Url"] = articles[0]
        if all(q.get(field) for field in FIELDS):
            print(qid, "출처 넣었어", q["source1Name"], q["source2Name"], flush=True)
        else:
            failed.append(qid)
            print(qid, "출처 못 찾았어 빈칸으로 뒀어", flush=True)

NAME_FIX = {
    "www.osen.co.kr": "OSEN", "osen.co.kr": "OSEN",
    "www.spotvnews.co.kr": "스포티비뉴스", "spotvnews.co.kr": "스포티비뉴스",
    "www.sportschosun.com": "스포츠조선", "sportschosun.com": "스포츠조선",
    "www.starnewskorea.com": "스타뉴스", "starnewskorea.com": "스타뉴스",
    "m.mksports.co.kr": "MK스포츠", "www.mksports.co.kr": "MK스포츠",
    "isplus.com": "일간스포츠", "www.isplus.com": "일간스포츠",
    "m.newsen.com": "뉴센", "www.newsen.com": "뉴센",
    "www.yna.co.kr": "연합뉴스", "yna.co.kr": "연합뉴스",
    "SPOTV NEWS": "스포티비뉴스", "스포티비뉴스": "스포티비뉴스",
}
for q in gichul:
    for field in ["source1Name", "source2Name"]:
        if q.get(field) in NAME_FIX:
            q[field] = NAME_FIX[q[field]]

with open("questions.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
    f.write("\n")

rows = []
for q in gichul:
    filled = all(q.get(field) for field in FIELDS)
    rows.append({
        "id": q.get("id", ""), "type": q.get("type", ""), "year": q.get("year", ""),
        "date": q.get("date", ""), "away": q.get("away", ""), "home": q.get("home", ""),
        "source1Name": q.get("source1Name", ""), "source1Url": q.get("source1Url", ""),
        "source2Name": q.get("source2Name", ""), "source2Url": q.get("source2Url", ""),
        "sourceFilled": filled,
    })

with open("source-check.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
    f.write("\n")

filled_count = sum(1 for r in rows if r["sourceFilled"])
empty_count = len(rows) - filled_count
blank_cells = sum(1 for r in rows for field in FIELDS if not r[field])

lines = ["# 기출 출처 검사표", "",
         f"- 기출 문제: {len(rows)}개",
         f"- 출처 다 찬 문제: {filled_count}개",
         f"- 출처 빈 문제: {empty_count}개",
         f"- 빈칸 총: {blank_cells}개", "",
         "| 문제 | 유형 | 연도 | 날짜 | 경기 | 출처 1 | 출처 2 |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
for r in rows:
    s1 = f"[{r['source1Name']}]({r['source1Url']})" if r["source1Name"] and r["source1Url"] else "빈칸"
    s2 = f"[{r['source2Name']}]({r['source2Url']})" if r["source2Name"] and r["source2Url"] else "빈칸"
    lines.append(f"| {r['id']} | {r['type']} | {r['year']} | {r['date']} | {r['away']} 대 {r['home']} | {s1} | {s2} |")
lines.append("")

with open("source-check.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"기출 문제 {len(rows)}개야", flush=True)
print(f"출처 다 찬 문제 {filled_count}개야", flush=True)
print(f"출처 빈 문제 {empty_count}개야", flush=True)
print(f"빈칸 총 {blank_cells}개야", flush=True)
if failed:
    print("못 찾은 문제", ", ".join(failed), flush=True)
else:
    print("100문제까지 출처 다 찾았어", flush=True)

if os.path.isdir(".git"):
    run(["git", "config", "user.name", "github-actions[bot]"])
    run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"])
    run(["git", "add", "questions.json", "source-check.json", "source-check.md"])
    diff = subprocess.run(["git", "diff", "--cached", "--quiet"])
    if diff.returncode == 0:
        print("바뀐 거 없어", flush=True)
    else:
        run(["git", "commit", "-m", "기출 출처 100문제까지"])
        push = subprocess.run(["git", "push"])
        if push.returncode != 0:
            print("올리기 막혔어 새 거 받아오고 다시 올려", flush=True)
            run(["git", "pull", "--rebase"])
            run(["git", "push"])
        print("저장소에 올렸어", flush=True)
else:
    print("여기는 저장소가 아니야. 올리기는 건너뛰었어", flush=True)

print("출처 일꾼 끝났어", flush=True)
