---
name: start-session
description: Cold-start briefing for a planning project. Prints the ranked list in docs/NEXT.md, or one item's status when an item ID is named. Read-only.
---

# Start Session

Read-only, one command. end-session already ranked the work; this skill prints it.

## Mode

- **Item mode:** the user names an item (`start ITEM-NNN`). Go to Item Mode.
- **Project mode:** anything else.

The project root is the connected folder or working directory.

## Project mode

Run one command that prints `docs/NEXT.md`, a separator, then `docs/SESSION_LOG.md` if it exists. If NEXT.md is missing or empty, add `grep -E '^#{2,3} ' docs/ITEMS.md` to the same command.

Output:

```text
PROJECT: <folder name> - session <Session line from NEXT.md> - <Status line from NEXT.md>   (planning plugin 1.6.4)

<NEXT.md entries 1-5, verbatim>

<count and Stale lines from NEXT.md>
Note: SESSION_LOG has <B> batch line(s) and <I> item change(s) since the last close - end-session did not run
```

- SESSION_LOG lines below its two header lines are either batch lines (`<MMDD HHMM> | handoffs/...`) or item changes (`<MMDD HHMM> | ITEM-NNN | <change>`). Print the Note line only if either count is above zero, and list the item changes under it, one per line.
- Omit `session <n> - ` when NEXT.md has no Session line.
- NEXT.md missing: print `NEXT.md missing - run end-session to rank.` and up to ten item titles.
- No open items: say so in one line.
- No lead-in, summary, or commentary.

## Item Mode

Run one command: `grep -n -A 40 '<ITEM-NNN>' docs/ITEMS.md` and `grep -n '<ITEM-NNN>' docs/SESSION_LOG.md`. If ITEMS.md has no match, grep `docs/_archive/*/ITEMS_CLOSED.md`; a match there means the item is closed.

```text
PROJECT: <name> - ITEM-NNN: <title>
STATUS: <open | closed MMDD> - <the item's **Next action:** line, or "no action remains">
PLAN: <the item's **Plan:** line, if present>
PENDING: <SESSION_LOG item changes for this ID, newest first, if any>
REFERENCES: <files the item names>
```
