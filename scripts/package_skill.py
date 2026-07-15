#!/usr/bin/env python3
"""Validate and package the distributable skill without benchmark artifacts."""

from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = [
    ROOT / "SKILL.md",
    ROOT / "LICENSE",
    ROOT / "NOTICE.md",
    ROOT / "SOURCES.md",
    ROOT / "THIRD_PARTY_LICENSES.md",
]
REFERENCE_FILES = sorted((ROOT / "references").glob("*.md"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--check", action="store_true")
    return parser.parse_args()


def validate() -> tuple[str, str]:
    missing = [str(path.relative_to(ROOT)) for path in REQUIRED_FILES if not path.is_file()]
    if missing:
        raise ValueError(f"missing required files: {', '.join(missing)}")
    if not REFERENCE_FILES:
        raise ValueError("references/ has no Markdown files")
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    frontmatter = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not frontmatter:
        raise ValueError("SKILL.md has invalid YAML frontmatter boundaries")
    name_match = re.search(r"^name:\s*([a-z0-9-]+)\s*$", frontmatter.group(1), re.MULTILINE)
    version_match = re.search(r"^\s+version:\s*([0-9]+\.[0-9]+\.[0-9]+)\s*$", frontmatter.group(1), re.MULTILINE)
    if not name_match or not version_match:
        raise ValueError("SKILL.md must contain a kebab-case name and semantic version")
    for link in re.findall(r"\]\((\./references/[^)]+)\)", text):
        target = ROOT / link.removeprefix("./")
        if not target.is_file():
            raise ValueError(f"broken SKILL.md reference: {link}")
    return name_match.group(1), version_match.group(1)


def main() -> int:
    args = parse_args()
    name, version = validate()
    files = REQUIRED_FILES + REFERENCE_FILES
    if args.check:
        print(f"valid: {name} v{version}; {len(REFERENCE_FILES)} reference files")
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    output = args.output / f"{name}-{version}.skill"
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, Path(name) / path.relative_to(ROOT))
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
