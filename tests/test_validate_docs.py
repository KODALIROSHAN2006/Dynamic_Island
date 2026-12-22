"""Exercise documentation validation with temporary fixtures."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from tools.validate_docs import anchors, document_errors, markdown_content


class DocumentationChecks(TestCase):
    def test_local_links_and_anchors(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "guide.md"
            target.write_text("# My guide\n<a id=\"custom\"></a>\n", encoding="utf-8")
            readme = root / "README.md"
            readme.write_text(
                "[guide](guide.md#my-guide) [custom](guide.md#custom) "
                "[bad](missing.md) [anchor](guide.md#unknown)",
                encoding="utf-8",
            )
            (root / "nested").mkdir()
            aliased_root = root / "nested" / ".."
            self.assertEqual(
                document_errors(aliased_root, readme),
                ["Missing Markdown anchor: guide.md#unknown", "Missing local target: missing.md"],
            )

    def test_ignores_code_examples_and_external_links(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            readme = root / "README.md"
            readme.write_text(
                "# Intro\n```md\n[not a real link](missing.md)\n```\n"
                "[external](https://example.com)\n",
                encoding="utf-8",
            )
            self.assertEqual(document_errors(root, readme), [])
            self.assertEqual(anchors(readme.read_text(encoding="utf-8")), {"intro"})
            self.assertFalse(markdown_content("```python\nprint(1)")[1])
