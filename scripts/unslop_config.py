#!/usr/bin/env python3
"""unslop-ko: 용도 규칙과 프롬프트를 읽고 고친다. 외부 라이브러리 없이 돈다.

  python3 unslop_config.py menu              용도 메뉴
  python3 unslop_config.py show 이름 ...     지금 쓰는 내용. 사용자가 고친 것이 우선한다
  python3 unslop_config.py status            사용자가 고치거나 추가한 것
  python3 unslop_config.py edit 이름         사용자 폴더로 복사하고 경로를 낸다
  python3 unslop_config.py new id            새 용도 파일을 만들고 경로를 낸다
  python3 unslop_config.py reset 이름        고친 파일을 백업으로 옮기고 기본값으로 돌아간다

이름은 profiles/blog, prompts/edit 같은 꼴이다. show는 template도 받는다.
두 플랫폼의 사용자 폴더는 ~/.config/unslop-ko다. 기존 ~/.claude/unslop-ko도 지원한다.
환경변수 UNSLOP_KO_HOME으로 경로를 지정하면 해당 폴더만 사용한다.
"""
import os
import re
import shutil
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "skills" / "unslop-ko"
NAME = re.compile(r"(?:profiles|prompts)/[a-z0-9][a-z0-9-]*")


def user_dir():
    override = os.environ.get("UNSLOP_KO_HOME")
    if override:
        return Path(override).expanduser()
    shared = Path.home() / ".config" / "unslop-ko"
    legacy = Path.home() / ".claude" / "unslop-ko"
    # 한 번에 한 곳만 읽고 쓴다. reset 뒤에 이전 규칙이 다시 나타나지 않게 한다.
    if legacy.is_dir() and not shared.exists():
        return legacy
    return shared


USER = user_dir()


def paths(name):
    if not NAME.fullmatch(name):
        raise ValueError(f"이름이 잘못됐습니다: {name} (예: profiles/blog)")
    return BASE / f"{name}.md", USER / f"{name}.md"


def resolve(name):
    if name == "template":
        return BASE / "template.md"
    base, user = paths(name)
    for path in (user, base):
        if path.is_file():
            return path
    raise ValueError(f"없는 이름입니다: {name}")


def names(root, kind):
    return {f"{kind}/{p.stem}" for p in (root / kind).glob("*.md") if NAME.fullmatch(f"{kind}/{p.stem}")}


def meta(path):
    """파일 머리의 title, order, description만 읽는다."""
    out = {"title": path.stem, "order": "999", "description": ""}
    lines = path.read_text(encoding="utf-8").splitlines()
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            key, sep, value = line.partition(":")
            if sep and key.strip() in out and value.strip():
                out[key.strip()] = value.strip()
    return out


def menu():
    rows = []
    for name in names(BASE, "profiles") | names(USER, "profiles"):
        m = meta(resolve(name))
        order = int(m["order"]) if m["order"].isdecimal() else 999
        rows.append((order, name, m))
    rows.sort(key=lambda r: r[:2])
    print("어떤 용도의 글인가요?")
    for i, (_, name, m) in enumerate(rows, 1):
        desc = f": {m['description']}" if m["description"] else ""
        print(f"{i}. {m['title']}{desc} [{name.split('/')[1]}]")
    print(f"{len(rows) + 1}. 직접 설명: 위에 없는 용도")
    print(f"{len(rows) + 2}. 스킬 수정: 용도 규칙, 새 용도, 프롬프트")
    print("\n강도는 보통입니다. 번호 뒤에 약하게나 강하게를 붙이면 바뀝니다. 예: 2 약하게")


def show(items):
    found = [(name, resolve(name)) for name in items]
    for name, path in found:
        print(f"=== {name} ({path})\n{path.read_text(encoding='utf-8').rstrip()}\n")


def status():
    mine = sorted(names(USER, "profiles") | names(USER, "prompts"))
    if not mine:
        print("고친 것이 없습니다. 모두 기본값입니다.")
    for name in mine:
        base, user = paths(name)
        print(f"{name}: {'기본값을 고침' if base.is_file() else '새로 추가함'} ({user})")


def edit(name):
    base, user = paths(name)
    if not user.is_file():
        if not base.is_file():
            raise ValueError(f"없는 이름입니다: {name}")
        user.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base, user)
    print(user)


def new(ident):
    base, user = paths(f"profiles/{ident}")
    if base.exists() or user.exists():
        raise ValueError(f"이미 있는 용도입니다: {ident}")
    user.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "template.md", user)
    print(user)


def reset(name):
    _, user = paths(name)
    if not user.is_file():
        raise ValueError(f"고친 적이 없습니다: {name}")
    backup = USER / "backup" / f"{name.replace('/', '-')}-{time.time_ns()}.md"
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(user, backup)
    print(f"되돌렸습니다. 백업: {backup}")


def main(argv):
    cmd, args = (argv[1] if len(argv) > 1 else ""), argv[2:]
    try:
        if cmd == "show" and args:
            show(args)
        elif cmd in ("menu", "status") and not args:
            {"menu": menu, "status": status}[cmd]()
        elif cmd in ("edit", "new", "reset") and len(args) == 1:
            {"edit": edit, "new": new, "reset": reset}[cmd](args[0])
        else:
            print(__doc__)
            return 64
    except (ValueError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
