#!/usr/bin/env python3
"""Validate internal links and local assets in the generated static site."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import unquote, urlparse

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
REPORTS = ROOT / "reports"


def resolve_local(html_file: Path, value: str) -> Path | None:
    if not value:
        return None
    if value.startswith(("#", "mailto:", "tel:", "data:", "javascript:", "http://", "https://", "//")):
        return None

    parsed = urlparse(value)
    path = unquote(parsed.path)
    target = ((SITE / path.lstrip("/")) if path.startswith("/") else (html_file.parent / path)).resolve()

    if path.endswith("/"):
        target = target / "index.html"
    elif not target.suffix and target.is_dir():
        target = target / "index.html"

    return target


def main() -> int:
    missing = []
    checked = 0
    html_files = sorted(SITE.rglob("*.html"))

    for html_file in html_files:
        soup = BeautifulSoup(html_file.read_text(encoding="utf-8", errors="replace"), "html.parser")
        for tag, attr in (
            ("a", "href"),
            ("img", "src"),
            ("script", "src"),
            ("link", "href"),
            ("source", "src"),
            ("video", "src"),
            ("video", "poster"),
            ("audio", "src"),
        ):
            for node in soup.find_all(tag):
                value = node.get(attr)
                target = resolve_local(html_file, value or "")
                if target is None:
                    continue
                checked += 1
                try:
                    target.relative_to(SITE.resolve())
                except ValueError:
                    missing.append({
                        "source": str(html_file.relative_to(SITE)),
                        "reference": value,
                        "problem": "Reference escapes the site directory",
                    })
                    continue
                if not target.exists():
                    missing.append({
                        "source": str(html_file.relative_to(SITE)),
                        "reference": value,
                        "expected": str(target.relative_to(SITE.resolve())),
                        "problem": "Missing local file",
                    })

    report = {
        "html_files": len(html_files),
        "local_references_checked": checked,
        "missing_count": len(missing),
        "missing": missing,
    }

    REPORTS.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS / "validation.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps(report, indent=2))
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
