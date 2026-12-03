---
name: end-session
description: Close a planning session. Records what happened in ITEMS.md, ROADMAP.md and DECISION_LOG.md, archives closed work, writes the ranked NEXT.md and the next session's resume prompt, and checks its own work with a validator script and a cold-reader subagent.
---

# End Session

Four jobs: record what this session did, keep the planning docs correct, leave a ranked NEXT.md, and write the prompt the next session starts from. The next start-session reads NEXT.md, and the user pastes the resume prompt.

Records only. It does not audit the doc system (sizes, placement, staleness). If you notice a doc problem, say "worth a repo-docs run" in one line and move on.

## Who does what

The session runs steps 1 to 3, because only it knows what was discussed and done. Step 3's ledger is the full record of that. One **worker** subagent then runs steps 4 to 9 from the ledger and the doc files alone, at a small context instead of the session's large one. The session handles the user's approval in step 4, the cold reader in step 9, and the report in step 10.

Start the worker after step 3, on Sonnet at medium effort, in the background. Give it only: this SKILL.md's path, `project_root`, both session numbers, the ledger path, and the instruction "Run steps 4 to 9 of this skill. You have no conversation; the ledger and SESSION_LOG.md are the whole record of the session. Stop and return at the two hand-back points." Answer its hand-backs with SendMessage to the same worker.

Batch reads into one command.

## Rules that apply throughout

- **Clock.** Get every timestamp from `python3 <skill>/scripts/validate_docs.py --clock` (prints Pacific `MMDD HHMM`). On Windows run it as `py <skill>/scripts/validate_docs.py --clock`. Never use Git Bash `date`: it ignores `TZ` and returns UTC.
- **Dates on labels.** A session number always carries its date: "session 1129 (2026-11-28)". Never write "today", "this session", "earlier", "the fix" or "that file" in a doc.
- **Item shape.** Every item this close touches ends in the DOC_RULES shape: `**What it is:**`, `**Plan:**`, `**Next action:**` (one line, ends with `Owner: <who>`), optional fields from DOC_RULES, then `**Survived:** N closes` as the last line. Every line starts with a label. One Next action only: a change of plan replaces it.

## Write boundary

Write only to `<project>/docs/*.md`, `<project>/docs/_archive/<MMDD>/`, `<project>/backups/`, and the resume prompt `<project>/resume-<next session>.md`. Never write another project's files. If something belongs to another project, note it here and let that project's session act on it.

`<MMDD>` is the Pacific date from the clock command.

## 1. Identify the project

Use the connected folder, working directory, or paths already in the conversation. Ask if unclear. Record the absolute `project_root`, the session number this session started from (the resume prompt's file name, or the `Session:` line in NEXT.md), and the next session number (that number plus one).

## 2. One read (session)

Print, with separators, only what the ledger needs:

- `docs/SESSION_LOG.md` if present (batch lines and mid-session item lines)
- `grep -n '^## ' docs/ITEMS.md` (open item IDs and titles)
- first 15 lines of `docs/DECISION_LOG.md` if present (next free D number)
- `head -4 docs/NEXT.md`
- any `resume-*.md` in the project root written during this session

The worker reads the full docs and the project's close rules in RULES.md. If the docs changed on disk since earlier in this session (another session closed first), that is expected, not an error. Take the next free D and ITEM numbers from this fresh read.

## 3. Gather and write the ledger (session)

From the conversation and SESSION_LOG.md, record decisions made, work done, batches handed off, what is still open, and what was discussed but not decided. Record only what happened. The worker sees nothing else, so each line must stand alone: say what changed and why, with the commit, path or batch it rests on.

Write `docs/_archive/<MMDD>/LEDGER.md`, one line per event:

```text
# Ledger <MMDD> session <N> (<YYYY-MM-DD>)
L1 | decided | D182 | docs/DECISION_LOG.md | <what, with absolute dates>
L2 | closed | ITEM-083 | docs/_archive/<MMDD>/ITEMS_CLOSED.md | <why>
L3 | added | ITEM-095 | docs/ITEMS.md | <what>
L4 | updated | ITEM-076 | docs/ITEMS.md | <what changed>
L5 | handed-off | ITEM-087 | docs/ITEMS.md | handoffs/<MMDD>/<HHMM>/tasks/ - run
L6 | discussed | - | docs/ROADMAP.md | <undecided question>
L7 | noted | - | - | <fact the resume prompt needs: unpushed commit, undeployed change, item waiting on the user, environment fact>
```

Verbs: `decided`, `closed`, `added`, `updated`, `handed-off`, `discussed`, `removed`, `noted`. The ID is `ITEM-NNN`, `D<n>`, or `-`. The file is where the event lands, relative to the project root. Mark a line you inferred rather than saw with `(inferred)` in the last column. Every item added, updated, handed off or closed gets a line: the validator holds exactly those items to the full shape.

Then start the worker (see Who does what). Steps 4 to 9 are the worker's, except where a step says the session acts.

## 4. Ownership sweep (worker)

First do the full read: print, with separators, `docs/ITEMS.md`, `docs/ROADMAP.md`, `docs/SESSION_LOG.md`, the ledger, `grep -n -i -A 5 'close\|end-session' docs/RULES.md` (project-specific close rules; follow them), and the line count and first 15 lines of `docs/DECISION_LOG.md`.

Run the sweep when this session added or edited an item, or touched another project. Otherwise skip with a one-line note.

Rule: an open item stays in this project's ITEMS.md only if this project must take the next action. For every open item ask: "would another project's own docs already cover this?" If yes, remove it (log a one-time fix as a decision first). If no project covers it, keep it and mark it a bridge item.

**Hand-back 1.** If the sweep would remove or flag any item, write nothing yet. Return the list with reasons, and say if an item has survived this sweep three closes in a row. The session shows it to the user and sends back the user's answer; continue from it. Never drop items silently. If the sweep changes nothing, continue without stopping.

## 5. Compose ITEMS.md

- **Fold in SESSION_LOG.** Apply every `<MMDD HHMM> | ITEM-NNN | <change>` line to its item. Those lines are the only item changes made during the session.
- **Normalize touched items.** Rewrite each item named in the ledger into the item shape. Merge the current understanding into What it is, the approach plus the facts and commits that matter into Plan, and the one current step into Next action. Move the replaced text word for word to `docs/_archive/<MMDD>/ITEMS_HISTORY.md` under a `## ITEM-NNN` heading. Relocate information, never delete it.
- **Handed off:** for each SESSION_LOG batch, add to each covered item `**Handed off:** handoffs/<MMDD>/<HHMM>/tasks/ - <written | run | reviewed>`. Use `run` or `reviewed` only if the conversation shows it.
- **Survived:** last line of every open item, `**Survived:** N closes`. Still open since last close: +1. New this session: 0. No number yet: 0. Closed items drop the line.
- If in doubt whether an item closed, keep it open and note its ID for the report.

## 6. Compose decisions and ROADMAP.md

| Decision state | Goes to |
|---|---|
| Settled, DECISION_LOG.md exists | DECISION_LOG.md, newest first |
| Settled, no DECISION_LOG.md | ROADMAP.md decision log section |
| Open | ROADMAP.md decision log section |

When an open decision settles, move it from ROADMAP.md to DECISION_LOG.md. Keep each entry under 80 words and use the project's numbering. Mark finished ROADMAP tasks done and add new ones. Update ROADMAP's Current Status to name the commits, batches and gates as they now stand.

Pruning in the same pass:

- ROADMAP rows or sections marked Done, Cancelled, or Closed move verbatim to `docs/_archive/<MMDD>/ROADMAP_CLOSED.md`.
- DECISION_LOG.md entries beyond the newest 20 move to `backups/DECISION_LOG_ARCHIVE.md`.

Edit `docs/GUIDE.md` only if a decision changed documented behavior. Keep the edit minimal.

## 7. Rank and write NEXT.md

The order is the recommendation. Rank open items with these tests, stopping at the first that separates two items:

1. **Unblocks:** how much other work waits on it.
2. **Decay:** what gets worse if it sits (uncommitted edits, a batch written but not run, unreviewed results).
3. **Residue:** started work beats new work.
4. **Milestone pull:** progress toward a ROADMAP milestone or GUIDE.md purpose.
5. **Size:** smaller first, ties only. Size is the user's time.

Demote: items another project must act on, items waiting on an external event or another item (mention in the blocker's Why now), items waiting on an undecided decision (rank the decision). A batch written but not run usually ranks first as "Run <batch path>".

Replace `docs/NEXT.md` with exactly:

```text
# Next
Updated: <MMDD HHMM>
Session: <next session number>
Status: <one-line project status>

1. <title> [S|M|L] - <what it is, 12 words max> | <ITEM-NNN, ITEM-NNN or batch path>
   - Why now: <8 words max>
2. ...
(up to 8 entries)

<X> more waiting.
<Y> blocked or another project's to act on.
Stale: <IDs> - survived 3+ closes, decide or drop
```

Every entry has the `| <ref>` part, pointing at open items or an existing batch path. A decision with no item gets one first. S is under 30 minutes, M is 30 minutes to 2 hours, L is over 2 hours. Omit count or Stale lines that would be zero. If the top three are all S, add `Note: top three are small; largest open item is <title> [L].`

## 8. Write

Before each write, confirm the absolute target path starts with `project_root`. If not, stop and ask.

Order (archive first, so a failed write loses nothing):

1. Create `docs/_archive/<MMDD>/` if needed. The ledger is already there from step 3.
2. Append closed items to `ITEMS_CLOSED.md`, replaced item text to `ITEMS_HISTORY.md`, pruned ROADMAP rows to `ROADMAP_CLOSED.md`, pruned decisions to `backups/DECISION_LOG_ARCHIVE.md`.
3. Write ITEMS.md, ROADMAP.md, DECISION_LOG.md, NEXT.md, and GUIDE.md if edited.
4. Write the resume prompt `<project>/resume-<next session>.md`. If a resume prompt for that session already exists, rewrite it from the final docs instead of adding to it. Shape:
   - first line: `Continue <project> planning from session <N> (<YYYY-MM-DD>). Read <root>/shared/chat-instructions/cowork.md first, then docs/NEXT.md, where <root> is the folder that holds the project folders and shared/ (D:\github for planning)` plus any file the first step needs;
   - `Where things stand:` bullets: unpushed or undeployed commits, batches and their state, items closed in this close and items waiting on the user (by ID), environment facts the next session needs (from the ledger's `noted` lines);
   - `Step 1:` and later steps in NEXT.md order, each naming its item IDs and who acts.
5. Reset SESSION_LOG.md to its two header lines.

## 9. Verify

Run the checks in this order. Do not rely on your drafts.

1. **Validator.** Run `python3 <skill>/scripts/validate_docs.py <project_root> --resume <project_root>/resume-<next session>.md` (`py` instead of `python3` on Windows). It checks the ledger against the docs, the item shape of touched items, closed IDs, NEXT.md format and references, decision numbering, the resume prompt, relative wording, and future-dated (UTC) timestamps. Fix every `ERROR` and rerun until it prints `CLEAN`. After three rounds that still fail, stop and report the remaining errors.
2. **Hand-back 2.** Return to the session: the validator result, the list of files written in step 8, and the ledger path.
3. **Cold reader (session).** The session spawns one subagent on Haiku at medium effort, with only those file paths and the ledger. Ask it to list, by file and line: anything a stranger couldn't act on, references with no clear target, a Next action that contradicts the item's own text, missing owners, ledger lines the docs don't reflect, and docs content the ledger doesn't support. The session sends its findings to the worker.
4. **Fix and rerun (worker).** Fix what is real, rerun the validator once, and return: the fixes made, the validator result, and the short report facts for step 10 (items closed, items added, batches recorded, NEXT.md top entry, resume prompt path, unclear items, inferred ledger lines). If the validator fails, report instead of looping.

## 10. Report (session)

From the worker's final return, send the changed files with the host's file-delivery tool, including the resume prompt. Report in at most seven lines: items closed, items added, batches recorded, NEXT.md top entry, the resume prompt path, any repo-docs note, and `Verified: validator CLEAN, cold reader N fixes (<short list>)`. If any items were kept open because their status was unclear, or any ledger lines were marked inferred, list them so the user can confirm.
