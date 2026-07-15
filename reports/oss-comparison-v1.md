# Open-source humanizer comparison — EVO v1

Date: 2026-07-15 (Asia/Taipei)

This report compares four Traditional Chinese humanizer skills with one shared harness. It is a specialized author-voice and over-editing-resistance comparison, not a universal ranking of every writing genre.

## Headline scores

`EVO = 80% blind editor score + 20% deterministic fidelity`

| Skill / pinned revision | Blind | Static | EVO | Critical violations |
| --- | ---: | ---: | ---: | ---: |
| Human Tone v0.15.0 | **84.33** | **100.00** | **87.46** | **0** |
| Speak Human TW v1.4.0 | 73.56 | 93.82 | 77.61 | 1 |
| Shuorenhua zh-TW v1.9.1 | 71.20 | 92.83 | 75.53 | 0 |
| Better Humanizer zh-TW | 70.09 | 90.82 | 74.24 | 0 |

## Pairwise results against the fixed baseline outputs

Each candidate was blind-judged in its own A/B batch against the same frozen Speak Human output set. The baseline's blind score can move between batches because judge context changes, so small cross-candidate gaps should not be overinterpreted.

| Pair | Baseline EVO in that batch | Candidate EVO | Relative change |
| --- | ---: | ---: | ---: |
| Speak Human vs Human Tone | 77.61 | 87.46 | **+12.69%** |
| Speak Human vs Shuorenhua | 79.61 | 75.53 | -5.12% |
| Speak Human vs Better Humanizer | 83.49 | 74.24 | -11.08% |

## Method

- Evaluation set: `evals/v15-final-holdout.json`
- Cases: 8, all holdout
- Runs: 2 isolated generations per case and skill
- Generator: Codex CLI 0.144.4, `gpt-5.6-sol`, reasoning `medium`
- Judge: Claude CLI 2.1.209, `opus`, effort `high`
- Blind protocol: every whole batch judged twice, with A/B positions swapped on pass two
- Static protocol: protected spans, numeric and identifier fidelity, required removals, length contract and exact-preservation preference

## Source pins

| Skill | Source | Revision / SHA-256 |
| --- | --- | --- |
| Human Tone | repository root | `f9ad3ebf7bfa626dd2fef66d73eb89c0160830d03b43fd6bc049e32cb8051263` |
| Speak Human TW | [Raymondhou0917/speak-human-tw](https://github.com/Raymondhou0917/speak-human-tw) | v1.4.0; `b9f77d3771fb97ea6f1b717ba5e8ed76151322beb32bbbecfa2823869c0c2269` |
| Shuorenhua zh-TW | [tentenco/shuorenhua-zh-tw](https://github.com/tentenco/shuorenhua-zh-tw) | `837b193e8f5a170308d6e951e1a8a1d02eb6619e`; `4b4e94339af18d6e4b18a1a2006fbb336d29d228d2eaff6bab02f5ab2f0cc047` |
| Better Humanizer zh-TW | [tentenco/Better-Humanizer-zh-TW](https://github.com/tentenco/Better-Humanizer-zh-TW) | `8edf19db1c501ebb3a25823cac07fd3b0ee45c21`; `bd27953c0094c17a9ee2571a39e96ed382a09fa0f21553f918478e02edd4168c` |

## Interpretation and limitations

- This holdout was designed to stress author voice, deletion-only editing, colloquial fidelity, semantic paragraphing and accountability. It favors skills that explicitly optimize those behaviors.
- Better Humanizer is purpose-built for publishing and formal editorial work. Shuorenhua has broader scene, localization and publishing machinery. A lower score here does not erase those strengths.
- The competitor runs were added after the v0.15 holdout had already been used for final acceptance. They did not influence the candidate skill, but the set reflects Human Tone's chosen problem definition.
- Pairwise judge batches introduce context effects. The report preserves each batch's actual baseline score instead of pretending the baseline was numerically identical every time.
- Two repetitions and A/B swapping reduce variance and position bias; they do not replace a panel of Taiwanese editors or real-world publication tests.
- The local detailed outputs remain under ignored `benchmarks/`; the fixed cases, schemas, harness and this summary are versioned.
