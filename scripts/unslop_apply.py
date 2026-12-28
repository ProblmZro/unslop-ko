#!/usr/bin/env python3
"""unslop-ko: 수정 목록을 원문에 적용한다. 목록에 없는 글자는 바꾸지 않는다.

  python3 unslop_apply.py 원문.txt 수정.json 고친글.txt [--skip 2,5]

수정 목록은 {"edits": [{"id": 1, "before": "...", "after": "..."}]} 꼴이다.
before가 원문에 없거나 위치가 모호하거나 서로 겹치면 아무것도 쓰지 않고 종료 코드 1을 낸다.
at가 있으면 해당 문자 위치에서만 대조한다.
--skip에 적은 id는 적용하지 않는다. 늘 원문에서 다시 시작하므로 되돌릴 때도 이것을 쓴다.
"""
import json
import os
import re
import sys


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def plan(text, edits, skip):
    """(시작, 끝, 새 글, id) 목록과 문제 목록을 낸다."""
    spans, errors, seen = [], [], set()
    for e in edits:
        n, before, after = str(e.get("id")), e.get("before"), e.get("after")
        if n in seen:
            errors.append(f"{n}번: id가 겹친다")
        seen.add(n)
        if n in skip:
            continue
        if not isinstance(before, str) or not before or not isinstance(after, str):
            errors.append(f"{n}번: before나 after가 없다")
            continue
        at = e.get("at")  # unslop_diff.py가 만든 목록에만 있다. 같은 문장이 두 번 나와도 자리를 안다
        if "at" in e and (type(at) is not int or at < 0 or not text.startswith(before, at)):
            errors.append(f"{n}번: 원문에서 지정한 위치와 구절이 맞지 않는다. 수정 목록을 다시 만든다")
            continue
        start = at if at is not None else text.find(before)
        if start < 0:
            errors.append(f"{n}번: 원문에 없는 구절이다: {before[:40]}")
            continue
        if at is None and text.find(before, start + 1) >= 0:
            errors.append(f"{n}번: 원문에 두 번 이상 나온다. 앞뒤를 더 붙인다: {before[:40]}")
            continue
        end = start + len(before)
        if not after and at is None:  # 자동 목록은 뒤의 공백까지 이미 계산했다
            end += len(re.match(r"[ \t]*", text[end:]).group())
        spans.append((start, end, after, n))
    errors += [f"없는 id를 빼려 했다: {n}" for n in sorted(skip - seen)]
    spans.sort()
    for a, b in zip(spans, spans[1:]):
        if b[0] < a[1]:
            errors.append(f"{a[3]}번과 {b[3]}번이 겹친다. 하나로 합친다")
    return spans, errors


def main(argv):
    args, skip = argv[1:], set()
    if len(args) == 5 and args[3] == "--skip":
        skip = {s.strip() for s in args[4].split(",") if s.strip()}
        args = args[:3]
    if len(args) != 3 or (os.path.exists(args[2]) and any(
            os.path.exists(p) and os.path.samefile(p, args[2]) for p in args[:2])):
        print(__doc__)
        return 64
    try:
        text = read(args[0])
        edits = json.loads(read(args[1]))["edits"]
        spans, errors = plan(text, edits, skip)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(f"읽지 못했다: {e!r}", file=sys.stderr)
        return 1
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    out, pos = [], 0
    for start, end, after, _ in spans:
        out += [text[pos:start], after]
        pos = end
    with open(args[2], "w", encoding="utf-8", newline="") as f:
        f.write("".join(out) + text[pos:])
    print(f"{len(spans)}개 적용, {len(skip)}개 뺌: {args[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
