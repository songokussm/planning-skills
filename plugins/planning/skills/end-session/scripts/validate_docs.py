#!/usr/bin/env python3
"""Mechanical checks for a planning project's docs after end-session.

Usage:
  python3 validate_docs.py --clock
  python3 validate_docs.py <project_root> [--mode touched|full] [--ledger PATH] [--resume PATH]

Stdlib only. Exit 0 = clean, 1 = errors found, 2 = bad input.
"touched" (default) holds only the items named in this close's ledger to the
full item shape; "full" holds every item to it (for doc audits).
"""
import argparse
import datetime as dt
import pathlib
import re
import sys

TZ_NAME = "America/Los_Angeles"
REQUIRED = ["What it is", "Plan", "Next action", "Survived"]
ALLOWED = set(REQUIRED) | {"Original description", "Bridge", "Impact",
                           "Failed approaches", "Handed off"}
RELATIVE = re.compile(
    r"\b(today|tonight|yesterday|tomorrow|this session|last session|"
    r"earlier today|per above|see above|the fix|that file|right now)\b", re.I)
STAMP = re.compile(r"\b(?:Update|Updated:?|Closed)\s+(\d{4})\s+(\d{4})\b")
LEDGER_VERBS = {"decided", "closed", "added", "updated", "handed-off",
                "discussed", "removed", "noted"}

errors = []


def err(path, line, msg):
    errors.append(f"ERROR {path}:{line}: {msg}")


def now_pacific():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo(TZ_NAME))
    except Exception as e:  # tzdata missing
        sys.exit(f"cannot read {TZ_NAME} time zone ({e}); install tzdata: py -m pip install tzdata")


def read(p):
    return p.read_text(encoding="utf-8") if p.exists() else None


def parse_items(text):
    """Return list of (id, title, start_line, lines[])."""
    out, cur = [], None
    for n, line in enumerate(text.split("\n"), 1):
        m = re.match(r"^## (ITEM-\d+):\s*(.*)$", line)
        if m:
            cur = [m.group(1), m.group(2), n, []]
            out.append(cur)
        elif line.startswith("## "):
            cur = None
        elif cur is not None:
            cur[3].append((n, line))
    return out


def check_item(rel, item, strict):
    iid, title, start, lines = item
    labels = {}
    for n, line in lines:
        for m in re.finditer(r"\*\*([A-Za-z ]+):\*\*", line):
            lab = m.group(1)
            if m.start() != 0:
                # Inside a sentence it is either a mention (in backticks) or a
                # run-on field; only touched items are held to the strict reading.
                if strict and line[m.start() - 1:m.start()] != "`":
                    err(rel, n, f"{iid}: '**{lab}:**' is not at the start of a line")
                continue
            labels.setdefault(lab, []).append(n)
    surv = labels.get("Survived", [])
    if len(surv) != 1:
        err(rel, start, f"{iid}: needs exactly one **Survived:** line, found {len(surv)}")
    body = [(n, l) for n, l in lines if l.strip()]
    if surv and body and body[-1][0] != surv[-1]:
        err(rel, surv[-1], f"{iid}: **Survived:** must be the item's last line")
    for n, l in body:
        if l.startswith("**Survived:**") and not re.match(r"^\*\*Survived:\*\* \d+ closes?$", l):
            err(rel, n, f"{iid}: Survived must read '**Survived:** N closes'")
    if not strict:
        return
    for lab in REQUIRED:
        if len(labels.get(lab, [])) != 1:
            err(rel, start, f"{iid}: needs exactly one **{lab}:** field, found {len(labels.get(lab, []))}")
    for lab, ns in labels.items():
        if lab not in ALLOWED:
            err(rel, ns[0], f"{iid}: field '**{lab}:**' is not in the DOC_RULES item shape")
    for n, l in body:
        if l.startswith("**Next action:**") and "Owner:" not in l:
            err(rel, n, f"{iid}: Next action has no 'Owner:'")
        if re.match(r"^(Update|Correction|Investigation)\b", l):
            err(rel, n, f"{iid}: loose '{l.split()[0]}' line; fold it into the fields and move history to ITEMS_HISTORY.md")
        elif not l.startswith("**"):
            err(rel, n, f"{iid}: unlabelled line; every line belongs to a labelled field")
        if RELATIVE.search(l):
            err(rel, n, f"{iid}: relative wording '{RELATIVE.search(l).group(0)}'")


def check_stamps(rel, text, now):
    for n, line in enumerate(text.split("\n"), 1):
        for m in STAMP.finditer(line):
            mmdd, hhmm = m.group(1), m.group(2)
            try:
                stamp = now.replace(month=int(mmdd[:2]), day=int(mmdd[2:]),
                                    hour=int(hhmm[:2]), minute=int(hhmm[2:]),
                                    second=0, microsecond=0)
            except ValueError:
                err(rel, n, f"bad timestamp '{mmdd} {hhmm}'")
                continue
            # A UTC-for-Pacific slip lands 7-8 hours ahead: later today or early
            # tomorrow. Only those two dates are checked, so old stamps never trip it.
            tomorrow = now + dt.timedelta(days=1)
            if mmdd not in (now.strftime("%m%d"), tomorrow.strftime("%m%d")):
                continue
            if mmdd == tomorrow.strftime("%m%d"):
                stamp = stamp.replace(year=tomorrow.year)
            if stamp - now > dt.timedelta(minutes=10):
                err(rel, n, f"timestamp {mmdd} {hhmm} is in the future (Pacific now "
                            f"{now:%m%d %H%M}); likely UTC")


def closed_ids(docs):
    ids = set()
    for p in docs.glob("_archive/*/ITEMS_CLOSED.md"):
        ids |= set(re.findall(r"^## (ITEM-\d+)", p.read_text(encoding="utf-8"), re.M))
    return ids


def check_next(docs, open_ids, now):
    p = docs / "NEXT.md"
    text = read(p)
    rel = "docs/NEXT.md"
    if text is None:
        err(rel, 0, "missing")
        return
    lines = text.split("\n")
    if not lines or lines[0] != "# Next":
        err(rel, 1, "first line must be '# Next'")
    if not any(re.match(r"^Updated: \d{4} \d{4}$", l) for l in lines[:4]):
        err(rel, 2, "needs 'Updated: MMDD HHMM'")
    if not any(l.startswith("Status: ") for l in lines[:5]):
        err(rel, 3, "needs 'Status: ...'")
    entries = 0
    for n, l in enumerate(lines, 1):
        m = re.match(r"^(\d+)\. (.+?) \[(S|M|L)\](?: - (.+?))? \| (.+)$", l)
        if re.match(r"^\d+\. ", l) and not m:
            err(rel, n, "entry does not match '<n>. <title> [S|M|L] - <what> | <ref>'")
            continue
        if m:
            entries += 1
            if m.group(4) and len(m.group(4).split()) > 12:
                err(rel, n, "'what it is' is over 12 words")
            for ref in re.findall(r"ITEM-\d+", m.group(5)):
                if ref not in open_ids:
                    err(rel, n, f"{ref} is not an open item")
            for ref in re.findall(r"handoffs/\S+", m.group(5)):
                if not (docs.parent / ref.rstrip(",")).exists():
                    err(rel, n, f"batch path {ref} does not exist")
        w = re.match(r"^   - Why now: (.+)$", l)
        if w and len(w.group(1).split()) > 8:
            err(rel, n, "'Why now' is over 8 words")
        if RELATIVE.search(l) and not w:
            err(rel, n, f"relative wording '{RELATIVE.search(l).group(0)}'")
    if entries == 0:
        err(rel, 0, "no ranked entries")
    if entries > 8:
        err(rel, 0, f"{entries} entries; maximum is 8")
    check_stamps(rel, text, now)


def check_decisions(docs):
    seen = {}
    for name in ["DECISION_LOG.md", "ROADMAP.md"]:
        text = read(docs / name)
        if text is None:
            continue
        nums = []
        for n, l in enumerate(text.split("\n"), 1):
            m = re.match(r"^\| D(\d+) \|", l)
            if m:
                d = int(m.group(1))
                if d in seen:
                    err(f"docs/{name}", n, f"D{d} also appears in {seen[d]}")
                seen[d] = f"docs/{name}:{n}"
                nums.append(d)
        if name == "DECISION_LOG.md":
            if nums != sorted(nums, reverse=True):
                err(f"docs/{name}", 0, "decisions are not newest-first")
            if len(nums) > 20:
                err(f"docs/{name}", 0, f"{len(nums)} decisions; archive beyond the newest 20")


def check_ledger(docs, ledger, items_text, open_ids, closed):
    rel = str(ledger.relative_to(docs.parent)) if ledger.is_relative_to(docs.parent) else str(ledger)
    text = read(ledger)
    if text is None:
        err(rel, 0, "ledger missing; end-session step 3 must write it")
        return set()
    touched = set()
    dec_text = (read(docs / "DECISION_LOG.md") or "") + (read(docs / "ROADMAP.md") or "")
    for n, l in enumerate(text.split("\n"), 1):
        if not l.strip() or l.startswith("#"):
            continue
        parts = [x.strip() for x in l.split("|")]
        if len(parts) < 5 or not re.match(r"^L\d+$", parts[0]):
            err(rel, n, "ledger line must be 'L<n> | <verb> | <ID or -> | <file> | <what>'")
            continue
        _, verb, ref, target, what = parts[:5]
        if verb not in LEDGER_VERBS:
            err(rel, n, f"unknown verb '{verb}'")
        if RELATIVE.search(what):
            err(rel, n, f"relative wording '{RELATIVE.search(what).group(0)}'")
        if target != "-" and not (docs.parent / target).exists():
            err(rel, n, f"target file {target} does not exist")
        if ref.startswith("ITEM-"):
            if verb in {"added", "updated", "handed-off"}:
                touched.add(ref)
                if ref not in open_ids:
                    err(rel, n, f"{ref} is '{verb}' but is not an open item in ITEMS.md")
            if verb == "closed":
                if ref in open_ids:
                    err(rel, n, f"{ref} is 'closed' but still open in ITEMS.md")
                if ref not in closed:
                    err(rel, n, f"{ref} is 'closed' but not in any ITEMS_CLOSED.md")
            if verb == "handed-off":
                blk = re.search(rf"(?s)^## {ref}:.*?(?=^## |\Z)", items_text, re.M)
                if blk and "**Handed off:**" not in blk.group(0):
                    err(rel, n, f"{ref} has no **Handed off:** field")
        if re.match(r"^D\d+$", ref) and verb == "decided":
            if not re.search(rf"^\| {ref} \|", dec_text, re.M):
                err(rel, n, f"{ref} not found in DECISION_LOG.md or ROADMAP.md")
    return touched


def check_resume(resume, open_ids, closed, now):
    text = read(resume)
    rel = resume.name
    if text is None:
        err(rel, 0, "resume prompt missing")
        return
    for n, l in enumerate(text.split("\n"), 1):
        low = l.lower()
        for ref in set(re.findall(r"ITEM-\d+", l)):
            if ref in closed and ref not in open_ids and "closed" not in low:
                err(rel, n, f"{ref} is closed but listed without saying so")
            if ref not in open_ids and ref not in closed:
                err(rel, n, f"{ref} does not exist")
        if RELATIVE.search(l):
            err(rel, n, f"relative wording '{RELATIVE.search(l).group(0)}'")
    check_stamps(rel, text, now)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?")
    ap.add_argument("--clock", action="store_true", help="print Pacific MMDD HHMM and exit")
    ap.add_argument("--mode", choices=["touched", "full"], default="touched")
    ap.add_argument("--ledger")
    ap.add_argument("--resume")
    a = ap.parse_args()
    now = now_pacific()
    if a.clock:
        print(now.strftime("%m%d %H%M"))
        return 0
    if not a.root:
        ap.error("project root required")
    root = pathlib.Path(a.root)
    docs = root / "docs"
    items_text = read(docs / "ITEMS.md")
    if items_text is None:
        print("docs/ITEMS.md missing")
        return 2
    items = parse_items(items_text)
    ids = [i[0] for i in items]
    open_ids = set(ids)
    for d in {x for x in ids if ids.count(x) > 1}:
        err("docs/ITEMS.md", 0, f"{d} appears more than once")
    closed = closed_ids(docs)
    for i in items:
        if i[0] in closed:
            err("docs/ITEMS.md", i[2], f"{i[0]} is open here but also in ITEMS_CLOSED.md")
    ledger = pathlib.Path(a.ledger) if a.ledger else docs / "_archive" / now.strftime("%m%d") / "LEDGER.md"
    touched = check_ledger(docs, ledger, items_text, open_ids, closed)
    for i in items:
        check_item("docs/ITEMS.md", i, strict=(a.mode == "full" or i[0] in touched))
    n_surv = len(re.findall(r"^\*\*Survived:\*\*", items_text, re.M))
    if items and n_surv != len(items):
        err("docs/ITEMS.md", 0, f"{n_surv} Survived lines for {len(items)} items")
    check_stamps("docs/ITEMS.md", items_text, now)
    check_next(docs, open_ids, now)
    check_decisions(docs)
    if a.resume:
        check_resume(pathlib.Path(a.resume), open_ids, closed, now)
    print("\n".join(errors) if errors else "CLEAN")
    print(f"-- {len(errors)} error(s); mode={a.mode}; touched={sorted(touched)}; now={now:%m%d %H%M} Pacific")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
