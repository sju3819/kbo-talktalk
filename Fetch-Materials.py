import json
import os
import subprocess

# 1단계: 기출 문제마다 출처 칸을 만들고, 확인한 문제부터 출처를 채워.
# 출처는 날짜, 두 팀, 점수, 정답 선수를 직접 확인한 기사만 넣어.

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
}

FIELDS = ["source1Name", "source1Url", "source2Name", "source2Url"]


def run(cmd):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


with open("questions.json", encoding="utf-8") as f:
    data = json.load(f)

gichul = data.get("gichul", [])

for q in gichul:
    for field in FIELDS:
        if field not in q or q[field] is None:
            q[field] = ""
    found = SOURCES.get(q.get("id"))
    if found:
        q.update(found)

with open("questions.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
    f.write("\n")

rows = []
for q in gichul:
    filled = all(q.get(field) for field in FIELDS)
    rows.append({
        "id": q.get("id", ""),
        "type": q.get("type", ""),
        "year": q.get("year", ""),
        "date": q.get("date", ""),
        "away": q.get("away", ""),
        "home": q.get("home", ""),
        "source1Name": q.get("source1Name", ""),
        "source1Url": q.get("source1Url", ""),
        "source2Name": q.get("source2Name", ""),
        "source2Url": q.get("source2Url", ""),
        "sourceFilled": filled,
    })

with open("source-check.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
    f.write("\n")

filled_count = sum(1 for r in rows if r["sourceFilled"])
empty_count = len(rows) - filled_count
blank_cells = sum(1 for r in rows for field in FIELDS if not r[field])

lines = []
lines.append("# 기출 출처 검사표")
lines.append("")
lines.append(f"- 기출 문제: {len(rows)}개")
lines.append(f"- 출처 다 찬 문제: {filled_count}개")
lines.append(f"- 출처 빈 문제: {empty_count}개")
lines.append(f"- 빈칸 총: {blank_cells}개")
lines.append("")
lines.append("| 문제 | 유형 | 연도 | 날짜 | 경기 | 출처 1 | 출처 2 |")
lines.append("| --- | --- | --- | --- | --- | --- | --- |")
for r in rows:
    s1 = f"[{r['source1Name']}]({r['source1Url']})" if r["source1Name"] and r["source1Url"] else "빈칸"
    s2 = f"[{r['source2Name']}]({r['source2Url']})" if r["source2Name"] and r["source2Url"] else "빈칸"
    lines.append(f"| {r['id']} | {r['type']} | {r['year']} | {r['date']} | {r['away']} 대 {r['home']} | {s1} | {s2} |")
lines.append("")

with open("source-check.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"기출 문제 {len(rows)}개야")
print(f"출처 다 찬 문제 {filled_count}개야")
print(f"출처 빈 문제 {empty_count}개야")
print(f"빈칸 총 {blank_cells}개야")
for qid in SOURCES:
    print(f"{qid} 출처 넣었어")

if os.path.isdir(".git"):
    run(["git", "config", "user.name", "github-actions[bot]"])
    run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"])
    run(["git", "add", "questions.json", "source-check.json", "source-check.md"])
    diff = subprocess.run(["git", "diff", "--cached", "--quiet"])
    if diff.returncode == 0:
        print("바뀐 거 없어")
    else:
        run(["git", "commit", "-m", "기출 출처 칸 추가와 첫 2문제 출처"])
        run(["git", "push"])
        print("저장소에 올렸어")
else:
    print("여기는 저장소가 아니야. 올리기는 건너뛰었어")

print("출처 일꾼 끝났어")
