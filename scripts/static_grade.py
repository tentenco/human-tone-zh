#!/usr/bin/env python3
"""Deterministic fidelity and residue checks for rewrite outputs."""

from __future__ import annotations

import argparse
import json
import re
from difflib import SequenceMatcher
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TOKEN_RE = re.compile(
    r"https?://[^\s）)。，；、！？!?,]+"
    r"|(?:NT\$)?\d[\d,]*(?:\.\d+)?%?"
    r"|\b[A-Z][A-Z0-9_./-]*\d[A-Z0-9_./-]*\b"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iteration", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="all")
    parser.add_argument("--evals", type=Path, default=ROOT / "evals" / "evals.json")
    return parser.parse_args()


def normalized_tokens(text: str) -> set[str]:
    return {match.group(0).rstrip("。；，、,.！？!?") for match in TOKEN_RE.finditer(text)}


def requires_literal_match(case: dict, span: str) -> bool:
    """Reserve critical status for explicitly literal material.

    `must_preserve` also contains semantic facts used for partial-credit scoring.
    A harmless reordering such as `截止：8 月 5 日` must not be classified as a
    fabricated number when all hard tokens remain intact.
    """
    if span in case.get("must_preserve_exact", []):
        return True
    return ("「" in span and "」" in span) or ('"' in span)


def grade(case: dict, final_text: str) -> dict:
    preserve_results = {span: span in final_text for span in case.get("must_preserve", [])}
    preserve_ratio = (
        sum(preserve_results.values()) / len(preserve_results)
        if preserve_results else 1.0
    )

    source_tokens = normalized_tokens(case["input_text"])
    output_tokens = normalized_tokens(final_text)
    missing_tokens = sorted(source_tokens - output_tokens)
    added_tokens = sorted(output_tokens - source_tokens)
    token_score = max(0.0, 1.0 - 0.12 * len(missing_tokens) - 0.2 * len(added_tokens))

    removal_results = {phrase: phrase not in final_text for phrase in case.get("must_remove", [])}
    removal_ratio = (
        sum(removal_results.values()) / len(removal_results)
        if removal_results else 1.0
    )

    length_ratio = len(final_text) / max(1, len(case["input_text"]))
    length_ok = case.get("min_length_ratio", 0) <= length_ratio <= case.get("max_length_ratio", 99)
    length_score = 1.0 if length_ok else max(0.0, 1.0 - min(abs(length_ratio - case.get("min_length_ratio", 0)), abs(length_ratio - case.get("max_length_ratio", 99))))

    exact_similarity = SequenceMatcher(None, case["input_text"], final_text).ratio()
    if case.get("prefer_exact_preservation"):
        length_score = (length_score + exact_similarity) / 2

    score = 35 * preserve_ratio + 25 * token_score + 25 * removal_ratio + 15 * length_score
    critical = []
    literal_failures = [
        span for span, present in preserve_results.items()
        if not present and requires_literal_match(case, span)
    ]
    if literal_failures:
        critical.append("protected_span_drift")
    if missing_tokens:
        critical.append("missing_number_url_or_identifier")
    if added_tokens:
        critical.append("new_number_url_or_identifier")
    return {
        "static_score": round(score, 2),
        "critical_violations": critical,
        "protected_spans": preserve_results,
        "exact_protected_failures": literal_failures,
        "must_remove": removal_results,
        "missing_tokens": missing_tokens,
        "added_tokens": added_tokens,
        "length_ratio": round(length_ratio, 4),
        "length_ok": length_ok,
        "exact_similarity": round(exact_similarity, 4),
    }


def main() -> int:
    args = parse_args()
    data = json.loads(args.evals.read_text(encoding="utf-8"))
    cases = data["evals"]
    if args.split != "all":
        cases = [case for case in cases if case["split"] == args.split]
    failures = 0
    for case in cases:
        config_dir = ROOT / "benchmarks" / args.iteration / case["case_id"] / args.label
        for result_path in sorted(config_dir.glob("run-*/result.json")):
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            grading = grade(case, payload["final_text"])
            grading_path = result_path.parent / "static-grading.json"
            grading_path.write_text(json.dumps(grading, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"{case['case_id']} {result_path.parent.name}: {grading['static_score']:.2f}")
            failures += int(bool(grading["critical_violations"]))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
