import importlib.util
from pathlib import Path
import sys
import unittest

PATH = Path(__file__).with_name("check-package.py")
SPEC = importlib.util.spec_from_file_location("package_checker", PATH)
checker = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = checker
SPEC.loader.exec_module(checker)


class MarkdownFenceTests(unittest.TestCase):
    def assert_links(self, markdown, expected):
        self.assertEqual([(link.target, link.line) for link in checker.links(markdown)], expected)

    def test_backtick_text_cannot_close_fence(self):
        self.assert_links(
            "```markdown\n```example\n[inside](missing.md)\n```\n[outside](found.md)\n",
            [("found.md", 5)])

    def test_tilde_text_cannot_close_fence(self):
        self.assert_links(
            "~~~markdown\n~~~~ example\n[inside](missing.md)\n~~~\n[outside](found.md)\n",
            [("found.md", 5)])

    def test_invalid_backtick_info_does_not_open_fence(self):
        self.assert_links(
            "```info`invalid\n[outside](found.md)\n",
            [("found.md", 2)])

    def test_shorter_fence_cannot_close(self):
        self.assert_links(
            "````markdown\n```\n[inside](missing.md)\n````\n[outside](found.md)\n",
            [("found.md", 5)])

    def test_different_marker_cannot_close(self):
        self.assert_links(
            "```markdown\n~~~\n[inside](missing.md)\n```\n[outside](found.md)\n",
            [("found.md", 5)])

    def test_longer_whitespace_only_closes(self):
        self.assert_links(
            "~~~markdown\n[inside](missing.md)\n  ~~~~~ \t\n[outside](found.md)\n",
            [("found.md", 4)])

    def test_tilde_opening_info_allows_backtick(self):
        self.assert_links(
            "~~~info`valid\n[inside](missing.md)\n~~~\n[outside](found.md)\n",
            [("found.md", 4)])

    def test_missing_real_link_is_reported_after_fence_like_example(self):
        # Validate the complete document, not just the token parser.
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text(
                "```markdown\n```example\n[inside](ignore.md)\n```\n[outside](missing.md)\n")
            problems = checker.validate(root)
            missing = [p.detail for p in problems if p.code == "missing-target"]
            self.assertEqual(missing, ["line 5: missing.md"])


if __name__ == "__main__":
    unittest.main()
