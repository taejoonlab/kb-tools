#!/usr/bin/env python3
"""Archive processed papers from the pdf2md inbox to the Google Drive folders.

For each STEM (the PDF stem in the inbox, e.g. Sawada2020_MolPsychiatry_Organoid+Twins):
    <inbox>/<STEM>.pdf                     -> <drive>/kb.pdf/YYYY/<STEM>[-TAG].pdf
    <inbox>/notes/<STEM>.md + <STEM>.img/  -> <drive>/kb.zip/YYYY/<STEM>[-TAG].zip
YYYY is the publication year taken from the stem (Author2024_..., SWG-PGC2014_...).
Companions (<STEM>-sm, <STEM>-news) are found automatically: their PDF is archived next to the
main one (<STEM>-sm[-TAG].pdf) and their md + figures go into the main paper's zip.

Nothing is overwritten: an existing target stops the run before anything is copied.
Every PDF copy is checked by SHA-256, every zip by testzip() and byte-for-byte against the md and
figures. Inbox files are deleted only with --delete-inbox and only after all checks passed.

Usage:
    archive_drive.py INBOX --drive /mnt/d/GD-taejoon.kwon --tag BrainOrganoid STEM [STEM ...] [--dry-run]
    archive_drive.py INBOX --drive ... --tag Proteomics STEM ... --delete-inbox
Standard library only.
"""
import argparse
import hashlib
import pathlib
import re
import shutil
import sys
import zipfile

YEAR = re.compile(r"^[A-Za-z][A-Za-z-]*?(\d{4})_")
COMPANIONS = ("-sm", "-news")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def year_of(stem):
    m = YEAR.match(stem)
    if not m:
        raise ValueError(f"cannot read a year from stem: {stem}")
    return m.group(1)


def plan_one(inbox, drive, stem, tag):
    notes = inbox / "notes"
    if stem.endswith(COMPANIONS):
        raise ValueError(f"{stem}: give the main stem; companions are added automatically")
    suffix = f"-{tag}" if tag else ""
    y = year_of(stem)
    members = [stem] + [stem + c for c in COMPANIONS if (inbox / f"{stem}{c}.pdf").exists()]
    pdfs, errs = [], []
    for s in members:
        src = inbox / f"{s}.pdf"
        dst = drive / "kb.pdf" / y / f"{s}{suffix}.pdf"
        if not src.exists():
            errs.append(f"missing {src}")
        if not (notes / f"{s}.md").exists():
            errs.append(f"missing {notes / (s + '.md')}")
        if dst.exists():
            errs.append(f"exists {dst}")
        pdfs.append((src, dst))
    zdst = drive / "kb.zip" / y / f"{stem}{suffix}.zip"
    if zdst.exists():
        errs.append(f"exists {zdst}")
    return {"stem": stem, "year": y, "members": members, "pdfs": pdfs, "zip": zdst, "errors": errs}


def archive_one(inbox, job):
    notes = inbox / "notes"
    for src, dst in job["pdfs"]:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if sha(src) != sha(dst):
            raise RuntimeError(f"hash mismatch after copy: {dst}")
    files = []  # (path on disk, name in zip)
    for s in job["members"]:
        files.append((notes / f"{s}.md", f"{s}.md"))
        img = notes / f"{s}.img"
        if img.is_dir():
            files += [(f, f"{s}.img/{f.name}") for f in sorted(img.iterdir()) if f.is_file()]
    zdst = job["zip"]
    zdst.parent.mkdir(parents=True, exist_ok=True)
    tmp = zdst.with_name(zdst.name + ".part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for f, arc in files:
            z.write(f, arc)
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() is not None:
            raise RuntimeError(f"corrupt zip: {tmp}")
        for f, arc in files:
            if z.read(arc) != f.read_bytes():
                raise RuntimeError(f"zip content mismatch: {arc}")
    tmp.rename(zdst)
    nimg = sum(1 for _, arc in files if ".img/" in arc)
    return nimg


def inbox_paths(inbox, job):
    notes = inbox / "notes"
    out = []
    for s in job["members"]:
        out += [inbox / f"{s}.pdf", notes / f"{s}.md"]
        if (notes / f"{s}.img").is_dir():
            out.append(notes / f"{s}.img")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inbox", help="pdf2md inbox folder (PDFs + notes/)")
    ap.add_argument("stems", nargs="+", metavar="STEM", help="main PDF stems to archive")
    ap.add_argument("--drive", required=True, help="Google Drive root that holds kb.pdf/ and kb.zip/")
    ap.add_argument("--tag", default="", help="main tag appended to file names (e.g. BrainOrganoid)")
    ap.add_argument("--dry-run", action="store_true", help="show what would happen, change nothing")
    ap.add_argument("--delete-inbox", action="store_true", help="remove inbox PDF/md/img after verification")
    a = ap.parse_args()
    if a.tag and not re.fullmatch(r"[A-Za-z0-9]+(-[A-Za-z0-9]+)*", a.tag):
        print(f"error: invalid tag {a.tag!r}", file=sys.stderr)
        return 2

    inbox, drive = pathlib.Path(a.inbox).resolve(), pathlib.Path(a.drive).resolve()
    if not (drive / "kb.pdf").is_dir() or not (drive / "kb.zip").is_dir():
        print(f"error: {drive} must contain kb.pdf/ and kb.zip/", file=sys.stderr)
        return 2

    jobs, failed = [], False
    for stem in a.stems:
        try:
            job = plan_one(inbox, drive, stem, a.tag)
        except ValueError as e:
            print(f"ERROR {e}", file=sys.stderr)
            failed = True
            continue
        for e in job["errors"]:
            print(f"ERROR {stem}: {e}", file=sys.stderr)
        failed |= bool(job["errors"])
        jobs.append(job)
    if failed:
        print("\nNothing archived. Fix the errors and retry.", file=sys.stderr)
        return 1

    for job in jobs:
        extra = f" (+{', '.join(m[len(job['stem']) + 1:] for m in job['members'][1:])})" if len(job["members"]) > 1 else ""
        if a.dry_run:
            print(f"would archive {job['year']}  {job['stem']}{extra}  ->  {job['zip'].name}")
            continue
        nimg = archive_one(inbox, job)
        print(f"archived {job['year']}  {job['stem']}{extra}  pdf x{len(job['pdfs'])}, zip {nimg} figures")

    if a.delete_inbox and not a.dry_run:
        n = 0
        for job in jobs:
            for p in inbox_paths(inbox, job):
                shutil.rmtree(p) if p.is_dir() else p.unlink()
                n += 1
        print(f"removed {n} inbox items")
    elif a.delete_inbox:
        print("(dry run: inbox untouched)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
