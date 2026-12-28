#!/usr/bin/env python3
"""unslop-ko: 원문과 새로 쓴 글을 문장끼리 짝지어 수정 목록을 만든다.

  python3 unslop_diff.py 원문.txt 초안.txt 수정.json

문단 둘레의 공백과 빈 줄은 원문대로 두고 각 문단의 내용을 초안으로 바꾼다.
문장 또는 합치거나 나눈 문장 묶음을 --skip으로 되돌릴 수 있다. 수정.json에 ask가 이미 있으면 남긴다.
문단 수가 다르면 아무것도 쓰지 않고 종료 코드 1을 낸다.
"""
import difflib
import json
import os
import re
import sys

BLANK = re.compile(r"\r?\n[ \t]*\r?\n(?:[ \t]*\r?\n)*")
BOUNDARY = re.compile(r"""[.!?]["'”’)]*[ \t]+|\r?\n""")
GROUPS = ((1, 1), (1, 2), (2, 1), (1, 3), (3, 1), (2, 2), (1, 0), (0, 1))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def blocks(text):
    """(앞뒤 빈 줄을 뺀 문단, 원문에서의 시작 위치) 목록."""
    out, pos = [], 0
    for m in list(BLANK.finditer(text)) + [None]:
        end = m.start() if m else len(text)
        body = text[pos:end]
        if body.strip():
            lead = len(body) - len(body.lstrip())
            out.append((body.strip(), pos + lead))
        pos = m.end() if m else end
    return out


def sentences(text):
    parts, start = [], 0
    for match in BOUNDARY.finditer(text):
        # 번호 뒤의 공백과 날짜 안의 마침표는 문장 경계가 아니다.
        if match[0].startswith(".") and match.start() > start and text[match.start() - 1].isdigit():
            continue
        parts.append(text[start:match.end()])
        start = match.end()
    if start < len(text):
        parts.append(text[start:])
    return parts


def align(a, b):
    """문장 묶음 짝의 목록. 비슷한 정도의 합이 가장 큰 짝을 고른다."""
    if a == b:
        return list(zip(a, b))
    # 긴 목록에서 모든 줄을 다른 모든 줄과 비교하지 않는다.
    if len(a) == len(b) and all(x.endswith("\n") and y.endswith("\n") for x, y in zip(a[:-1], b[:-1])):
        return list(zip(a, b))
    best = {(0, 0): (0.0, None)}
    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            for x, y in GROUPS:
                if (i - x, j - y) not in best:
                    continue
                old, new = "".join(a[i - x:i]), "".join(b[j - y:j])
                same = difflib.SequenceMatcher(None, old, new, autojunk=False).ratio() if x and y else 0
                score = best[i - x, j - y][0] + same * (len(old) + len(new)) - 4 * (x + y - 2 if x and y else 3)
                if (i, j) not in best or score > best[i, j][0]:
                    best[i, j] = (score, (x, y))
    pairs, i, j = [], len(a), len(b)
    while i or j:
        x, y = best[i, j][1]
        pairs.append(("".join(a[i - x:i]), "".join(b[j - y:j])))
        i, j = i - x, j - y
    return pairs[::-1]


def edits(before, after):
    old, new = blocks(before), blocks(after)
    if len(old) != len(new):
        raise ValueError(f"문단 수가 다르다. 원문 {len(old)}개, 초안 {len(new)}개. 원문의 문단에 맞춘다")
    out = []
    for (a, start), (b, _) in zip(old, new):
        if "\r\n" in before:
            b = b.replace("\r\n", "\n").replace("\n", "\r\n")
        # 원문에 짝이 없는 문장은 같은 문단 안의 다른 수정과 함께 되돌린다.
        pairs, pending = [], ""
        for x, y in align(sentences(a), sentences(b)):
            if not x:
                pending += y
            else:
                pairs.append([x, pending + y])
                pending = ""
        if pending:
            pairs[-1][1] += pending
        for x, y in pairs:
            if x != y:
                out.append({"id": len(out) + 1, "at": start, "before": x, "after": y})
            start += len(x)
    return out


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 64
    try:
        if os.path.exists(argv[3]) and any(os.path.samefile(p, argv[3]) for p in argv[1:3]):
            raise ValueError("수정 목록은 입력 파일과 다른 경로에 저장한다")
        found = edits(read(argv[1]), read(argv[2]))
        ask = json.loads(read(argv[3])).get("ask", []) if os.path.exists(argv[3]) else []
    except (OSError, ValueError, AttributeError) as e:
        print(e, file=sys.stderr)
        return 1
    with open(argv[3], "w", encoding="utf-8", newline="") as f:
        json.dump({"edits": found, "ask": ask}, f, ensure_ascii=False, indent=1)
    print(f"수정 {len(found)}개: {argv[3]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
