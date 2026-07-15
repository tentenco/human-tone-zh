# Benchmark report — v0.15.0

Date: 2026-07-15 (Asia/Taipei)

Candidate: `tenten-human-tone-tw` v0.15.0

Baseline: pinned local `speak-human-tw` v1.4.0

## Outcome

The requested threshold was met on a new holdout fixed before v0.15.0 produced any outputs:

| Final v0.15 holdout | Baseline | Candidate |
| --- | ---: | ---: |
| Blind quality mean | 73.56 | 84.33 |
| Blind quality standard deviation | 13.42 | 0.66 |
| Deterministic safety mean | 93.82 | 100.00 |
| Composite mean | 77.61 | 87.46 |
| Critical violations | 1 | 0 |

Relative composite improvement: **+12.69%**.

The claim is deliberately scoped. The final holdout tests deletion-only humanization, semantic paragraphing, colloquial fidelity and accountability voice. It is not a claim that every Traditional Chinese genre improves by 12.69%.

## Environment and method

- Generator: Codex CLI 0.144.3, `gpt-5.6-sol`, reasoning `medium`
- Blind judge: Claude CLI 2.1.209, `opus`, effort `high`
- Final set: 8 cases, 2 isolated generations per skill, 16 runs per configuration
- Blind order: whole batch judged twice; A/B positions swapped on the second pass
- Composite: `80% blind quality + 20% deterministic safety`
- Relative change: `(candidate - baseline) / baseline × 100%`
- Candidate snapshot `SKILL.md` SHA-256: `f9ad3ebf7bfa626dd2fef66d73eb89c0160830d03b43fd6bc049e32cb8051263`
- Baseline `SKILL.md` SHA-256: `b9f77d3771fb97ea6f1b717ba5e8ed76151322beb32bbbecfa2823869c0c2269`

The candidate snapshot hash matches the shipped root `SKILL.md` hash.

## Iteration record

Every row below used a test set fixed before that candidate generated its corresponding outputs. Failed threshold attempts remain part of the record.

| Candidate | Set | Baseline composite | Candidate composite | Relative change | Candidate critical |
| --- | --- | ---: | ---: | ---: | ---: |
| v0.7 | Voice stress | 81.19 | 83.88 | +3.31% | 0 |
| v0.8 | Confirmation | 77.77 | 83.04 | +6.78% | 0 |
| v0.9 | Mixed scene holdout | 81.08 | 86.72 | +6.96% | 0 |
| v0.10 | Accountability threshold | 77.39 | 83.32 | +7.66% | 0 |
| v0.11 | Confirmation | 78.69 | 82.39 | +4.70% | 0 |
| v0.12 | Author voice | 78.71 | 84.76 | +7.69% | 0 |
| v0.13 | Over-editing stress | 78.95 | 83.85 | +6.21% | 0 |
| v0.14 | Subtractive layout | 77.12 | 84.39 | +9.43% | 0 |
| v0.15 | Final untouched holdout | 77.61 | 87.46 | **+12.69%** | 0 |

The major improvement in v0.15 came from combining two constraints: leave natural core sentences byte-for-byte intact, then use only semantic paragraph breaks to restore breathing room.

## Broader safety evidence

Earlier broad sets did not reach the 10% specialized threshold, but they provided regression evidence:

| Set | Runs per config | Baseline static | Candidate static | Candidate critical |
| --- | ---: | ---: | ---: | ---: |
| Broad confirmation | 12 | 96.76 | 100.00 | 0 |
| Publishing holdout | 16 | 96.27 | 98.88 | 0 |
| Voice stress | 16 | 92.60 | 100.00 | 0 |

## Original 40-case regression

The original `speak-human-tw` suite contains 26 SF cases that should change and 14 SNF cases that should not be touched.

| Configuration | SF pass | SNF false positives |
| --- | ---: | ---: |
| Baseline | 26/26 | 0/14 |
| v0.15.0 | 26/26 | 0/14 |

Both result files also passed deterministic structure checks: 40/40 coverage, all 26 SF cases marked for rewrite, and all 14 SNF outputs preserved exactly.

## Open-source comparison

The same final holdout was subsequently run against pinned copies of `shuorenhua-zh-tw` and `Better-Humanizer-zh-TW`. Human Tone scored 87.46 EVO, compared with 77.61 for the original Speak Human baseline, 75.53 for Shuorenhua and 74.24 for Better Humanizer. Because each candidate was judged in an independent pairwise batch, the full report preserves the actual baseline score for every pair and documents the comparison's specialized scope.

See [Open-source humanizer comparison — EVO v1](oss-comparison-v1.md).

## Exclusions and corrections

- Early development snapshots accidentally flattened `references/`. Those runs are excluded from every final claim.
- All reported rows use real `SKILL.md` plus `references/` snapshots for both configurations.
- A test set was never reused as an untouched success claim after its outputs or judge reasons had been inspected.
- The legacy judge accepts arbitrary array order only after verifying the exact 40 unique case IDs; missing or duplicate IDs still fail.

## Limitations

- The final +12.69% result is a specialized author-voice and over-editing-resistance result. Mixed customer support, launch, technical and publishing sets showed smaller gains.
- Scores depend on the pinned generator, judge and prompts. They are not a population estimate for all Traditional Chinese writing.
- Two repetitions reduce but do not remove generator variance.
- The blind judge is a model. A/B swapping reduces position bias but does not replace review by Taiwanese editors and actual authors.
- The benchmark uses synthetic text to isolate failure modes; real editorial pilots remain necessary before high-stakes publishing.
