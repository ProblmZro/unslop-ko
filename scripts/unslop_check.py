#!/usr/bin/env python3
"""unslop-ko: 기호 세기와 숫자 대조. 외부 라이브러리 없이 돈다. 글을 고치지 않는다.

  python3 unslop_check.py count  원문.txt
  python3 unslop_check.py compare 원문.txt 고친글.txt [light|normal|strong]

count   기호와 그 밖의 AI 티 개수, 고를 길(short 또는 full)을 JSON으로 낸다.
        길은 글자 수로만 고른다. 500자 이하면 short, 넘으면 full이다.
        tells는 눈에 띄는 AI 티의 종류다. 셋 이상이거나, WEAK가 아닌 것이 둘 이상이거나,
        줄 머리 이모지가 넷 이상이면 dense가 true다.
compare 원문에만 있는 숫자, 고친 글에만 있는 숫자, 기호 개수, 바뀐 비율을 낸다.
        숫자가 어긋나면 종료 코드 1. 강도(기본 normal)에서 바꿔도 되는 양을 넘거나,
        연결어미 뒤 쉼표가 늘거나, light와 normal에서 문단 수가 달라지면 2.
"""
import difflib
import json
import re
import sys
from collections import Counter

MARKS = "·→—"
NUM = re.compile(r"\d+(?:[.,:/~]\d+)*%?")
SHORT_MAX_CHARS = 500
MAX_CHANGE = {"light": 0.10, "normal": 0.25, "strong": 0.50}
LINK_COMMA = re.compile(r"[가-힣](?:고|며|지만|는데|아서|어서|면서|니|면|도록),")
BOLD_LEAD = re.compile(r"^\s*(?:[-*]\s+)?\*\*[^*\n]+\*\*", re.M)
LABEL_LINE = re.compile(r"^\s*(?:[-*]\s+)?[^\s:：|][^:：|\n]{0,14}[:：]\s+\S", re.M)

DENSE_KINDS, DENSE_STRONG, DENSE_EMOJI = 3, 2, 4
# 사람 글에도 가끔 나오는 것. 이것만으로는 셋이 모여야 티가 심한 글로 본다
WEAK = {"이를 통해, 이는", "에두른 맺음", "연결어미 뒤 쉼표", "문장 첫 접속어", "~를 통해 되풀이"}
TELLS = {  # 이름: (표현, 몇 번부터 세나). 사람 글에 얼마나 나오는지는 docs/evidence.md에 있다
    "줄표": (r"—", 1),
    "장식 이모지": (r"(?m)^[\s#*\-]*[\U0001F300-\U0001FAFF\u2600-\u27BF]", 1),
    "본문 굵은 표시": (r"\*\*[^*\n]+\*\*", 3),
    "단순히 A가 아니라 B": (r"단순(?:한|히)[^.!?\n]{0,30}(?:아니라|아닌|넘어)", 1),
    "A가 아니라 B": (r"[이가] 아니라", 2),
    "맺음 예고": (r"결론적으로|결론부터 말|종합하면|정리하면", 1),
    "이를 통해, 이는": (r"이를 통해|이는 ", 2),
    "글 예고": (r"(?:대해|방법을|정리해|알아)[^.\n]{0,12}(?:보려고|보겠습니다|드릴게요|보도록)|본 보고서는", 1),
    "부풀린 말": (r"핵심 요소|핵심으로 자리|중요한 (?:첫걸음|발판|계기)|선순환|근본적인 (?:혁신|변화)"
              r"|의미가 (?:크|있)|의미 있는|척도|든든한 동반자|단 하나의|출발점|고무적", 1),
    "에두른 맺음": (r"라고 할 수 있|것이라 할 수|아닐까 싶|않을까요", 1),
    "문장 속 화살표": (r"→", 1),
    "문장 첫 접속어": (r"(?m)(?:^|[.!?]\s)(?:또한|따라서|그러나|이러한|이처럼|이와 같이|마지막으로|더 나아가|나아가)", 3),
    "~를 통해 되풀이": (r"[을를] 통해", 3),
}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def marks(text):
    return {m: text.count(m) for m in MARKS}


def nums(text):
    return Counter(NUM.findall(text))


def others(text):
    """기호 말고 눈으로 놓치기 쉬운 AI 티. 편집 에이전트에게 참고로 넘긴다."""
    return {
        "link_comma": len(LINK_COMMA.findall(text)),
        "sentences": len([s for s in re.split(r"[.!?]\s|\n", text) if len(s.strip()) > 5]),
        "bold_lead": len(BOLD_LEAD.findall(text)),
        "parenthesis": text.count("("),
        "label_line": len(LABEL_LINE.findall(text)),
        "not_x_but_y": text.count("아니라"),
        "quote_pair": (text.count('"') + text.count("“") + text.count("”")) // 2,
    }


def tells(text, sentences):
    found = [name for name, (pattern, least) in TELLS.items() if len(re.findall(pattern, text)) >= least]
    commas = len(LINK_COMMA.findall(text))
    if commas >= 3 and commas > sentences / 5:
        found.append("연결어미 뒤 쉼표")
    return found


def is_dense(text, kinds):
    strong = [k for k in kinds if k not in WEAK]
    emoji = len(re.findall(TELLS["장식 이모지"][0], text))
    return len(kinds) >= DENSE_KINDS or len(strong) >= DENSE_STRONG or emoji >= DENSE_EMOJI


def count(path):
    text = read(path)
    o = others(text)
    kinds = tells(text, o["sentences"])
    m = marks(text)
    route = "short" if len(text) <= SHORT_MAX_CHARS else "full"
    return {"chars": len(text), "marks": m, "mark_total": sum(m.values()), "others": o,
            "tells": kinds, "dense": is_dense(text, kinds), "route": route}, 0


def blocks(text):
    return len([b for b in re.split(r"\n\s*\n", text) if b.strip()])


def compare(before_path, after_path, strength="normal"):
    before, after = read(before_path), read(after_path)
    missing = nums(before) - nums(after)
    added = nums(after) - nums(before)
    rate = 1 - difflib.SequenceMatcher(None, before, after, autojunk=False).ratio()
    problems = []
    if rate > MAX_CHANGE[strength]:
        problems.append(f"바뀐 비율 {rate:.0%}, 이 강도의 한도 {MAX_CHANGE[strength]:.0%}")
    if len(LINK_COMMA.findall(after)) > len(LINK_COMMA.findall(before)):
        problems.append("연결어미 뒤 쉼표가 늘었다")
    if strength != "strong" and blocks(before) != blocks(after):
        problems.append(f"문단 수가 {blocks(before)}개에서 {blocks(after)}개로 달라졌다")
    out = {
        "strength": strength,
        "problems": problems,
        "missing_numbers": dict(missing),
        "added_numbers": dict(added),
        "marks_before": marks(before),
        "marks_after": marks(after),
        "change_rate": round(rate, 3),
        "numbers_ok": not missing and not added,
    }
    code = 1 if (missing or added) else (2 if problems else 0)
    return out, code


def main(argv):
    if len(argv) == 3 and argv[1] == "count":
        out, code = count(argv[2])
    elif len(argv) in (4, 5) and argv[1] == "compare" and (len(argv) == 4 or argv[4] in MAX_CHANGE):
        out, code = compare(*argv[2:])
    else:
        print(__doc__)
        return 64
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
