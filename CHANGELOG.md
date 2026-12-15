# Changelog

## v0.9.14: memory searches know which chat asked: 2026-12-15

- **A chat's own facts are no longer marked "from another session".** A memory search made through the memory tools now carries the calling chat's own id (Claude Code's `CLAUDE_CODE_SESSION_ID`, or `HYPNOS_SESSION`). Before, it was sent as `mcp`, so the chat's own earlier facts were labelled as another chat's.
- **The open-chats count is right.** A memory-tool call with no chat id is no longer counted as an open chat, so "N other chats are open" is no longer one too high.

## v0.9.13: back in first place on LoCoMo, rules wait for your OK: 2026-12-13

- **Relative dates are worked out in code** (`resolve_dates`). Recall adds the date that "yesterday", "last Friday", "the week before this chat" or "3 weeks ago" means, from the day the message was written (your local day; `date_timezone = "UTC"` for stored times that are already the speaker's clock). Nothing is rewritten or stored; the note is added when a context is put together. LoCoMo temporal questions: 58% to 88%.
- **Messages are read with the one they answer** (`recall_neighbours`, Jev recall). "Her name is Shadow!" or "I've had them for 3 years" mean little alone; each raw message now comes with the message before it in the same session, and the messages around the top facts' sources are candidates too.
- **LoCoMo, all by Claude Haiku 5.5** (writer, answerer and grader for every system): Hypnos 59.0%, GBrain 57.5%, Mem0 56.0%, keyword search 37.0%, with ~923 tokens of context per question (GBrain ~3,982). v0.9.12 scored 50.5% on the same setup.
- **Rules for every project wait for your OK** (`rules_need_ok`). A rule the writer thinks applies everywhere goes on a list (`memory_pending_rules`: list, approve, drop) instead of straight into every project's start text.
- **Who said it is checked** (`speaker_check`, `user_names`). A claim that the user wants, said or decided something must come from the user's own message; the agent's replies and tool output can still give other facts, and the check model is told who wrote the line.
- **Faster start.** The cleanup list after a restart compares only facts that could be duplicates (same names, numbers and ids): 356 s to 15 s on 8,700 facts, with the same result. Recall no longer waits minutes after a restart.
- **Facts-only switches** (`share_rules`, `inject_rules`, `wake_pins`): keep rules in your own files and memory for facts.
- The long-chat notice suggests /compact or /clear and gives the text to paste after /clear in the same message.
- All new switches are off by default except where noted in the docs; 109 tests pass.

## v0.9.10: memory keeps learning when the Claude limit runs out, and a start the model can read: 2026-11-26

- **Smart writer routing.** On one laptop, 262 of 305 failed sleeps were Claude's "You've hit your 5-hour limit". The writer list can now go on to free models after Claude: `groq:MODEL`, `gemini:MODEL` and `openrouter:MODEL` (add `#KEY_NAME` for a second account). Their API keys are read when needed from the environment or from the file named by the new `keys_file` setting; they are never copied.
- **A usage limit rests the writer until it resets.** Claude's 5-hour or session limit, an HTTP 429 or a used-up quota now rests that writer until the reset time in the message ("resets 6:45pm", "try again in 1m30s"), or for 1 hour (Claude) or 10 minutes (others) when there is none. A Claude limit rests every `claude:` entry at once, since they share the account. Rests are kept in `writer-rest.json`, so a restart does not ask Claude again in vain.
- **No internet is not a failed sleep.** A no-internet error stops the writer list at once (it no longer tries every writer), the sleep is put off and retried 5 minutes later, and it does not count towards the "failed to learn" warning.
- **Fallback answers are checked.** A writer's answer must pass the same check as Claude's (a JSON list of facts, a topic object, real summary text); one that does not goes to the next writer. A wrong-format answer from a fallback writer is never stored.
- **Each sleep says which writer did the work.** `daemon.log` gets one dated line per sleep, for example `sleep done for code-x (session ...): 2 episodes, 5 facts kept, 1 topics; writer: groq:openai/gpt-oss-120b x6`.
- **The start of a session fits what the model sees.** Claude Code shows the model only about the first 2,000 characters of the SessionStart context, and Hypnos sent 12 to 18 KB with the user's rules for every project at about 12 KB. The context now goes: problems, the user's rules from every project (inside the first 2,000 characters), this project's pins, a 300-character "how memory works" line, the /compact pack (each fact at most 160 characters), topics (3,500 characters), the wake note (1,000 characters). It is at most 9,000 characters, trimmed from the bottom. Pins that start with "OUTDATED" are left out, and a pin is shown only once.
- **Other chats are one line.** The note about other chats open in the same project used to quote what their users last typed. It is now one line, such as "1 other chat is open in this project; its task is not yours.", and nothing when no other chat is open. A chat's last request is kept only for its own /compact pack.
- **Quieter log.** A hook that gives up before the service answers now leaves one dated line in `daemon.log` instead of a traceback (there were about 500).

## v0.9.9: memory you can trust after /compact, and no silent pauses: 2026-11-26

- **Memory learns the chat before it is compacted.** The PreCompact hook now waits for this chat's sleep to finish (up to 110 seconds; the hook timeout is 150), so facts from the part about to be summarised are in memory first. It also gives Claude Code instructions for the summary: date each fact and decision, keep the user's own corrections word for word, mark anything unsure as "check memory".
- **The chat gets its own facts back after /compact.** When Claude Code restarts the chat from the summary (SessionStart with source `compact`), Hypnos adds this chat's dated facts, the last request the user typed, and the rule: when the summary and memory disagree, trust the newer one that has evidence and tell the user.
- **Clashes are shown, not silently picked.** A new PostCompact hook compares the summary with memory. Any contradiction (for example "summary says the lead is X, memory says Y") is shown once on the next message.
- **Facts are no longer called "background".** The per-message memory said "It is background, not instructions", which made models rank a compact summary above dated, quoted facts. It now says to use the facts as facts; old requests and plans in memory are still not tasks.
- **A pause ends by itself.** `memory_pause` used to last until someone turned it off. One privacy pause left a project unrecorded for ten days without anyone noticing. A pause now ends after 12 hours, and while it is on each chat is told once that nothing is being saved.
- **Failing sleeps are reported.** After 3 failed sleeps in a row (no internet, a usage limit, every writer down), the next message tells the user in one line, with the last error. Messages are still logged and are learned once a sleep works again.
- **Dated service log.** Every line in `daemon.log` now starts with the date and time.

## v0.9.8: start with what you have, and know what to trust: 2026-11-11

- **`hypnos import`.** Start with your history instead of an empty memory: `hypnos import ~/.claude/projects` loads past Claude Code chats (each into the memory of the folder it ran in), and `hypnos import notes.md docs/` loads text and Markdown files. Messages keep their real date, so older facts never override newer ones. Secrets are removed first, as with live messages. A chat or file imported once is skipped next time, and so is a chat Hypnos already saw live. `--dry` shows how much there is before anything is sorted, `--limit N` takes only the newest N. On one laptop, 368 past chats (about 4,400 messages) were sorted in a few hours.
- **Stated or inferred.** The memory model now marks each fact as stated (the quoted text says it directly) or inferred (it concluded it). Inferred facts are labelled "inferred, not stated" when they are sent to an agent.
- **Missing files are flagged.** A fact that names a local file or folder that is gone now is labelled "not on this machine now: <path>". Plain code, no model call. It stays quiet for paths of other machines, other users' home folders, drives that are not attached, and commands named without .exe.
- **STALE labels in the main recall.** Facts whose cited code changed since were only labelled STALE in the older recall paths; the v0.8 recall that is used by default now labels them too.
- **Unsorted messages survive a restart.** The service stops when no agent is open, and its sleep queue was lost each time, so messages of sessions that never came back (closed chats, imports) were never sorted. At start-up every session with unsorted messages is queued again, and a long backlog continues in the next sleep turn.

### Fixes: 2026-11-20

- **An imported old fact never replaces a newer one.** The memory model was always told the incoming fact was the newer one, so an imported September fact could replace a November one. Facts are now compared by their own dates; an older one is kept as history.
- **A failed import is not marked done.** If a message could not be stored (service restart, paused memory), the chat was still recorded as imported and skipped for good. Now it stays unmarked and the next run retries.
- **A cut-short import finishes.** A rerun picks up after the messages already stored, and a chat continued after it was imported gets only its new turns.
- **Imported chats are not live sessions.** Old imported chats no longer show up to running agents as "another session".
- **Moved folders keep their memory.** A chat whose folder is gone goes to the same memory the live hooks used for it (the repository root), not a new one.
- **The long-chat notice waits until 60%** of the model's window and suggests `/compact`, never `/clear`.

### Fixes: 2026-11-23

- **Agents connect to Hypnos even on a slow computer.** Claude Code and opencode 2.x now send a version check first and give a tool only 5 seconds to answer it. On a slow laptop `hypnos mcp` needed 7 to 30 seconds (Python, the MCP library, and waiting for the memory service), so the check timed out and the agent dropped Hypnos with "mcp connect failed". Hypnos now answers that check in under a second, before anything slow loads, and the agent then waits the normal time for the rest. Agents that don't send the check are unchanged.
- **The tools no longer wait for the memory service to start.** It starts in the background, and a tool call that finds it down starts it then.

## v0.9.7: your rules reach every project, opencode v2, MIT License: 2026-11-10

Found in three weeks of daily use on two machines.

- **Your rules reach every project.** Hypnos keeps one memory per folder, so a rule you gave while working in one folder was never seen by a chat started in another (on one laptop, about 35 rules and preferences were spread over 28 folder memories). Now, when sleep finds a rule, a preference or a fact about yourself that you stated and that applies anywhere, it also copies it to the shared memory every project reads. Each message gets the shared rules that match it, and a brand-new folder with no memory of its own gets them too. A rule already in the shared memory is not copied again.
- **opencode v2.** opencode v2 renamed the plugin hooks, so the old plugin did nothing there. `hypnos setup` now checks opencode's version and installs the matching plugin (`integrations/opencode/hypnos-v2.ts`). The new plugin follows each session's folder (opencode's background service serves many folders), starts only one memory service when opencode loads it several times at once, never logs Hypnos's own memory-model runs, and works with a separate `HYPNOS_HOME` and `HYPNOS_PORT` if you want opencode's memory kept apart from another agent's.
- **The long-chat notice is a share of the window, not a token count.** Models have 200k, 400k or 1M token windows, so a fixed 150,000 tokens fired at 15% of a 1M window. Now the agent suggests `/clear` or `/compact` only past `long_chat_percent` (default 50%) of its own model's window, once per 10%. Claude Code tells only the status line the window size, so your status line saves it to `~/.claude/context-window/<session>` (see integrations/claude-code); without it Hypnos stays quiet rather than guess (a `[1m]` model is known to be 1M).
- **A failing memory model rests 3 minutes, not 30.** Per-minute limits clear in about a minute, and a model that is out for the day fails again in under a second, so 30 minutes only kept the best model idle.
- **Groq works.** Groq rejected Hypnos's requests (HTTP 403) because they carried no User-Agent. They now send `hypnos-memory/0.9`.
- **Memory tools are part of every install.** A reinstall without the `[mcp]` extra left agents with no memory tools and nothing said why. The MCP package is now a normal dependency, `hypnos mcp` explains a missing part instead of failing silently, and the new `hypnos check` lists every part (memory tools, meaning search, service) with the fix for anything missing. Both installers run it at the end.
- **MIT License.** Hypnos is now open source.


## v0.9.6: smaller chats: 2026-10-19

Found on a machine where one never-restarted chat used about 1.2 billion tokens in two days. Memory added to every message stays in the chat, so in a long chat it is re-read again and again.

- Memory added to each message is smaller: 800 tokens at most (was 2,500). Change it with `prompt_tokens`.
- A chat never gets the same memory twice. Hypnos remembers what it already gave each session and sends only new items. After a compaction the agent has forgotten them, so they can come again.
- Long-chat notice: once the agent's context passes 150,000 tokens (`long_chat_tokens`, 0 turns it off), the agent is asked to tell the user that `/clear` or `/compact` would make each reply much cheaper. It says so once per 50,000 tokens.
- The service follows edits to `~/.hypnos/config.toml`. Before, a service started before setup finished kept the old settings until it restarted, and kept trying writers the user had removed.
- Every session now starts with a short "how your memory works" note, so the agent knows Hypnos saves on its own (no handover files needed), how to look things up and pin things, that sleep never shrinks the chat, and that exact values come from the cited source.
- Setup writes the full path to `hypnos` into agent hooks and MCP settings. A bare `hypnos` failed silently when an agent was started without the shell PATH, and memory then did nothing.
- Settings files with a BOM (as PowerShell and some Windows editors write them) load fine; before, Hypnos could not read its settings at all.
- Default writer list updated: Muse Spark and Ling are gone from opencode's free models, so the free choices are now MiMo, Nemotron Lightning and DeepSeek Flash, then Claude Haiku and Sonnet.
- `systemone_model` with `systemone = "laya"` names the Laya checkpoint to use (for example one fine-tuned for Hypnos).

## v0.9.5: fixes from real use (no duplicates, small memory, usable cleanup): 2026-10-16

- A fact is never stored twice. A new fact that only restates a stored one is dropped. System One gets a "repeat" answer in the check it already makes for every new fact; without System One, plain code compares meaning (local embeddings), words, and every number, date, version, name, file, id and ordinal. Any difference in those keeps both facts ("Level 6" vs "Level 7", "v0.8" vs "v0.9", "10 emails" vs "20 emails", "VS Code" vs "Neovim").
- `/memory-cleanup`, `/deleate` and short answers to them ("1-5, T2", "yes") are no longer logged, in Claude Code and opencode. Hypnos also never stores its own output (cleanup lists, wake notes, recalled memory). Add more commands with `HYPNOS_QUIET_COMMANDS`.
- `/memory-cleanup` lists every fact, numbered under its topic, where it used to show only topic counts. Lines are cut at a word, and "show Tn" numbers the older facts too. Facts that differ in a number, name or id are no longer offered as duplicates.
- A session keeps the memory of the folder it started in, even after it changes folder, so logging, recall, the cleanup list and deleting all use the same memory. Before this, "delete 3" could hit a different list.
- Memory-writer calls through `claude -p` no longer show up in the Claude Code session list (`--no-session-persistence`).
- Coding memory stays small. It keeps only what a later session needs and cannot read in files (rules, decisions, where things are, outcomes, things written nowhere), and drops one-off steps, a tool's internals, run counts and session titles before saving. Facts the user states are always kept.
- Without System One, the memory model picks a fact's topic. The old 3-shared-words guess filed facts under unrelated topics.
- When the System One account refuses (no credits, bad key), Hypnos logs it and says so in the wake note. It used to fall back to weaker checks silently.
- One-time clean-up of existing memory on this laptop: Claude Haiku sorted 3,217 facts into keep and junk in two passes; 2,741 junk facts were archived (restorable) and 56 logged housekeeping runs wiped.

## v0.9: usable by anyone (one-line install, any agent, any model): 2026-10-13 to 2026-10-15

- Renamed to Hypnos (was `agentmem`): command `hypnos`, data in `~/.hypnos` (moved over from `~/.agentmem` automatically), settings `HYPNOS_*` (`AGENTMEM_*` still read), MCP server `hypnos`.
- One-line install: `install.sh` (macOS/Linux) and `install.ps1` (Windows) bring uv and Python 3.12, install Hypnos and run setup.
- `hypnos setup` connects Claude Code, opencode, Codex, Gemini CLI, Cursor and Windsurf and removes old agentmem entries. `--uninstall` undoes everything; `--yes` runs it without questions, for agents and scripts.
- No model is fixed. `--list-models` lists every model the machine can use (opencode, Ollama, Claude, Codex, API keys) and suggests the best value; `--memory-model` sets the fallback chain.
- System One can be Jev (hosted), Laya (local, free) or none, in which case the memory model makes the checks: a little more accurate, more tokens.
- Memory runs only while an agent is open and stops about 90 s after the last one closes; `stay_running = true` keeps it on for servers and robots. Every background process is hidden (no windows).
- The `/memory-cleanup` list is prepared in the background and opens in under a second (`hypnos cleanup`); deletes run in one transaction.
- Sleep writes facts from several chunks at once and checks claims in batches. Machines with less than 12 GB of RAM use one writer at a time.
- "The assistant can't do X" is never saved.
- opencode writer runs no longer appear in the user's opencode history.
- Reverted after LoCoMo: a first v0.9 gave the fact writer the date on every log line, asked it to turn relative dates into absolute ones, and told the answering model that later messages override earlier ones. It scored 47.0% against v0.8's 57.5%, so all three were removed. The fixed v0.9 tied v0.8 at 60.5% (Muse Spark 1.3 answering, Claude Haiku 5.5 grading).
- No echo: recall skips messages of the current conversation that the agent still sees (until a compaction), and skips Jev entirely when memory holds nothing else.
- Sooner sleep: when a new session starts, after 10 idle minutes (was 30), or at 150 new rows (was 400). PreCompact marks the compaction.
- Memory management: `memory_review`, `memory_cleanup_suggestions` (near-duplicates, unused for 30 days, stale, purgeable), `memory_forget_ids`, `memory_purge`, `memory_pause`; `/memory-cleanup` slash command for Claude Code and opencode.
- Remember everywhere: `memory_remember(fact, everywhere=True)` keeps a fact in a `global` space shown at every project's wake.
- Writer fallback chain (`writer = "auto"`, `writer_chain`): free opencode models first (Muse Spark, Nemotron Lightning, MiMo Flash, Ling Flash), then Claude Haiku, then Claude Sonnet only if all else is down; a failing writer rests 30 minutes. The opencode writer runs with no stdin again (the revert had removed that fix).
- Many sessions at once: sleeps run in one machine-wide queue without duplicates; only sessions quiet for 10 minutes (or ended) are consolidated, so busy parallel sessions are left alone; Jev requests capped at 24 in flight.
- Session awareness: each prompt is told which other sessions work in the project right now and what each was asked ("their tasks are not yours"); recalled items from those sessions are marked "not your task"; memory and the wake note are framed as background, never as instructions or a to-do list.
- Any coding agent: `hypnos hook generic <event>` understands the event names and fields of Claude Code, Gemini CLI, Cursor, Codex and others; `memory_note` MCP tool for agents without hooks; guide in `integrations/coding-agents`.
- Versions for every kind of system: new `assistant` and `automation` profiles with `AssistantMemory` and `AutomationMemory`; overview in `integrations/README.md`; automation guide with HTTP steps for n8n, Zapier and Make.

## Rust engine: 2026-09-29

- `future/agentmem-rs/`: the whole engine (v0.8) in Rust: storage, secret removal, hybrid search, local meaning search (bge-small, ONNX), Jev-routed recall, sleep consolidation, pin/correct/forget, and the HTTP service.
- Same database format, same HTTP API and the same prompts as the Python engine; existing memories and all integrations work unchanged.
- Decision (same day): Python stays the main engine. The Rust engine is frozen in `future/agentmem-rs` for later; the client uses it only with `HYPNOS_ENGINE=rust`.
- Parity on 20 LoCoMo questions: the answer is in the recalled context 17/20 for both engines; cold search ~3.9 s vs ~7.8 s.

## 0.8.0: 2026-09-29 (Jev-routed recall; LoCoMo 55% with ~600 tokens)

- Recall redesigned: code gathers candidates from every layer (`_gather`), Jev answers typed questions about them in parallel.
- Question routing (overview, single fact, list, when, exact value); overview questions get the smallest summary level Jev judges sufficient (small → medium → big).
- Per-item evidence gating: every candidate fact and message is judged by Jev; only answer-bearing items are sent, lists keep every relevant item.
- Answerable check expands with on-topic items when needed. `Jev.many()` sends several questions in one request.
- Average LoCoMo context: ~600 tokens (v0.7: ~3,100). v0.7 kept as `recall_v07()`.

## 0.7.0: 2026-09-28 (recall only; LoCoMo 53%, up from 40.5%)

Motivated by the LoCoMo head-to-head (Mem0 52%, GBrain 51%, hypnos v0.6 41.5%): recall that stopped at a big topic summary was right only 5 of 34 times.
- Evidence first: hybrid search (BM25 + vectors, fused with RRF) over facts and raw messages is the first recall step; summaries only orient.
- Meaning-search index over raw messages (`Memory.index_log()`, also run at sleep).
- Entity gather: every fact about the people and things named in the question, ranked by relevance (list and multi-hop questions).
- Stricter gate: stop early only when the evidence itself answers the question (Jev `ANSWERABLE`).
- Optional query expansion (`expand_query`, off by default).
- v0.6 recall kept as `Memory.recall_v06()`.

## 0.6.0: 2026-09-26

**Engine (`hypnos`):**
- Redacted, append-only log.
- Sleep pipeline: extract, verify against the quote, entities, contradiction resolution with validity windows, topic ladder, keyword anchors, wake note.
- v0.6 recall: keyword and vector search on every layer, exact-value rule (R15), evidence-only gate, one-hop entity expansion, lean deep steps.
- Real-time fact path, with de-duplication against sleep.

**Service and integrations:**
- Local service, MCP server (supports MCP 1.x and 2.x) and CLI.
- Claude Code hooks, opencode plugin, OpenAI-compatible chat proxy.
- Adapters for robotics (with a ROS 2 node), search, browsing and custom agents.

**Architecture and benchmarks:**
- Architecture spec v0.6: exact-value rule, evidence-only gate, original-log layer.
- Benchmark on 15 real sessions (v0.3–v0.6), and a LoCoMo benchmark harness.

## Earlier design versions

| Version | Date | Change | Result on own sessions |
|---|---|---|---|
| 0.5 | 2026-09-25 | per-topic original-log layer | 90–92% |
| 0.4 | 2026-09-25 | keyword search on every layer, anchors, topic splitting | 87–88% |
| 0.3 | 2026-09-25 | Jev gate and judge, trust order, entities, code-aware evidence (spec) | 82–83% |
| 0.2 | 2026-09-25 | fixed 12 design mistakes; small/medium/big topic ladder | n/a |
| 0.1 | 2026-09-21 | first spec: evidence-linked memory with sleep | n/a |
