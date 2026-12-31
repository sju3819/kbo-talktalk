# KBO 톡톡 1단계 출처 검사표 일꾼
# 기출 100문제마다 출처 이름 2개와 링크 2개 칸이 비어 있는지 세어.

import json
import os
import subprocess
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
TYPES = ["셔플", "네컷 분리", "인터뷰", "비디오 판독", "유추", "소거", "A3B1", "동선", "경기 상황", "다섯 고개"]

def source_parts(question, index):
    sources = question.get("sources") or []
    if index < len(sources) and isinstance(sources[index], dict):
        item = sources[index]
        return item.get("name", ""), item.get("link", "") or item.get("url", "")
    number = str(index + 1)
    name = question.get("source" + number + "Name", "")
    link = question.get("source" + number + "Link", "") or question.get("source" + number + "Url", "")
    return name, link

def clean(text):
    return str(text or "").replace("|", "/").replace("\n", " ")

def push_files():
    try:
        subprocess.run(["git", "config", "user.name", "github-actions"], check=True)
        subprocess.run(["git", "config", "user.email", "github-actions@github.com"], check=True)
        subprocess.run(["git", "add", "source-check.json", "source-check.md"], check=False)
        status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
        print("바뀐 파일", status.stdout.strip() or "없어", flush=True)
        if not status.stdout.strip():
            print("저장소에 올리기 이미 최신이야", flush=True)
            return True
        subprocess.run(["git", "commit", "-m", "1단계 출처 검사표"], check=True)
        subprocess.run(["git", "push"], check=True)
        print("저장소에 올리기 성공이야", flush=True)
        return True
    except Exception as error:
        print("저장소에 올리기 실패야", error, flush=True)
        return False

def main():
    with open("questions.json", encoding="utf-8") as f:
        data = json.load(f)
    questions = data.get("gichul") or []
    rows = []
    for question in questions:
        name1, link1 = source_parts(question, 0)
        name2, link2 = source_parts(question, 1)
        blanks = [not name1, not link1, not name2, not link2].count(True)
        rows.append({
            "id": question.get("id", ""),
            "type": question.get("type", ""),
            "year": question.get("year", ""),
            "date": question.get("date", ""),
            "away": question.get("away", ""),
            "home": question.get("home", ""),
            "question": question.get("question", ""),
            "answer": question.get("answer", ""),
            "source1Name": name1,
            "source1Link": link1,
            "source2Name": name2,
            "source2Link": link2,
            "blankCount": blanks,
            "status": "출처 필요해" if blanks else "출처 있어",
        })
    blank_questions = sum(1 for row in rows if row["blankCount"] > 0)
    blank_total = sum(row["blankCount"] for row in rows)
    output = {
        "updatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
        "total": len(rows),
        "blankQuestions": blank_questions,
        "blankTotal": blank_total,
        "rows": rows,
    }
    with open("source-check.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=1)
    lines = []
    lines.append("# KBO 톡톡 1단계 출처 검사표")
    lines.append("")
    lines.append("기출 " + str(len(rows)) + "문제야. 출처 빈 문제는 " + str(blank_questions) + "문제야.")
    lines.append("")
    lines.append("| 번호 | 유형 | 연도 | 날짜 | 두 팀 | 출처 1 | 출처 2 | 빈칸 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in rows:
        source1 = row["source1Name"] or "비어 있어"
        source2 = row["source2Name"] or "비어 있어"
        lines.append("| " + clean(row["id"]) + " | " + clean(row["type"]) + " | " + clean(row["year"]) + " | " + clean(row["date"]) + " | " + clean(row["away"]) + " vs " + clean(row["home"]) + " | " + clean(source1) + " | " + clean(source2) + " | " + str(row["blankCount"]) + " |")
    with open("source-check.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("기출 문제", len(rows), "개야", flush=True)
    if len(rows) != 100:
        print("주의해 기출이 100개가 아니야", flush=True)
    for type_name in TYPES:
        count = sum(1 for row in rows if row["type"] == type_name)
        print(type_name, count, "문제야", flush=True)
    print("출처 빈 문제", blank_questions, "개야", flush=True)
    print("빈칸 총", blank_total, "개야", flush=True)
    push_files()
    print("검사표 끝났어 위에서부터 사진 보내줘", flush=True)

if __name__ == "__main__":
    main()
