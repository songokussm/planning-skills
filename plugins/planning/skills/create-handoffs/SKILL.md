---
name: create-handoffs
description: Write the task or audit handoff files for a planned batch of code-repo changes, in the shape of shared/code-path/TASK_TEMPLATE.md or AUDIT_TEMPLATE.md, and log the batch. Use when planning is done and the user asks for the handoffs. audit-review and project-cleanup pass their handoffs to this skill.
---

# Create Handoffs

Writes handoff files and one SESSION_LOG line. Does not read project source or file contents, audit, or analyze. Uses Codebase Memory only to find file paths for WRITES and lanes. A subagent may run the path-existence check or other lookups.

## When

Once per planning session, after planning ends, covering every planned code-repo change. A project's code repo is on cvm01 at `~/code/<project>` (see cowork.md, Application code); the old `<project>/app/` folders are archived and must never appear in a handoff. Not for one or two small doc or config edits (apply those directly when asked). Not while blocking questions remain. Exception: an urgent bug is handed off as soon as the user confirms the fix.

## References

`<root>` is the folder that holds the project folders and `shared/`. In one command, read:

- `<root>/shared/code-path/CODE_PATH.md` (save path, folder layout, reserved names, DECISIONS.md, clock rule)
- `<root>/shared/code-path/TASK_TEMPLATE.md` or `AUDIT_TEMPLATE.md`

The template is the only source for handoff shape, WRITES, lane, and dependency rules. Do not restate it or invent fields. If either file is missing, stop and say which.

## Steps

1. **Timestamp.** Get the Pacific time: on Windows `powershell -NoProfile -Command "Get-Date -Format 'MMdd/HHmm'"`, on Linux `TZ=America/Los_Angeles date +%m%d/%H%M`. Never Git Bash `date`: it ignores `TZ` and returns UTC (batch `mr/handoffs/1128/2314` was misnamed this way; it was written at 15:14 Pacific). Use the output exactly.
2. **Find write paths.** For task handoffs, call Codebase Memory `index_status` for the app's project (`<project>-app`, root `~/code/<project>`). If the index is older than the last batch, run `index_repository` and wait until it is ready. For each task, use `search_graph` (and `trace_path` or `get_architecture` when needed) to list the files the task is expected to edit. Codebase Memory does not index files without functions, such as stylesheets, templates, and static assets. For a UI task, also run a names-only file search over ssh (for example `ssh cvm01 find ... -name "*.css"`; never read contents) for the stylesheet and template files behind the target screen, and add them to WRITES. Never read file contents or code snippets. If Codebase Memory is unavailable, say so and ask the user whether to write the batch without lanes (every task in its own stage).
3. **Assign stages and lanes.** Follow the template rules. Tasks in one stage have disjoint WRITES, at most three lanes per stage. A task that builds on another's result, or shares a write path, goes in a later stage. A dependency-changing task gets its own early stage. A task that needs a live stack mid-batch runs alone in its stage. Name files `<N>.<M>-<name>.md` (single-task stage: `<N>.0`). Refer to other tasks by name, never by number.
4. **Write** each handoff at the CODE_PATH.md save path, in template shape, with its WRITES line and an `EFFORT:` line: `medium` by default, `high` only for important tasks such as complex logic, never `low`. Size each task to finish in under 30 minutes (never over 60); split a larger task into separate handoffs. For audit handoffs, tag every investigation step `Evidence: code` or `Evidence: ui`, split any step that needs both, and add `App URL:` when any step is `ui`. No build, rebuild, restart, or commit steps.
5. **Check paths.** Collect every path in WRITES, CONTEXT, and STEPS (starts with `docs/` or `shared/`, sits in the code repo, or has a file extension; WRITES paths are relative to Working path, which is `~/code/<project>/` on cvm01). Run one existence check over all of them. Code-repo paths live on cvm01: from a Windows or Cowork device shell, check them with `ssh cvm01 test -e ~/code/<project>/<path>`; a plain `test -e` on D: will wrongly report them missing. Replace a missing path with a behavior description, or ask the user. A missing path fails the run.
6. **Log.** Append one line to `<project>/docs/SESSION_LOG.md`, creating the file with this header if needed:

   ```text
   # Session Log
   Handoff batches written since the last end-session. end-session records and clears this file.

   <MMDD HHMM> | handoffs/<MMDD>/<HHMM>/tasks/ | <item IDs or none> | <N> tasks, <S> stages | written
   ```

   SESSION_LOG.md may also hold mid-session item lines (`<MMDD HHMM> | ITEM-NNN | <change>`); leave them in place. Do not edit ITEMS.md, NEXT.md, or ROADMAP.md.
7. **Deliver.** Send every new `.md` with the host's file-delivery tool. Print the stage plan as a short table (stage, lanes, why a task waits). Then, after a blank line, print the run command, with `<pair>` left literal until step 8:

   ```text
   /handoffs <pair> <absolute path to handoffs/<MMDD>/<HHMM>/tasks/ as the coding agent sees it>
   ```

   The handoff path is the `/mnt/d/github/<project>/handoffs/...` form.

8. **Launch.** Only when the user says to run the batch: use the session pair. Pair choice: the user names a session pair once (ask with the host's question tool the first time a session launches T3 work); every later launch in that session uses it without asking. If the start check shows a usage-limit error, relaunch on the next pair in the fallback order in `shared/code-path/model-pairs/README.md` and tell the user in one line; ask only when every pair in the order is out. `default` means no pair: T3's own default model. Read `shared/code-path/model-pairs/<pair>.json`, fill `<pair>` in the run line, pick the shape (below), then start one T3 thread in the target project (`~/code/<project>`) through the `t3` MCP, with the profile's `parent.modelSelection` exactly as written and the run command as its first message. If the profile is missing, stop and say so. Report the thread ID and model. If the `t3` MCP is not connected, give the user the run line to paste into a new T3 thread instead.

   **Shape: worker only, or parent plus workers.** A parent model only earns its cost when something must be coordinated.
   - **Worker only** (launch with the profile's `worker` model and its `coding` effort, no parent): a batch with exactly one task; one mechanical job (applying listed fixes, path or text edits); an investigation or code read.
   - **Parent plus workers** (launch with `parent.modelSelection`): two or more tasks, any stages or lanes, repair loops across tasks, or an audit that splits work and merges reports.
   The run command is the same either way; with worker only, the worker runs the skill itself and starts no subagents.

   For one audit handoff: `/audit <pair> <path to .../audits/<phase>/>`, with the chosen pair. `/audit` runs code steps and calls `/ui-audit` for any `Evidence: ui` steps. For a handoff whose steps are all `ui`, print `/ui-audit <pair> <path>` instead.

9. **Wait without tokens (same turn as the launch).** The coding skills write their own status file when a run ends for any reason, including when they stop to ask a question: `<batch folder>/RESULT-<skill>.md` (`RESULT-handoffs.md` for `/handoffs`, `RESULT-audit.md` for `/audit`, and so on), where `<batch folder>` is `/mnt/d/github/<project>/handoffs/<MMDD>/<HHMM>/`. Exception: `/ux-test-runner` writes `RESULT-ux-test-runner.md` in its run folder (the run root in `RUN.json`), so wait on that path. `/handoffs` run logs go in `<batch folder>/logs/`. Its first line is `STATUS: DONE`, `STATUS: FAILED` or `STATUS: QUESTION`. For a thread that runs no coding skill (an investigation or ad hoc prompt), pick `<folder>` as `/mnt/d/github/<project>/handoffs/<MMDD>/<HHMM>/` (never `investigations/`, `logs/`, `design-mockups/` or any other folder outside `handoffs/`, which do not sync to Windows), and add this line to the launch message instead: `When the run ends for any reason, write <folder>/RESULT.md.tmp and mv it to <folder>/RESULT.md. First line exactly STATUS: DONE, STATUS: FAILED or STATUS: QUESTION; then the commit hash, the failing task and last error line, the question text, and anything the user must do.`

   Then start a background shell command (Bash with `run_in_background`) that loops every 5 seconds until that result file exists and prints its first line, or prints `STARTCHECK` after 90 seconds. The loop tests the file on this session's own filesystem, never over ssh. On Windows, V: is cvm01's whole root drive, a live view that does not wait on Syncthing: watch a cvm01 path `/mnt/d/github/...` as `V:\mnt\d\github\...` and `~/code/<project>/...` as `V:\home\<user>\code\<project>\...`. Do not watch `D:\github\...`: it is a Syncthing copy of only `handoffs/` and `shared/`, so a file anywhere else never appears there. Git Bash on Windows has no ssh key for cvm01, so an ssh test there fails every time and the loop never ends. When the loop starts it lists the exact folder the result file will land in (not a parent); if that fails it prints `PATHERROR` and exits, and is never left retrying. If T3 has not created the folder yet, create it on V: first. On `STARTCHECK`, read the thread once with `t3_thread_read`: if the run failed before starting (a provider or usage-limit error writes no result file), treat it as `USAGE_LIMIT` below; if it is running, start the same loop again with a 12-hour cap and end the turn. Waiting this way costs no tokens; the session wakes only when the loop exits.

   **This session never calls `t3_thread_wait`.** Each call re-sends the whole conversation. If the user asks "is it done?", check whether the result file exists; never wait on the thread. A background loop dies if the app restarts or the conversation is rewound: on resume, look for launched threads with no result file, read each once, and restart its loop if it is still running. Any driver or start file for a long run (overnight, full test run) uses this same pattern and must never tell a session to call `t3_thread_wait`.

10. **Resolve without the user.** When the loop returns:
    - `DONE`: report the result file to the user. Recommend `/verify-ui` if the batch changed UI.
    - `FAILED` or `QUESTION` inside the batch's planned scope (a failing test, a path that moved, a question the handoffs or DECISIONS.md already answer): read the thread once, delete the result file, send the fix or answer with `t3_thread_send` to the same thread, restart the loop, and end the turn. At most two such rounds per batch. Log each as a SESSION_LOG line.
    - Anything that changes scope or needs a decision, or a third failure: stop and ask the user. For `USAGE_LIMIT`, follow step 8's pair fallback and ask only when every pair is out.

    The user should never have to check T3 themselves.

Do not summarize the handoffs beyond the stage plan.
