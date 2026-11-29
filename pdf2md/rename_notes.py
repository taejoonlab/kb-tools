#!/usr/bin/env python3
"""Rename PDFs and their pdf2md notes to the kb-tools naming rule, using the notes (full text).

    {Author}{Year}_{Journal}_{Keyword}[-review|-protocol|-sm|-news]

Run pdf2md first, then:

    rename_notes.py plan  [DIR] [-o OUT]   # read notes/*.md -> notes/rename_plan.tsv (fill `keyword`)
    rename_notes.py apply [DIR] [-o OUT] [--dry-run] [--check-dir PATH ...]
    rename_notes.py undo  [DIR] [-o OUT]   # revert the last apply

plan: for each <name>.pdf with <out>/<name>.md, finds the paper's DOI and verifies it against
Crossref by checking that the Crossref title appears at the top of the note (the first DOI in a
PDF is often a reference). If no DOI verifies, it searches Crossref by the note's first heading.
Author = first author's surname, Year = print year (else issued), Journal = doi_journal_map.json
(longest DOI prefix) else Crossref short title. `type` is guessed: article, review, protocol,
sm (supplement), news. `keyword` is left empty for a human/LLM to fill from the note, except when
the current name already follows the rule. Re-running plan keeps rows already in the plan
(use --refresh to rebuild them).

apply: renames every row with a keyword: the PDF, <name>.md, <name>.img/, the figure files
(<name>.pdf-0003-02.jpg) and the [IMAGE: ...] paths inside the md, all to the same stem
(pdf2md skips a PDF when <out>/<stem>.md exists, so PDF and note must share the stem).
For news/sm, set author/year/journal/keyword to the MAIN paper's values ({MainStem}-news).
Refuses invalid tokens, duplicate targets and existing files. Each apply is logged to
<out>/rename_log.tsv so `undo` can revert it.

Standard library only (no pymupdf needed). Needs network for Crossref.
"""
import argparse
import concurrent.futures
import csv
import datetime
import html
import json
import os
import pathlib
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
MAP_FILE = HERE.parent / "doi_journal_map.json"
PLAN = "rename_plan.tsv"
LOG = "rename_log.tsv"
COLS = ["stem", "type", "author", "year", "journal", "keyword", "target", "doi", "title", "check"]
TYPES = {"article": "", "review": "-review", "protocol": "-protocol", "sm": "-sm", "news": "-news"}
UA = "kb-tools-pdf2md-rename/1.0"
HEAD = 6000  # chars of the note treated as the first page(s)

# rule: Author2024_Journal_Keyword[-suffix]; keyword words joined by + or -
NAME_RE = re.compile(r"^([A-Za-z][A-Za-z-]*?)((?:19|20)\d{2})_([A-Za-z0-9]+)_(.+?)"
                     r"(-review|-protocol|-sm|-news)?$", re.I)
TOKEN_RE = {
    "author": re.compile(r"^[A-Za-z][A-Za-z-]*$"),
    "year": re.compile(r"^(19|20)\d{2}$"),
    "journal": re.compile(r"^[A-Za-z0-9]+$"),
    "keyword": re.compile(r"^[A-Za-z0-9][A-Za-z0-9+-]*$"),
}
PLACEHOLDER = {"unknown", "xxxx", "authors", "this", "placeholder"}
PROTOCOL_DOI = ("10.1038/nprot", "10.1038/s41596", "10.1016/j.xpro", "10.21769/", "10.3791/",
                "10.1002/cp", "10.1002/cpz", "10.1007/978-1-")


# ---------------------------------------------------------------- text helpers
def norm_words(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", s.lower())


def title_in_head(title, head):
    """fraction of the title's words (len>2) found in the note head (pdf text may split words)"""
    words = [w for w in norm_words(title) if len(w) > 2]
    if not words:
        return 0.0
    hw = norm_words(head)
    hset, hcat = set(hw), "".join(hw)  # joined form survives "schizophrenia- associated" splits
    return sum(1 for w in words if w in hset or w in hcat) / len(words)


def compact(s):
    return re.sub(r"[^a-z]", "", s.lower())  # "n e w s an d v i e w s" -> "newsandviews"


def clean_doi(d):
    d = d.replace("\\", "")
    d = re.split(r"[\s|*;,<>\"'\]\[]", d)[0]
    d = re.sub(r"[–—].*$", "", d)  # "016717–1"
    return d.rstrip(".)/:")


def candidate_dois(md):
    """DOIs in the note, most likely first: labelled ones near the top, then by frequency."""
    found = []
    for m in re.finditer(r"10\.\d{4,9}/[^\s)>\]]+", md):
        d = clean_doi(m.group(0))
        if len(d) < 10:
            continue
        before = md[max(0, m.start() - 12):m.start()].lower()
        found.append((d, m.start(), "doi" in before))
    stats = {}
    for d, pos, lab in found:
        k = d.lower()
        s = stats.setdefault(k, {"doi": d, "pos": pos, "n": 0, "lab": False})
        s["n"] += 1
        s["lab"] |= lab and pos < HEAD
    return [s["doi"] for s in sorted(stats.values(),
                                     key=lambda s: (not s["lab"], -s["n"], s["pos"]))]


def first_heading(md):
    for line in md[:HEAD * 2].splitlines():
        m = re.match(r"^#{1,3}\s+(.*)", line)
        if m:
            t = re.sub(r"[*_`]", "", re.sub(r"\^[^^]*\^", "", m.group(1))).strip()
            if len(norm_words(t)) >= 4:
                return t
    return None


# ---------------------------------------------------------------- crossref
def crossref(path, params=None):
    url = "https://api.crossref.org/" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())["message"]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (attempt + 1))
        except Exception:
            time.sleep(2 * (attempt + 1))
    return None


def cr_work(doi):
    return crossref("works/" + urllib.parse.quote(doi, safe="/"))


def cr_search(title):
    msg = crossref("works", {"query.bibliographic": title, "rows": 3})
    return (msg or {}).get("items", [])


# ---------------------------------------------------------------- metadata
def load_map():
    """(DOI prefix -> token, lower-case full journal name -> token)"""
    try:
        data = json.loads(MAP_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, {}
    m = {}
    for prefixes in data.get("doi_prefix_map", {}).values():
        m.update({k.lower(): v for k, v in prefixes.items()})
    return m, {k.lower(): v for k, v in data.get("known_journals", {}).items()}


def ascii_token(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z-]", "", s)  # "van de Kooij" -> "vandeKooij"


def journal_token(doi, w, jmap, known):
    """(token, source): DOI-prefix map > known journal name > Crossref short title > full title"""
    if w.get("type") == "posted-content":  # 10.1101 is shared by bioRxiv and medRxiv
        inst = " ".join(i.get("name", "") for i in w.get("institution", []))
        if "medrxiv" in inst.lower():
            return "medRxiv", "map"
        if "biorxiv" in inst.lower() or doi.startswith("10.1101/"):
            return "bioRxiv", "map"
        return (re.sub(r"[^A-Za-z0-9]", "", inst) or "Preprint"), \
            "preprint-match (the published version may have no DOI; use its journal)"
    dl = doi.lower()
    for p in sorted(jmap, key=len, reverse=True):
        if dl.startswith(p) and not jmap[p].startswith("__"):
            return jmap[p], "map"
    titles = [html.unescape(t) for k in ("container-title", "short-container-title") for t in w.get(k, [])]
    for t in titles:
        if t.lower() in known:
            return known[t.lower()], "map"
    for key, src in (("short-container-title", "crossref-short"), ("container-title", "crossref-FULL")):
        if w.get(key):
            return re.sub(r"[^A-Za-z0-9]", "", html.unescape(w[key][0])), src
    return "", "none"


def year_of(w):
    for key in ("published-print", "issued", "published-online", "posted"):
        parts = (w.get(key) or {}).get("date-parts") or [[]]
        if parts[0] and parts[0][0]:
            return str(parts[0][0])
    return ""


def guess_type(head, title, journal, doi):
    c = compact(head[:3000])
    if "newsandviews" in c or "newsviews" in c[:300]:
        return "news"
    if re.search(r"supplementary(information|appendix|material|data|note)|supportinginformation",
                 compact(head[:600])[:80]):  # only as the document's opening words
        return "sm"
    if doi.lower().startswith(PROTOCOL_DOI) or re.search(r"protoc|jove|methodsmolbiol", compact(journal)):
        return "protocol"
    if re.search(r"Rev|Trends|CurrOpin", journal) or re.search(r"\breview\b", title, re.I):
        return "review"
    if re.search(r"reviewarticle|minireview|viewpoint", c[:2000]) or \
            re.search(r"\b(this|we|here,? we) review\b|\bthis article reviews\b", head[:4000], re.I):
        return "review"
    return "article"


def search_queries(md):
    """first heading, then the first long lines (titles are not always headings)"""
    qs = [first_heading(md)]
    for line in md[:HEAD].splitlines():
        t = re.sub(r"[*_`#]|<[^>]+>", "", re.sub(r"\^[^^]*\^", "", line)).strip()
        if len(norm_words(t)) >= 6 and len(t) < 400:
            qs.append(t)
        if len(qs) >= 4:
            break
    return [q for i, q in enumerate(qs) if q and q not in qs[:i]]


def plan_row(stem, md, jmap, known):
    head = md[:HEAD]
    row = dict.fromkeys(COLS, "")
    row["stem"] = stem
    checks, work = [], None

    for doi in candidate_dois(md)[:6]:
        w = cr_work(doi)
        if w and w.get("title") and title_in_head(w["title"][0], head) >= 0.8:
            work = w
            break
    if work is None:  # DOI missing or mangled (e.g. hyphen lost at a line break): search by title
        for q in search_queries(md):
            items = sorted(cr_search(q), key=lambda w: w.get("type") != "journal-article")
            for w in items:  # accept only if (almost) every title word is in the query line
                t = (w.get("title") or [""])[0]
                if len([x for x in norm_words(t) if len(x) > 2]) >= 4 and \
                        title_in_head(t, q) >= 0.85 and title_in_head(t, head) >= 0.85:
                    work = w
                    break
            if work is not None:
                checks.append("doi-from-title-search")
                break

    if work is None:
        checks.append("NO-VERIFIED-DOI: fill all fields from the note")
        row["type"] = guess_type(head, "", "", "")
    else:
        row["doi"] = work.get("DOI", "")
        row["title"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", work["title"][0])).strip()
        authors = work.get("author") or []
        a0 = authors[0] if authors else {}
        if a0.get("family"):
            row["author"] = ascii_token(a0["family"])
        else:
            checks.append("group-or-no-author" + (f" ({a0['name']})" if a0.get("name") else ""))
        row["year"] = year_of(work)
        row["journal"], jsrc = journal_token(row["doi"], work, jmap, known)
        if jsrc != "map":
            checks.append(f"journal-{jsrc}: check abbreviation / add to doi_journal_map.json")
        row["type"] = guess_type(head, row["title"], row["journal"], row["doi"])

    m = NAME_RE.match(stem)  # keep the keyword of a name that already follows the rule
    if m:
        kw, tail = m.group(4), (m.group(5) or "")
        sfx = re.search(r"-(news|sm|SI|supp|suppl)$", kw, re.I)  # e.g. ..._Keyword-SI, ..._Keyword-News
        if sfx:
            kw = kw[:sfx.start()]
            tail = tail or ("-news" if sfx.group(1).lower() == "news" else "-sm")
        named = {"-review": "review", "-protocol": "protocol", "-sm": "sm", "-news": "news"}.get(tail.lower())
        if named and named != row["type"]:  # trust the type in the existing name
            checks.append(f"type from name: {named} (guessed {row['type'] or '?'})")
            row["type"] = named
        row["keyword"] = kw
        old = {"author": m.group(1), "year": m.group(2), "journal": m.group(3)}
        diffs = []
        for k, v in old.items():
            if not row[k] or row["type"] in ("news", "sm"):  # companion: name holds the MAIN paper
                row[k] = v
            elif row[k] != v:
                diffs.append(f"{k} {v}->{row[k]}")
        if diffs:
            checks.append("existing name changes: " + ", ".join(diffs))
    if row["type"] in ("news", "sm"):
        checks.append(f"{row['type']}: use the MAIN paper's author/year/journal/keyword")
    row["check"] = "; ".join(checks)
    return row


# ---------------------------------------------------------------- plan file
def read_plan(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_plan(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, delimiter="\t", extrasaction="ignore",
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def target_of(r):
    return f"{r['author']}{r['year']}_{r['journal']}_{r['keyword']}{TYPES.get(r['type'], '?')}"


def validate(r):
    errs = []
    if r["type"] not in TYPES:
        errs.append(f"type '{r['type']}' not in {list(TYPES)}")
    for k, rx in TOKEN_RE.items():
        v = r[k].strip()
        if not rx.match(v):
            errs.append(f"{k} '{v}' invalid")
        elif v.lower() in PLACEHOLDER:
            errs.append(f"{k} '{v}' is a placeholder")
    return errs


# ---------------------------------------------------------------- renaming
def paths(src, out, stem):
    return src / f"{stem}.pdf", out / f"{stem}.md", out / f"{stem}.img"


def same(a, b):
    try:
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False


def rename_stem(src, out, old, new):
    """rename pdf, md, img dir, figure files and the md's image paths from old to new stem"""
    pdf, md, img = paths(src, out, old)
    npdf, nmd, nimg = paths(src, out, new)
    with open(md, encoding="utf-8", newline="") as f:  # keep CRLF/LF as written
        text = f.read()
    if img.is_dir():
        for f in sorted(img.iterdir()):
            if f.name.startswith(old + ".pdf-"):
                f.rename(img / (new + f.name[len(old):]))
        img.rename(nimg)
    text = text.replace(f"[IMAGE: {old}.img/{old}.pdf-", f"[IMAGE: {new}.img/{new}.pdf-")
    text = text.replace(f"[IMAGE: {old}.img/", f"[IMAGE: {new}.img/")
    with open(md, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    md.rename(nmd)  # rename (not copy) so case-only changes work on NTFS (/mnt/d)
    pdf.rename(npdf)


def conflicts(src, out, old, new):
    errs = []
    for a, b in zip(paths(src, out, old), paths(src, out, new)):
        if b.exists() and not same(a, b):
            errs.append(f"exists: {b.name}")
    return errs


# ---------------------------------------------------------------- commands
def cmd_plan(src, out, a):
    plan = out / PLAN
    old = {r["stem"]: r for r in read_plan(plan)} if plan.exists() and not a.refresh else {}
    pdfs = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    jmap, known = load_map()
    missing = [p.name for p in pdfs if not (out / f"{p.stem}.md").exists()]
    pdfs = [p for p in pdfs if (out / f"{p.stem}.md").exists()]

    def job(p):
        if p.stem in old:
            return old[p.stem], True
        r = plan_row(p.stem, (out / f"{p.stem}.md").read_text(encoding="utf-8", errors="replace"),
                     jmap, known)
        r["target"] = target_of(r) if r["keyword"] else ""
        return r, False

    rows = []
    with concurrent.futures.ThreadPoolExecutor(4) as ex:  # Crossref is the slow part
        for i, (r, kept) in enumerate(ex.map(job, pdfs), 1):
            rows.append(r)
            if kept:
                print(f"[{i}/{len(pdfs)}] kept    {r['stem']}")
            else:
                print(f"[{i}/{len(pdfs)}] {r['type']:8} {r['stem']}\n"
                      f"          -> {target_of({**r, 'keyword': r['keyword'] or '<keyword>'})}"
                      f"  {r['check']}")
    write_plan(plan, rows)
    print(f"\nPlan: {plan}  ({len(rows)} rows, {sum(1 for r in rows if not r['keyword'])} need a keyword)")
    if missing:
        print("No note (run pdf2md first):\n  " + "\n  ".join(missing))
    print("Fill `keyword` (and fix any field), then: rename_notes.py apply --dry-run")
    return 0


def cmd_apply(src, out, a):
    plan = out / PLAN
    if not plan.exists():
        print(f"error: {plan} not found (run plan first)", file=sys.stderr)
        return 1
    rows = read_plan(plan)
    todo, errors, pending = [], [], 0
    for r in rows:
        if not r["keyword"].strip():
            pending += 1
            continue
        r = {k: (r.get(k) or "").strip() for k in COLS}
        errs = validate(r)
        new = target_of(r)
        if new != r["stem"]:
            if not (src / f"{r['stem']}.pdf").exists() or not (out / f"{r['stem']}.md").exists():
                errs.append("pdf or note missing")
            else:
                errs += conflicts(src, out, r["stem"], new)
        for d in a.check_dir or []:
            base = re.sub(r"-(review|protocol)$", "", new)
            # Korean notes carry a -ko suffix ({stem}-ko.md) so every note name is unique in the vault
            for name in (f"{base}.md", f"{base}-ko.md"):
                if (pathlib.Path(d) / name).exists():
                    errs.append(f"note exists in {d} ({name})")
        if errs:
            errors.append((r["stem"], new, errs))
        todo.append((r, new))

    seen = {}  # case-insensitive: /mnt/d (NTFS) and Windows treat A.pdf and a.pdf as one file
    for r, new in todo:
        seen.setdefault(new.lower(), []).append((r["stem"], new))
    for items in seen.values():
        if len(items) > 1:
            errors.append((", ".join(s for s, _ in items), items[0][1], ["duplicate target"]))

    for stem, new, errs in errors:
        print(f"ERROR {stem} -> {new}: {'; '.join(errs)}", file=sys.stderr)
    if errors:
        print("\nNothing renamed. Fix the plan and retry.", file=sys.stderr)
        return 1

    changes = [(r["stem"], new) for r, new in todo if new != r["stem"]]
    for old, new in changes:
        print(f"{'would rename' if a.dry_run else 'rename'}  {old}  ->  {new}")
    if a.dry_run or not changes:
        print(f"\n{len(changes)} to rename, {len(todo) - len(changes)} unchanged, "
              f"{pending} without keyword (skipped){' [dry-run]' if a.dry_run else ''}")
        return 0

    batch = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    log = out / LOG
    new_log = not log.exists()
    done = 0
    with open(log, "a", encoding="utf-8", newline="") as f:
        if new_log:
            f.write("batch\told\tnew\n")
        for old, new in changes:
            try:
                rename_stem(src, out, old, new)
            except OSError as e:
                print(f"FAILED {old}: {e}", file=sys.stderr)
                break
            f.write(f"{batch}\t{old}\t{new}\n")
            f.flush()
            done += 1
    by_stem = dict(changes)
    for r in rows:
        if r["stem"] in by_stem and done:
            r["stem"] = r["target"] = by_stem[r["stem"]]
    write_plan(plan, rows)
    print(f"\nRenamed {done}/{len(changes)} (batch {batch}; undo: rename_notes.py undo)")
    return 0 if done == len(changes) else 1


def cmd_undo(src, out, a):
    log = out / LOG
    if not log.exists():
        print("nothing to undo")
        return 0
    with open(log, encoding="utf-8", newline="") as f:
        entries = list(csv.DictReader(f, delimiter="\t"))
    if not entries:
        print("nothing to undo")
        return 0
    batch = entries[-1]["batch"]
    last = [e for e in entries if e["batch"] == batch]
    for e in reversed(last):
        errs = conflicts(src, out, e["new"], e["old"])
        if errs:
            print(f"ERROR {e['new']} -> {e['old']}: {'; '.join(errs)}", file=sys.stderr)
            return 1
        rename_stem(src, out, e["new"], e["old"])
        print(f"undo  {e['new']}  ->  {e['old']}")
    rest = [e for e in entries if e["batch"] != batch]
    with open(log, "w", encoding="utf-8", newline="") as f:
        f.write("batch\told\tnew\n")
        f.writelines(f"{e['batch']}\t{e['old']}\t{e['new']}\n" for e in rest)
    plan = out / PLAN
    if plan.exists():
        back = {e["new"]: e["old"] for e in last}
        rows = read_plan(plan)
        for r in rows:
            if r["stem"] in back:
                r["stem"] = back[r["stem"]]
        write_plan(plan, rows)
    print(f"\nReverted batch {batch} ({len(last)} items)")
    return 0


def main():
    sys.stdout.reconfigure(line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="\n".join(__doc__.split("\n")[2:9]))
    ap.add_argument("command", choices=["plan", "apply", "undo"])
    ap.add_argument("dir", nargs="?", default=".", help="folder with PDFs (default: current folder)")
    ap.add_argument("-o", "--out-dir", help="pdf2md output folder (default: <dir>/notes)")
    ap.add_argument("--refresh", action="store_true", help="plan: rebuild rows already in the plan")
    ap.add_argument("--dry-run", action="store_true", help="apply: only show what would be renamed")
    ap.add_argument("--check-dir", action="append",
                    help="apply: also refuse if <target>.md exists here (e.g. ko/articles); repeatable")
    a = ap.parse_args()
    src = pathlib.Path(a.dir).resolve()
    out = pathlib.Path(a.out_dir).resolve() if a.out_dir else src / "notes"
    if not out.is_dir():
        print(f"error: {out} not found (run pdf2md first)", file=sys.stderr)
        return 1
    return {"plan": cmd_plan, "apply": cmd_apply, "undo": cmd_undo}[a.command](src, out, a)


if __name__ == "__main__":
    sys.exit(main())
