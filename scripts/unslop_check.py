#!/usr/bin/env python3
"""unslop-ko: 기호 세기와 숫자 대조. 외부 라이브러리 없이 돈다. 글을 고치지 않는다.

  python3 unslop_check.py count  원문.txt
  python3 unslop_check.py compare 원문.txt 고친글.txt [light|normal|strong]

count   기호와 그 밖의 AI 티 개수, 고를 길(short 또는 full)을 JSON으로 낸다.
        길은 글자 수로만 고른다. 500자 이하면 short, 넘으면 full이다.
        tells는 눈에 띄는 AI 티의 종류다. 셋 이상이거나, WEAK가 아닌 것이 둘 이상이거나,
        줄 머리 이모지가 넷 이상이면 dense가 true다.
compare 원문에만 있는 숫자, 고친 글에만 있는 숫자, 기호 개수, 바뀐 비율을 낸다.
        숫자나 순서가 어긋나면 종료 코드 1. 원문이 dense면 한도가 더 크다. 강도(기본 normal)에서 바꿔도 되는 양을 넘거나,
        연결어미 뒤 쉼표가 늘거나(두 번 다듬을 때는 티로 셀 만큼 늘었을 때만),
        문단이나 목록 수가 달라지면 2. 일반 글의 strong은 문단과 목록을 합칠 수 있다.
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
MAX_CHANGE_DENSE = {"light": 0.10, "normal": 0.50, "strong": 0.60}  # 티가 심한 글은 문장을 새로 쓴다
LINK_COMMA = re.compile(r"[가-힣](?:고|며|지만|는데|아서|어서|면서|니|면|도록),")
BOLD_LEAD = re.compile(r"^\s*(?:[-*]\s+)?\*\*[^*\n]+\*\*", re.M)
# 한 줄이 통째로 구인데 마침표로 끝난 것. 서술어나 명사형 어미로 끝나면 문장으로 본다
PHRASE_LINE = re.compile(r"^(?![^\n]*[.!?][ \t]+\S)[^\n]*[가-힣A-Za-z\d)%」』'\"’”](?<![다요죠까네라자지오음임함됨])\.[ \t]*$", re.M)
LIST_ITEM = re.compile(r"^[ \t]*(?:[-+*][ \t]+|\d+[.)][ \t]+(?!\d{1,2}\.)|[•▪✅✔])", re.M)
DATE_LINE = re.compile(r"\d{4}\.\s?\d{1,2}\.\s?\d{1,2}\.\s*$")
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
        "phrase_period": len([m for m in PHRASE_LINE.findall(text) if not DATE_LINE.search(m)]),
        "corner_quote": len(re.findall(r"[「『]", text)),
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
    return [b for b in re.split(r"\n\s*\n", text) if b.strip()]


def list_size(block):
    """기호를 뗀 '이름: 내용' 목록도 한 줄에 한 항목으로 센다."""
    lines = block.splitlines()
    if len(lines) >= 2 and all(LABEL_LINE.match(line) for line in lines):
        return len(lines)
    if len(lines) >= 2 and not LIST_ITEM.search(block) and all(
            re.match(TELLS["장식 이모지"][0], line) for line in lines):
        return len(lines)
    return len(LIST_ITEM.findall(block))


def compare(before_path, after_path, strength="normal"):
    before, after = read(before_path), read(after_path)
    missing = nums(before) - nums(after)
    added = nums(after) - nums(before)
    reordered = not (missing or added) and NUM.findall(before) != NUM.findall(after)
    rate = 1 - difflib.SequenceMatcher(None, before, after, autojunk=False).ratio()
    dense = is_dense(before, tells(before, others(before)["sentences"]))
    limit = (MAX_CHANGE_DENSE if dense else MAX_CHANGE)[strength]
    problems = []
    rewrite = dense and strength != "light"
    if reordered:
        problems.append("숫자가 나온 순서가 달라졌다")
    if rate > limit:
        problems.append(f"바뀐 비율 {rate:.0%}, 이 강도의 한도 {limit:.0%}")
    more = len(LINK_COMMA.findall(after)) > len(LINK_COMMA.findall(before))
    if more and (not rewrite or "연결어미 뒤 쉼표" in tells(after, others(after)["sentences"])):
        problems.append("연결어미 뒤 쉼표가 늘었다")
    if strength != "strong" or rewrite:
        left, right = blocks(before), blocks(after)
        if len(left) != len(right):
            problems.append(f"문단 수가 {len(left)}개에서 {len(right)}개로 달라졌다")
        else:
            for i, (a, b) in enumerate(zip(left, right), 1):
                if list_size(a) != list_size(b):
                    problems.append(f"{i}문단의 목록 항목 수가 달라졌다")
                if nums(a) != nums(b) and not (missing or added or reordered):
                    problems.append(f"{i}문단의 숫자가 다른 문단으로 옮겨졌다")
    out = {
        "strength": strength,
        "dense": dense,
        "problems": problems,
        "missing_numbers": dict(missing),
        "added_numbers": dict(added),
        "marks_before": marks(before),
        "marks_after": marks(after),
        "change_rate": round(rate, 3),
        "numbers_ok": not (missing or added or reordered),
    }
    code = 1 if not out["numbers_ok"] else (2 if problems else 0)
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
