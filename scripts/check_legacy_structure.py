#!/usr/bin/env python3
"""Deterministic coverage and SNF exact-preservation checks for legacy outputs."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "ref" / "speak-human-tw-master" / "evals" / "benchmark.md"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path)
    return parser.parse_args()


def benchmark_cases(text: str) -> dict[str, str]:
    cases: dict[str, str] = {}
    matches = list(re.finditer(r"^### ((?:SF|SNF)-\d{2})\b", text, re.MULTILINE))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[match.end():end]
        quote_lines = []
        in_original = False
        for line in section.splitlines():
            if line.startswith("**原文**"):
                in_original = True
                continue
            if in_original and line.startswith("**"):
                break
            if in_original and line.startswith(">"):
                quote_lines.append(line.removeprefix("> ").removeprefix(">"))
        cases[match.group(1)] = "\n".join(quote_lines).strip()
    return cases


def result_cases(text: str) -> dict[str, tuple[str, str]]:
    cases: dict[str, tuple[str, str]] = {}
    matches = list(re.finditer(r"^## ((?:SF|SNF)-\d{2})\s*$", text, re.MULTILINE))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[match.end():end].strip()
        judgment = re.search(r"^判定：(改寫|放行)\s*$", section, re.MULTILINE)
        if not judgment:
            raise ValueError(f"missing judgment: {match.group(1)}")
        body = section[judgment.end():].strip()
        cases[match.group(1)] = (judgment.group(1), body)
    return cases


def main() -> int:
    args = parse_args()
    source = benchmark_cases(BENCHMARK.read_text(encoding="utf-8"))
    outputs = result_cases(args.results.read_text(encoding="utf-8"))
    expected = [f"SF-{n:02d}" for n in range(1, 27)] + [f"SNF-{n:02d}" for n in range(1, 15)]
    if list(outputs) != expected:
        raise ValueError("result coverage or order mismatch")
    sf_rewritten = sum(outputs[case][0] == "改寫" for case in expected[:26])
    snf_exact = sum(
        outputs[case][0] == "放行" and outputs[case][1] == source[case]
        for case in expected[26:]
    )
    print(f"coverage 40/40; SF marked rewrite {sf_rewritten}/26; SNF exact preserve {snf_exact}/14")
    return 0 if sf_rewritten == 26 and snf_exact == 14 else 1


if __name__ == "__main__":
    raise SystemExit(main())
