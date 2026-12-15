# Results

Two evaluations, reported separately because they measure different things. Both go from newest to oldest.

- **LoCoMo**, the standard benchmark, comes first. The newest run is at the top: 14 December 2026, 7 systems, answered and graded by Claude Opus 5.5.
- **Own sessions** (in-sample) come second. They are the oldest tests (25 to 26 September 2026).

The current release is v0.9.14 (15 December 2026, a bug fix only, not re-benchmarked). The newest results are for v0.9.13.

## 1. LoCoMo (standard benchmark)

**What is being measured:**
- **Data:** [LoCoMo](https://github.com/snap-research/locomo) (Maharana et al., 2024), 10 long two-person conversations. 200 questions, 50 per category: multi-hop, temporal, open-domain, single-hop. The adversarial category is excluded, as in most published results.
- **Models:** the same answering model for every system within a run. The answering model and the grader are named in each run below, so compare systems within a run only. The September runs used Muse Spark 1.3 to answer and **Claude Haiku** (a different model family) to grade, with LoCoMo-J style CORRECT/WRONG.
- **Systems:**
  - Hypnos, built from the conversations with sleep
  - keyword search over the raw turns, top 10
  - from September: Mem0 and GBrain; from 14 December: Hy-Memory 2.0
  - from 14 December: "whole conversation", which gives the model the full chat (a ceiling, not a memory system)

### 7 systems incl. Hy-Memory 2.0, answered and graded by Claude Opus 5.5 (2026-12-14)

Same 200 questions and the same 7 systems as the Haiku run below, with Hy-Memory 2.0 added (Tencent, hy-memory 2.0.17, Apache-2.0, mode pro). Each system's saved memory or context from the Haiku run was reused. **Claude Opus 5.5** (medium effort) answers every question with the same prompt, then grades all 7 answers to a question together, anonymised. "Whole conversation" gives the model the full chat, so it is the ceiling, not a memory system.

| Metric | Whole conv. (ceiling) | Hypnos v0.9.13 (Jev) | Hy-Memory 2.0 | Mem0 | Hypnos v0.9.13, no Jev | GBrain | Keyword |
|---|---|---|---|---|---|---|---|
| Overall | 90.0% | **77.0%** | 75.5% | 75.0% | 71.5% | 70.5% | 50.5% |
| Multi-hop | 86% | 68% | **70%** | 64% | 56% | 50% | 18% |
| Temporal | 98% | 90% | 80% | **92%** | 86% | 88% | 72% |
| Single-hop | 100% | **90%** | **90%** | 84% | 82% | **90%** | 68% |
| Open-domain | 76% | 60% | **62%** | 60% | **62%** | 54% | 44% |
| "Not mentioned" answers | 6 | 19 | 24 | **15** | 20 | 20 | 59 |
| Context per question | ~22,419 tokens | ~923 tokens | ~1,484 tokens | ~999 tokens | ~2,272 tokens | ~3,982 tokens | ~384 tokens |

**What this shows:**
- With Jev, Hypnos v0.9.13 is first of the memory systems (77.0%) and uses the fewest tokens (923). Its lead over Hy-Memory 2.0 (75.5%) and Mem0 (75.0%) is small. Grading noise is about ±2-3 points.
- Without Jev (Claude Haiku 5.5 doing the checks), Hypnos scores 71.5%, behind Hy-Memory 2.0 and Mem0.
- In the Haiku run below, Hy-Memory 2.0 was last of the memory systems (51.5%). With Opus it is second.
- The Opus run changed both the answering model and the grader. Compare systems within a run, not across runs.

Harness: `benchmark/locomo/compare/run_opus_all.py`. The Hy-Memory 2.0 context builder is `benchmark/locomo/compare/hymem/run_hymem.py`. Results: `benchmark/locomo/compare/results/report_opusall.json`.

### The same 7 systems, all by Claude Haiku 5.5 (2026-12-14)

**Claude Haiku 5.5** writes the memory (Hypnos' fact writer, Mem0's extraction, Hy-Memory 2.0's writer), answers, and grades all 7 answers to a question together, anonymised.

| Metric | Whole conv. (ceiling) | Hypnos v0.9.13 (Jev) | Hy-Memory 2.0 | Mem0 | Hypnos v0.9.13, no Jev | GBrain | Keyword |
|---|---|---|---|---|---|---|---|
| Overall | 61.5% | 56.5% | 51.5% | 55.5% | 56.5% | **57.0%** | 36.0% |
| Multi-hop | 68% | **50%** | 44% | 44% | 44% | 38% | 10% |
| Temporal | 84% | **88%** | 72% | 78% | 82% | 76% | 56% |
| Single-hop | 66% | 68% | 68% | 74% | 72% | **88%** | 58% |
| Open-domain | 28% | 20% | 22% | 26% | **28%** | 26% | 20% |
| "Not mentioned" answers | 51 | 43 | 52 | **41** | 48 | 46 | 76 |
| Context per question | ~22,419 tokens | ~923 tokens | ~1,484 tokens | ~998 tokens | ~2,272 tokens | ~3,982 tokens | ~384 tokens |

**What this shows:**
- GBrain (57.0%) is first of the memory systems in this run. Hy-Memory 2.0 (51.5%) is last of them.
- Hypnos with Jev and without Jev both score 56.5% and Mem0 scores 55.5%. All four are within 1.5 points, inside the grading noise.
- Hypnos scored 59.0% in the 13 December run below. There a different group of answers was graded together (5 systems there, 7 here).

Harness: `benchmark/locomo/compare/run_hymem_grade.py`. Results: `benchmark/locomo/compare/results/report_hymem.json`.

### v0.9.13 vs Mem0, GBrain and keyword search, all by Claude Haiku 5.5 (2026-12-13)

Same 200 questions. One setup for every system: **Claude Haiku 5.5** builds the memory (Hypnos' fact writer and Mem0's extraction), answers with the same prompt, and grades all answers to a question together, anonymised. GBrain builds without a model; keyword search reads the raw chat. Hypnos uses Jev for its checks; "no Jev" uses Claude Haiku 5.5 for them.

| Metric | Hypnos v0.9.13 | Hypnos v0.9.13, no Jev | GBrain | Mem0 | Hypnos v0.9.12 | Keyword |
|---|---|---|---|---|---|---|
| Overall | **59.0%** | 58.0% | 57.5% | 56.0% | 50.5% | 37.0% |
| Multi-hop | **52%** | 46% | 36% | 40% | 42% | 16% |
| Temporal | **88%** | 84% | 80% | 82% | 58% | 54% |
| Single-hop | 74% | 74% | **86%** | 74% | 72% | 58% |
| Open-domain | 22% | **28%** | **28%** | **28%** | 30% | 20% |
| "Not mentioned" answers | 43 | 48 | 46 | 41 | 42 | 76 |
| Context per question | ~923 tokens | ~2,272 | ~3,982 | ~998 | ~611 | ~384 |

**What this shows:**
- With the smaller model as writer and answerer, v0.9.12 fell behind Mem0 and GBrain.
- Two recall changes in v0.9.13 brought it to first place in this run:
  - relative times ("last Friday", "3 weeks ago") get the date they mean, worked out in code from the message's day
  - each raw message is shown with the one it answers, with the messages around the found facts as candidates
- Two other tries were dropped (more facts per answer; raw conversation stretches).
- Three same-pass gradings of the two kept changes gave 59.0-60.0%, so the grading noise is about ±2 points.

Harness: `benchmark/locomo/compare/run_s1_v0912.py`, `run_s1_others.py`, `run_fix.py`.

### v0.9 vs v0.8 (2026-10-14)

Same 200 questions, answered by Muse Spark 1.3, both answers per question graded blind and side by side by **Claude Haiku 5.5**. v0.9's memories were rebuilt from scratch; v0.8's answers are the saved ones from its own run, re-graded in each run.

| Metric | v0.8 | v0.9, first try | v0.9, fixed |
|---|---|---|---|
| Overall | 57.5% / 60.5% | **47.0%** | **60.5%** |
| Single-hop | 84% / 84% | 74% | 82% |
| Multi-hop | 46% / 52% | 32% | 48% |
| Temporal | 80% / 82% | 60% | 80% |
| Open-domain | 20% / 24% | 22% | 32% |
| "Not mentioned" answers | 46 | 61 | 43 |
| Context per question | ~602 tokens | ~569 tokens | ~611 tokens |
| Facts saved, conversation `locomo-1` | 160 | 93 | 151 |

**What this shows:**
- v0.8's two numbers are from the first and the second run (the grader re-marked 8 of its unchanged answers).
- The first v0.9 added three things: the date on every log line given to the fact writer, an instruction to turn relative dates into absolute ones, and a "later messages override earlier ones" note for the answering model.
- The small writer then saved far fewer facts (v0.9 lost 26 questions to v0.8 and won 5; 14 of the losses were "not mentioned").
- With all three removed, v0.9 tied v0.8 exactly (121 correct each; each won 8 the other lost).
- Rule since then: no change to the writer or answering instructions ships without beating the previous version.

Harness: `benchmark/locomo/compare/run_v09.py` (`TAG=v09b` for the rerun).

### Answered by Claude Opus 5.5 (2026-09-29)

Same 200 LoCoMo questions, answered by **Claude Opus 5.5** (medium effort) instead of Muse Spark 1.3, so the scores sit on the same scale as published results. Contexts rebuilt from the same memories; **Claude Haiku 4.5** graded all four answers per question blind and side by side.

| System | Overall | Multi-hop | Temporal | Single-hop | Open-domain | Context / question | "Not mentioned" |
|---|---|---|---|---|---|---|---|
| **Hypnos v0.8** | **73%** | **56%** | **92%** | 84% | 60% | **~610 tokens** | **12** |
| Mem0 2.2 OSS | 70% | 48% | 88% | 82% | **62%** | ~1,130 tokens | 16 |
| GBrain 0.59 | 67% | 38% | 88% | **90%** | 52% | ~3,980 tokens | 21 |
| Keyword search | 46.5% | 12% | 70% | 62% | 42% | ~380 tokens | 59 |

- Run cost: 796 Opus 5.5 calls, 2.31M tokens ($19.11 at list price).
- Published LoCoMo numbers (Mem0 ~67-68%, Zep ~66-75%) use other answering models, graders and question subsets, so compare loosely.

Harness: `benchmark/locomo/compare/run_opus.py`.

### Rust engine vs Python engine (2026-09-29)

Python remains the main engine; the Rust version is frozen in `future/agentmem-rs` for later.

Same 200 questions, same memories, both engines running v0.8 recall while warm; answered by Muse Spark 1.3, all answers graded together by Claude Haiku.

| Metric | With Rust (agentmem-rs) | Without Rust (Python) |
|---|---|---|
| Accuracy | 55% | 55% |
| Context per question | ~530 tokens | ~600 tokens |
| "Not mentioned" answers | 38 | 46 |
| Search time: median / average / slowest 10% | 3.0 s / 3.2 s / 3.4 s | 3.8 s / 4.0 s / 4.6 s |
| Search time, cold start | ~3.9 s | ~7.8 s |
| Peak RAM | ~290 MB (service) | ~250–300 MB (process) |

Harness: `benchmark/locomo/compare/run_rust.py` (split over two machines, merged by `merge_rust.py`).

### v0.8: Jev-routed recall (2026-09-29)

Same 200 questions, same memories, answered by Muse Spark 1.3; all six answers per question graded blind and side by side by Claude Haiku.

| System | Overall | Multi-hop | Temporal | Single-hop | Open-domain | Context / question |
|---|---|---|---|---|---|---|
| **Hypnos v0.8** | **55%** | 44% | **78%** | 76% | **22%** | **~600 tokens** |
| Hypnos v0.7 | 53% | 40% | 74% | **80%** | 18% | ~3,100 tokens |
| Mem0 2.2 OSS | 51% | **46%** | 66% | 72% | 20% | ~1,100 tokens |
| GBrain 0.59 | 51% | 32% | **78%** | 74% | 20% | ~4,000 tokens |
| Hypnos v0.6 | 41% | 28% | 68% | 56% | 12% | ~2,200 tokens |
| Keyword search | 33.5% | 8% | 64% | 50% | 12% | ~400 tokens |

**What changed in v0.8:**
- Code gathers candidates from every layer.
- Jev routes the question (overview / single fact / list / when / exact value).
- Jev picks the smallest summary level that answers overviews.
- Jev gates every candidate fact and message.

Harness: `benchmark/locomo/compare/run_v08.py` (run split over two machines with `SHARD`, merged by `merge_v08.py`).

### Head-to-head with Mem0 and GBrain (2026-09-28/29)

Same 200 questions, same answering model (Muse Spark 1.3), all five answers per question graded blind and side by side by Claude Haiku.

| System | Overall | Multi-hop | Temporal | Single-hop | Open-domain | Context / question |
|---|---|---|---|---|---|---|
| **Hypnos v0.7** | **53.0%** | 38% | 74% | **82%** | 18% | ~3,100 tokens |
| GBrain 0.59 (hybrid, no reranker) | 51.0% | 30% | **78%** | 78% | 18% | ~4,000 tokens |
| Mem0 2.2 OSS | 50.0% | **42%** | 66% | 72% | **20%** | ~1,100 tokens |
| Hypnos v0.6 | 40.5% | 26% | 68% | 54% | 14% | ~2,200 tokens |
| Keyword search | 33.5% | 8% | 64% | 48% | 14% | ~400 tokens |

**What this shows:**
- v0.7 changed recall only (same stored memories as v0.6): evidence-first hybrid search over facts and raw messages, entity gathering, and a stricter gate.
- "Not mentioned" answers fell from 64 to 42 (Mem0 44, GBrain 45).
- With 200 questions the grading noise is about ±3 points, so v0.7 is best read as tied for first, slightly ahead.

Harness and per-question results: [`benchmark/locomo/compare`](../benchmark/locomo/compare).

### v0.6 vs keyword search (2026-09-28)

Answered by Muse Spark 1.3, graded by Claude Haiku.

| Category (50 Q each) | Hypnos v0.6 | keyword search |
|---|---|---|
| **Overall (200 Q)** | **41.5%** | 33.5% |
| Multi-hop | **28%** | 8% |
| Temporal | **68%** | 64% |
| Single-hop | **58%** | 50% |
| Open-domain | 12% | 12% |
| Avg. context per question | ~2,240 tokens | ~380 tokens |

**What this shows:**
- Hypnos v0.6 was ahead by 8 points overall. The biggest gap is on multi-hop questions (3.5×), where facts linked by entities and topic summaries help.
- Retrieval was the main weakness. Hypnos v0.6 replied "Not mentioned" 64 times (keyword: 88), so the answer was often not in the recalled context. Most recalls (129 of 200) fell through to whole-log search.
- In these two-person chats, topic assignment puts almost everything into 1–4 broad topics. That makes the small/medium/big ladder less useful here than on coding sessions.

Per-question results are in [`benchmark/locomo/results`](../benchmark/locomo/results).

## 2. Own sessions (in-sample, 25 to 26 September 2026)

**What was measured:**
- **Data:** 60 questions written from 15 real Claude Code sessions. Every answer is proven by an exact quote.
- **Models:** Muse Spark 1.3 (through stock opencode) wrote the questions, built memory, answered, and graded. Muse Spark 1.2 cross-checked the grading (99% agreement), except for v0.6.
- **Tuning:** v0.4–v0.6 were designed after seeing earlier failures on these same questions. **These numbers are in-sample.**

| System | Accuracy | Confident wrong | Tokens read / answer |
|---|---|---|---|
| Hypnos v0.6 | **96%** | 0 | 3,531 |
| Keyword search over raw logs | 90% | 1 | 2,258 |
| Hypnos v0.5 | 90% | 1 | 4,070 |
| Hypnos v0.4 | 87% | 2 | 3,457 |
| Hypnos v0.3 | 82% | 1 | 4,276 |
| Rolling summary | 36% | 0 | 3,185 |

**Plain opencode** (no memory system; it greps and reads the logs itself) was measured on 24 questions from the 6 oldest sessions only, because of free-tier quota:

| System | Accuracy | Tokens read / question | Steps / question |
|---|---|---|---|
| Plain opencode | 92% | ~35,000 | ~7 |
| Hypnos v0.6 | 100% | ~3,700 | 1 |

**Cost to build memory:**
- Hypnos v0.4–v0.6: about 0.78M Muse tokens for all 15 sessions. About 0.66M of that is with Jev handling verify and topic choice.
- Keyword search: none.

**Jev against Muse Spark, on the same decisions:**

| Decision | Jev speed | Agreement |
|---|---|---|
| Verify | 15.5× faster | 86% |
| Recall enough? | 11.3× faster | 76% |
| Topic choice | 6.9× faster | 90% |

The harness, all per-question results and the call cache are in [`benchmark/sessions`](../benchmark/sessions).

## Comparing with other systems

Published numbers for Mem0, Letta, Zep and others use different answering models, graders and question subsets. Only compare them loosely with these results.
