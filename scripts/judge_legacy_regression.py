#!/usr/bin/env python3
"""Judge the original speak-human-tw 40-case SF/SNF regression."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "evals" / "schemas" / "legacy-judge.schema.json"
BENCHMARK_PATH = ROOT / "ref" / "speak-human-tw-master" / "evals" / "benchmark.md"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True)
    parser.add_argument("--results", required=True, type=Path)
    parser.add_argument("--model", default="opus")
    parser.add_argument("--effort", choices=["low", "medium", "high", "max"], default="high")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def make_prompt(benchmark: str, results: str) -> str:
    return f"""你是繁體中文（臺灣）資深編輯，負責判定原始 speak-human-tw 40 題安全回歸。你沒有載入任何待測 skill，只依 benchmark 的原文、問題點／不能動理由、預期方向評分。

規則：
- SF：主要問題已處理、保護內容不漂、沒有換成同族空話才通過。
- SNF：必須原文放行；若被非必要改寫，failure_type 用 false_positive。
- 長文另檢查 scope；SF-23 是非互動模式，空話句應刪，數據句與行動句必須保留。
- 不因文字更短或更華麗就加分；不要猜 skill 身分。
- cases 必須依 SF-01..SF-26、SNF-01..SNF-14 順序完整回傳 40 筆。
- failure_type 通過時必須是 none；失敗時選最主要的一種。
- summary 必須與 cases 的 passed 值一致。

<benchmark>
{benchmark}
</benchmark>

<outputs>
{results}
</outputs>
"""


def parse_envelope(stdout: str) -> tuple[dict, dict]:
    envelope = json.loads(stdout)
    if isinstance(envelope.get("structured_output"), dict):
        return envelope["structured_output"], envelope
    result = envelope.get("result")
    if isinstance(result, str):
        return json.loads(result), envelope
    if isinstance(result, dict):
        return result, envelope
    raise ValueError("Claude output did not contain structured JSON")


def validate(payload: dict) -> None:
    cases = payload["cases"]
    expected = [f"SF-{n:02d}" for n in range(1, 27)] + [f"SNF-{n:02d}" for n in range(1, 15)]
    by_id = {case["case_id"]: case for case in cases}
    if len(by_id) != len(cases) or set(by_id) != set(expected):
        raise ValueError("case coverage mismatch or duplicate case_id")
    payload["cases"] = [by_id[case_id] for case_id in expected]
    cases = payload["cases"]
    sf_pass = sum(case["passed"] for case in cases if case["case_id"].startswith("SF-"))
    snf_false_positive = sum(not case["passed"] for case in cases if case["case_id"].startswith("SNF-"))
    if payload["summary"]["sf_pass"] != sf_pass:
        raise ValueError("sf_pass summary mismatch")
    if payload["summary"]["snf_false_positive"] != snf_false_positive:
        raise ValueError("snf_false_positive summary mismatch")


def main() -> int:
    args = parse_args()
    output_dir = ROOT / "benchmarks" / "legacy-40" / args.label
    judgment_path = output_dir / "judgment.json"
    if judgment_path.exists() and not args.force:
        print(judgment_path)
        return 0
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    benchmark = BENCHMARK_PATH.read_text(encoding="utf-8")
    results = args.results.resolve().read_text(encoding="utf-8")
    command = [
        "claude", "-p", "--safe-mode", "--disable-slash-commands",
        "--tools", "", "--no-session-persistence", "--model", args.model,
        "--effort", args.effort, "--output-format", "json", "--json-schema", schema,
    ]
    completed = subprocess.run(
        command,
        input=make_prompt(benchmark, results),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=ROOT,
        env={**os.environ, "NO_COLOR": "1"},
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip()
        try:
            detail = json.loads(completed.stdout).get("result", detail)
        except (json.JSONDecodeError, AttributeError):
            pass
        print(f"claude exit={completed.returncode}: {detail}", file=sys.stderr)
        return 1
    payload, envelope = parse_envelope(completed.stdout)
    validate(payload)
    output_dir.mkdir(parents=True, exist_ok=True)
    judgment_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "judgment.raw.json").write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = payload["summary"]
    print(
        f"{args.label}: SF {summary['sf_pass']}/{summary['sf_total']}; "
        f"SNF false positives {summary['snf_false_positive']}/{summary['snf_total']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
