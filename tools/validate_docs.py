"""Validate local Markdown paths, image references, anchors, and fenced blocks.

External links are deliberately not crawled: CI should not fail because an
unrelated website is temporarily unavailable. All paths remain inside the
checkout, and third-party legal texts are not modified or linted.
"""
from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

LINK = re.compile(r'!?\]\(([^\s()]+)(?:\s+"[^"]*")?\)')
HTML_LINK = re.compile(r'\b(?:href|src)="([^"]+)"')
HEADING = re.compile(r'^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$')
HTML_ID = re.compile(r'<a\s+(?:id|name)="([^"]+)"')
FENCE = re.compile(r'^\s{0,3}(`{3,}|~{3,})')

def markdown_content(text: str) -> tuple[str, bool]:
    """Return non-code content and whether a fence closed."""
    fence: str | None = None
    body: list[str] = []
    for line in text.splitlines():
        match = FENCE.match(line)
        if match:
            token = match.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence is None:
            body.append(line)
    return "\n".join(body), fence is None

def anchors(text: str) -> set[str]:
    body, _ = markdown_content(text)
    result = set(HTML_ID.findall(body))
    seen: Counter[str] = Counter()
    for line in body.splitlines():
        match = HEADING.match(line)
        if not match:
            continue
        title = re.sub(r"<[^>]*>", "", match.group(1)).lower()
        title = re.sub(r"[^\w\-\s]", "", title)
        slug = re.sub(r"\s", "-", title.strip())
        count = seen[slug]
        result.add(slug if count == 0 else f"{slug}-{count}")
        seen[slug] += 1
    return result

def document_errors(root: Path, document: Path) -> list[str]:
    root = root.resolve()
    errors: list[str] = []
    text = document.read_text(encoding="utf-8-sig")
    body, closed = markdown_content(text)
    if not closed:
        errors.append("Unclosed Markdown code fence")
    for label in sorted(set(LINK.findall(body) + HTML_LINK.findall(body))):
        parsed = urlsplit(label)
        if parsed.scheme or parsed.netloc:
            continue
        path = unquote(parsed.path)
        target = (document.parent / path).resolve() if path else document.resolve()
        if not target.is_relative_to(root):
            errors.append(f"Path escapes checkout: {label}")
            continue
        if not target.exists():
            errors.append(f"Missing local target: {label}")
            continue
        if parsed.fragment and target.is_file() and target.suffix.lower() == ".md":
            fragment = unquote(parsed.fragment)
            if fragment not in anchors(target.read_text(encoding="utf-8-sig")):
                errors.append(f"Missing Markdown anchor: {label}")
    return errors

def main() -> int:
    root = Path(__file__).resolve().parents[1]
    tracked = subprocess.check_output(["git", "ls-files"], text=True, cwd=root).splitlines()
    documents = [
        root / p for p in tracked
        if p.lower().endswith(".md") and not p.startswith("third_party/")
        and not p.startswith(("docs/APACHE-", "docs/LEGACY-MIT-"))
    ]
    # Include newly created root/docs Markdown files in local pre-commit checks.
    documents.extend(root.glob("*.md"))
    documents.extend((root / "docs").rglob("*.md"))
    documents = sorted(set(documents))
    documents = [p for p in documents if p.is_file() and not p.name.startswith(("APACHE-", "LEGACY-MIT-"))]
    failures = 0
    for document in documents:
        for error in document_errors(root, document):
            failures += 1
            print(f"{document.relative_to(root)}: {error}", file=sys.stderr)
    print(f"Checked {len(documents)} Markdown documents; {failures} local link/fence errors.")
    return int(bool(failures))

if __name__ == "__main__":
    raise SystemExit(main())
