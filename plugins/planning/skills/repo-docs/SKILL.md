---
name: repo-docs
description: Launch the coding layer's repo-docs audit in T3 and report back. Audits project docs, instructions (AGENTS, cowork, gates, code-path), planning skills, coding skills and the planning-to-coding contract for errors, ambiguity, drift, usage cost and improvements. Report only. Use when the user asks to audit docs, instructions or skills, for one project or the whole system. Replaces project-doc-audit and project-system-audit (retired 1202).
---

# Repo docs (planning launcher)

The audit itself runs in the coding layer (`~/code/shared/coding/skills/repo-docs`), in T3, so it does not spend the Claude plan. This session only launches it, waits without tokens, and reviews the report with the user.

## Steps

1. **Scope.** From the request, pick the arguments `repo-docs` supports: `project <name>` for one project's docs, `phase <4-8>` for one layer (4 project docs, 5 instructions, 6 planning skills, 7 coding skills, 8 cross-layer), or none for everything. Ask if unclear.
2. **Pair.** Ask the user which pair to use (default, cursor, gpt, claude, agy, anth) with the host's question tool, one button per pair. `default` means T3's own default model, with no pair profile. Read `shared/code-path/model-pairs/<pair>.json`.
3. **Launch** one T3 thread in the `shared` project (`962551b0-1d62-423d-b0fb-c7e2afb9fe2e`) with the profile's `parent.modelSelection` exactly as written. First message: `/repo-docs <arguments>` plus the RESULT.md line from create-handoffs step 9, with `<batch folder>` set to the run folder the skill names. Report the thread ID and model.
4. **Wait and resolve** exactly as create-handoffs steps 9-10: background wait loop on RESULT.md, one start check after 90 seconds, never `t3_thread_wait`.
5. **Review.** When RESULT.md says DONE, read the report's summary and REVISE/ASK rows, not every OK row. Present to the user: counts by verdict, then each ASK as a decision, then the REVISE rows grouped by file. Proposed fixes are applied only when the user approves them: planning-layer files directly when small, coding-layer files through create-handoffs.
