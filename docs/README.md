# Documentation

Guides, specs and benchmark results for Hypnos. New here? Start with the [main README](../README.md). Want the numbers? Open [RESULTS.md](RESULTS.md).

| Document | What it covers |
|---|---|
| [architecture.html](architecture.html) | The full architecture spec. It covers v0.8, plus rules R16–R18 from v0.9.5 (current version v0.9.14). Inside: layers, the topic ladder, sleep, Jev-routed recall, Jev's 21 typed decisions (G1–G11, J1–J10), rules R1–R18, parameters, test results, and a machine-readable JSON spec. Open it in a browser. |
| [review.html](review.html) | The research write-up: what was kept, changed or dropped from the original idea, the experiment design, and the risks. |
| [benchmarks.html](benchmarks.html) | Every benchmark result on one page, newest first, each naming its answering model and grader (edited by hand since v0.9; `build_benchmarks.py` is retired). |
| [RESULTS.md](RESULTS.md) | All benchmark results, newest first, with how each was measured. The newest is the 14 December 2026 run with 7 systems, answered and graded by Claude Opus 5.5. |
| [PROOF_OF_AUTHORSHIP.md](PROOF_OF_AUTHORSHIP.md) | Timeline, archive.org snapshots and page fingerprints proving authorship and dates. |
| [improvements-for-review.txt](improvements-for-review.txt) | Proposals written on 2026-09-29 (speed, cheaper sleep, v0.9 accuracy). Kept as written. None is listed as built in [CHANGELOG.md](../CHANGELOG.md). C3 (absolute dates) was tried in v0.9 and removed (see [RESULTS.md](RESULTS.md)). |
| [images/](images) | Current share images, newest first: the 14 December run with 7 systems (Claude Opus 5.5), the 13 December run (Claude Haiku 5.5), LoCoMo answered by Claude Opus 5.5 (29 September) and by Muse Spark 1.3; older versions in `images/old/`. |

## Integration guides

They live next to their code, in [`../integrations`](../integrations).
