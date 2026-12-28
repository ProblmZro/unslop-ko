"""python3 -B -m unittest discover -s tests"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import unslop_apply as apply
import unslop_check as check
import unslop_config as config
import unslop_diff as diff


class ScriptTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src, self.draft, self.edits, self.result = [
            str(self.root / name) for name in ("원문.txt", "초안.txt", "수정.json", "결과.txt")
        ]

    def write_pair(self, before, after):
        for path, text in [(self.src, before), (self.draft, after)]:
            Path(path).write_bytes(text.encode("utf8"))

    def run_cli(self, module, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return module.main(["script", *args])

    def round_trip(self, before, after, expected=None):
        self.write_pair(before, after)
        self.assertEqual(self.run_cli(diff, self.src, self.draft, self.edits), 0)
        self.assertEqual(self.run_cli(apply, self.src, self.edits, self.result), 0)
        self.assertEqual(apply.read(self.result), expected if expected is not None else after)
        ids = [str(e["id"]) for e in json.loads(apply.read(self.edits))["edits"]]
        self.assertEqual(self.run_cli(apply, self.src, self.edits, self.result, "--skip", ",".join(ids)), 0)
        self.assertEqual(apply.read(self.result), before)

    def test_merge_split_and_insert(self):
        self.round_trip("문을 열었다. 나갔다.\n\n집에 갔다.", "문을 열고 나갔다.\n\n돌아왔다. 집에 갔다.")
        self.round_trip("가. 나. 다. 라.", "가. 나. 다. 라. 마. 바. 사. 아.")
        self.round_trip("비가 왔다. 바람이 분다. 끝.", "바람이 분다. 끝.")

    def test_original_whitespace(self):
        self.round_trip("  가.\r\n나.\r\n \r\n다.\r\n", "라.\n마.\n\n바.",
                        "  라.\r\n마.\r\n \r\n바.\r\n")

    def test_skip_one_repeated_sentence(self):
        self.round_trip("봄이다. 봄이다. 봄이다.", "봄이 왔다. 봄이 왔다. 봄이다.")
        self.assertEqual(self.run_cli(apply, self.src, self.edits, self.result, "--skip", "2"), 0)
        self.assertEqual(apply.read(self.result), "봄이 왔다. 봄이다. 봄이다.")

    def test_list_items_are_independently_reversible(self):
        self.round_trip("1. 자료 정리.\n2. 의견 수렴.", "1. 자료 정리\n2. 의견 수렴")
        self.assertEqual(self.run_cli(apply, self.src, self.edits, self.result, "--skip", "1"), 0)
        self.assertEqual(apply.read(self.result), "1. 자료 정리.\n2. 의견 수렴")

    def test_wrong_skip_or_overlapping_edits_fail(self):
        edits = [{"id": 1, "before": "자료 정리", "after": "자료"},
                 {"id": 2, "before": "정리", "after": "준비"}]
        self.assertTrue(apply.plan("자료 정리", edits, set())[1])
        self.assertTrue(apply.plan("자료 정리", edits[:1], {"9"})[1])

    def test_stale_position_fails_even_if_found_elsewhere(self):
        for at in (2, -1, True, 0.0, None):
            _, errors = apply.plan("문장", [{"id": 1, "before": "문장", "after": "글", "at": at}], set())
            self.assertTrue(errors, at)

    def test_ambiguous_manual_edit(self):
        _, errors = apply.plan("오늘 오늘", [{"id": 1, "before": "오늘", "after": "어제"}], set())
        self.assertTrue(errors)

    def test_keep_questions_and_reject_paragraph_loss(self):
        item = {"text": "줄었다", "question": "얼마나 줄었나요?"}
        Path(self.edits).write_text(json.dumps({"ask": [item]}), encoding="utf-8")
        self.round_trip("줄었다.", "줄었어요.")
        saved = apply.read(self.edits)
        self.assertEqual(json.loads(saved)["ask"], [item])
        self.write_pair("가\n\n나", "가 나")
        self.assertEqual(self.run_cli(diff, self.src, self.draft, self.edits), 1)
        self.assertEqual(apply.read(self.edits), saved)

    def test_no_overwriting_inputs(self):
        self.write_pair("초안", "결과")
        link = self.root / "alias"
        link.symlink_to(self.src)
        self.assertNotEqual(self.run_cli(diff, self.src, self.draft, str(link)), 0)
        self.assertNotEqual(self.run_cli(apply, self.src, self.draft, str(link)), 0)
        self.assertEqual(apply.read(self.src), "초안")

    def test_number_order_and_multiplicity(self):
        for draft in ("오전 9시부터 9시까지", "오전 10시부터 9시까지", "오전 9시부터 11시까지"):
            self.write_pair("오전 9시부터 10시까지", draft)
            result, code = check.compare(self.src, self.draft)
            self.assertEqual(code, 1)
            self.assertFalse(result["numbers_ok"])

    def test_number_moved(self):
        self.write_pair("지난달 30건\n\n이번 달 미정", "지난달 미정\n\n이번 달 30건")
        result, code = check.compare(self.src, self.draft)
        self.assertEqual(code, 2)
        self.assertIn("옮겨", str(result["problems"]))

    def test_list_loss_and_decoration(self):
        self.write_pair("- 우유\n- 빵", "- 우유와 빵")
        self.assertIn("항목", str(check.compare(self.src, self.draft)[0]["problems"]))
        self.assertEqual(check.list_size("✅ 일시: 월요일\n✅ 장소: 정문"), check.list_size("일시: 월요일\n장소: 정문"))
        self.assertEqual(check.list_size("2026. 12. 1."), 0)

    def test_dense_limits_and_paragraphs(self):
        prefix = "결론적으로, 단순한 설명이 아니라 예시다.\n\n"
        self.write_pair(prefix + "가" * 20, prefix + "나" * 20)
        self.assertEqual(check.compare(self.src, self.draft, "normal")[1], 0)
        self.assertEqual(check.compare(self.src, self.draft, "light")[1], 2)
        self.write_pair(prefix + "가", prefix.rstrip() + " 가")
        self.assertEqual(check.compare(self.src, self.draft, "strong")[1], 2)
        self.write_pair("가" * 20, "가" * 14 + "나" * 6)
        self.assertEqual(check.compare(self.src, self.draft)[1], 2)

    def test_phrase_periods_are_hints(self):
        self.write_pair("작성 2026-12-01.\n「겨울 산책」.\n2026. 12. 1.\n마쳤다.\n괜찮아요.", "")
        result, _ = check.count(self.src)
        self.assertEqual(result["others"]["phrase_period"], 2)
        self.assertEqual(result["others"]["corner_quote"], 1)
        self.assertFalse(result["dense"])

    def test_rewrite_override_and_reset(self):
        with patch.object(config, "USER", self.root):
            name = "prompts/rewrite"
            base = config.resolve(name)
            self.assertEqual(self.run_cli(config, "edit", name), 0)
            config.resolve(name).write_text("사용자 규칙", encoding="utf-8")
            self.assertEqual(config.resolve(name).read_text(encoding="utf-8"), "사용자 규칙")
            self.assertEqual(self.run_cli(config, "reset", name), 0)
            self.assertEqual(config.resolve(name), base)
            self.assertEqual(next((self.root / "backup").glob("*.md")).read_text(encoding="utf-8"), "사용자 규칙")


if __name__ == "__main__":
    unittest.main()
