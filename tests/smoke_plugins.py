"""두 CLI로 로컬 설치와 설정 공유를 확인한다. 모델은 호출하지 않는다."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "unslop-ko@unslop-ko"


def smoke(home):
    market, work = home / "local market", home / "work"
    work.mkdir()
    market.mkdir()
    for folder in (".agents", ".claude-plugin", "agents", "scripts", "skills"):
        shutil.copytree(ROOT / folder, market / folder)
    shutil.copyfile(ROOT / "plugin.json", market / "plugin.json")
    env = dict(os.environ, HOME=str(home), CODEX_HOME=str(home / ".codex"),
               CLAUDE_CONFIG_DIR=str(home / ".claude"), PYTHONDONTWRITEBYTECODE="1")
    env.pop("UNSLOP_KO_HOME", None)
    for name in ("CODEX_HOME", "CLAUDE_CONFIG_DIR"):
        Path(env[name]).mkdir()

    def run(*args):
        return subprocess.check_output(args, cwd=work, env=env, text=True, timeout=60).strip()

    version = json.loads((market / "plugin.json").read_text(encoding="utf-8"))["version"]
    run("codex", "plugin", "marketplace", "add", market, "--json")
    codex = json.loads(run("codex", "plugin", "add", PLUGIN, "--json"))
    run("claude", "plugin", "marketplace", "add", market, "--json")
    run("claude", "plugin", "install", PLUGIN, "--json")
    claude = next(p for p in json.loads(run("claude", "plugin", "list", "--json")) if p["id"] == PLUGIN)
    assert claude["enabled"] and claude["version"] == codex["version"] == version
    roots = [Path(codex["installedPath"]), Path(claude["installPath"])]
    for root in roots:
        for folder in ("skills/unslop-ko", "agents"):
            for source in (ROOT / folder).rglob("*.md"):
                relative = source.relative_to(ROOT)
                assert (root / relative).read_bytes() == source.read_bytes(), relative

    def config(root, *args):
        return run(sys.executable, root / "scripts/unslop_config.py", *args)

    a, b = roots
    assert config(a, "menu") == config(b, "menu")
    override = Path(config(a, "edit", "prompts/rewrite"))
    assert override.resolve() == home.resolve() / ".config/unslop-ko/prompts/rewrite.md"
    override.write_text("공유 설정 확인", encoding="utf-8")
    assert "공유 설정 확인" in config(b, "show", "prompts/rewrite")
    config(b, "reset", "prompts/rewrite")
    assert "공유 설정 확인" not in config(a, "show", "prompts/rewrite")

    for root in roots:
        src, draft, edits, result = [work / f for f in ("원문.txt", "초안.txt", "수정.json", "결과.txt")]
        src.write_text("모임 안내.\\n\\n내일 오후 2시에 만나요.", encoding="utf-8")
        draft.write_text("모임 안내\\n\\n내일 오후 2시에 만나요.", encoding="utf-8")
        scripts = root / "scripts"
        run(sys.executable, scripts / "unslop_diff.py", src, draft, edits)
        run(sys.executable, scripts / "unslop_apply.py", src, edits, result)
        assert result.read_bytes() == draft.read_bytes()
        run(sys.executable, scripts / "unslop_check.py", "compare", src, result, "normal")
    print(f"{PLUGIN} {version} — Codex와 Claude Code 설치, 설정 공유, 수정 목록 적용 및 대조 통과")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="unslop smoke ") as tmp:
        smoke(Path(tmp))
