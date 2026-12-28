"""플랫폼별 배포 정보와 공통 설정을 외부 CLI 없이 확인한다."""
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import unslop_config as config


def manifest(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class PluginTest(unittest.TestCase):
    def test_same_plugin_and_version(self):
        codex = manifest("plugin.json")
        claude = manifest(".claude-plugin/plugin.json")
        market = manifest(".claude-plugin/marketplace.json")
        self.assertEqual(codex["name"], "unslop-ko")
        for field in ("name", "version"):
            self.assertEqual(codex[field], claude[field])
            self.assertEqual(codex[field], market["plugins"][0][field])
        self.assertEqual(codex["version"], market["metadata"]["version"])

    def test_marketplaces_load_shared_skill(self):
        codex = manifest(".agents/plugins/marketplace.json")
        claude = manifest(".claude-plugin/marketplace.json")
        for market in (claude, codex):
            self.assertEqual(market["name"], "unslop-ko")
            self.assertEqual(market["plugins"][0]["name"], "unslop-ko")
        source = codex["plugins"][0]["source"]
        self.assertEqual(source["source"], "local")
        for path in (source["path"], claude["plugins"][0]["source"]):
            self.assertEqual((ROOT / path).resolve(), ROOT)

    def test_skill_entry_and_references(self):
        skill = ROOT / "skills/unslop-ko/SKILL.md"
        # 처음에 주입되는 지침만 작게 유지한다. CLI의 공식 제한값은 아니다.
        self.assertLessEqual(skill.stat().st_size, 3072)
        links = re.findall(r'\]\((references/[^)]+\.md)\)', skill.read_text(encoding="utf-8"))
        self.assertEqual(set(links), {"references/workflow.md", "references/settings.md"})
        references = [skill.parent / link for link in links]
        roles = [ROOT / f"agents/unslop-{role}.md" for role in ("editor", "checker")]
        for doc in [skill, *references, *roles]:
            body = doc.read_text(encoding="utf-8")
            scripts = re.findall(r'python3 "([^"]+)"', body)
            self.assertTrue(scripts, doc)
            for script in scripts:
                self.assertTrue(script.startswith("<ROOT>/scripts/"))
                self.assertTrue((ROOT / script[len("<ROOT>/"):]).is_file())

    def test_legacy_settings_and_explicit_override(self):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, {"UNSLOP_KO_HOME": ""}), \
                patch.object(Path, "home", return_value=Path(home)):
            shared = Path(home) / ".config/unslop-ko"
            legacy = Path(home) / ".claude/unslop-ko"
            self.assertEqual(config.user_dir(), shared)
            legacy.mkdir(parents=True)
            self.assertEqual(config.user_dir(), legacy)
            shared.mkdir(parents=True)
            self.assertEqual(config.user_dir(), shared)
            os.environ["UNSLOP_KO_HOME"] = str(Path(home) / "custom")
            self.assertEqual(config.user_dir(), Path(home) / "custom")
