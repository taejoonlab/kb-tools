# kb-tools

PDF → Obsidian MD processing toolkit for the taejoonlab research literature vaults.

Since 2026-11-29 the reference workflow is the master vault **kb-taejoon**: PDFs are converted in an inbox outside
the vault (`$KB_INBOX`, default `/mnt/d/pdf2md`), every note is written first in kb-taejoon (English by default,
Korean `{stem}-ko.md` only on request), and the PDFs plus pdf2md output are archived to Google Drive afterwards.
Topic vaults (kb-regeneration, kb-brain-organoid, …) receive copies later; the tag → vault distribution mapping is
not decided yet.

## File Structure

```
tools/
├── pdf2md/                  # Current pipeline: pdf2md.sh/.ps1, rename_notes.py, archive_drive.py
├── doi_journal_map.json     # DOI prefix → journal abbreviation mapping table
├── SKILLS.md                # Index: which SKILL file to use
├── SKILL*.md                # Workflow guides (SKILL.md = articles + overall flow)
├── scan_accessions.py       # Raw-data accession scan (SKILL_RAWDATA.md)
├── process_pdf*.py, batch_*.py   # Legacy (30-page / 50,000-char truncation) — not for new work
└── README.md                # This file
```

## Features

### process_pdf.py (legacy)

PyMuPDF-based PDF processing script. **Legacy**: it reads only the first 30 pages and stores at most 50,000 characters,
so notes written from it miss later sections. New work uses `pdf2md/` (below).

```bash
python3 process_pdf.py <pdf_path> [--dry-run]
```

**Capabilities:**
- Text extraction via PyMuPDF (max 30 pages)
- Automatic DOI detection
- First author lookup via CrossRef API (requires network; falls back to regex)
- Journal identification via DOI prefix mapping (`doi_journal_map.json`)
- Automatic review article detection (VIEWPOINT, Review Article, etc.) → `-review` suffix
- Target filename collision detection (aborts if file already exists)
- Generates extracted text + MD skeleton in `notes/`

**Output (legacy layout, pre-2026-11-29 `ko/pdf/` in the vault):**
```
ko/pdf/
├── FirstAuthor2024_Journal.pdf          # Original research
├── FirstAuthor2024_Journal-review.pdf   # Review article
└── notes/
    ├── FirstAuthor2024_Journal_extracted.txt  # Extracted text
    └── FirstAuthor2024_Journal.md             # MD skeleton
```

### pdf2md/

Batch-converts a folder of PDFs to text-only markdown plus separate figure images (jpg), for cheap LLM reading. Windows (`pdf2md.ps1`) and Linux/WSL2 (`pdf2md.sh`) wrappers around one Python converter.
`rename_notes.py` renames PDFs/notes/figures to one stem after DOI verification, and `archive_drive.py` archives
processed papers to Google Drive (`kb.pdf/YYYY/{stem}-{Tag}.pdf`, `kb.zip/YYYY/{stem}-{Tag}.zip`). See [pdf2md/README.md](pdf2md/README.md).

### doi_journal_map.json

External mapping table for DOI prefixes and full journal names to abbreviations. To add a new journal, edit this file only — no code changes required.

## Installation

```bash
pip install pymupdf
```

## Setup as a Submodule

### Add to an existing repo

```bash
git submodule add git@github.com:taejoonlab/kb-tools.git tools
```

### Clone with submodules

```bash
git clone --recurse-submodules git@github.com:taejoonlab/kb-chondro.git
```

### Initialize after cloning without submodules

```bash
git submodule update --init --recursive
```

### Update the submodule

```bash
git submodule update --remote tools
cd tools && git pull origin main
cd .. && git add tools && git commit -m "update: tools submodule"
```

## Workflow

See [SKILLS.md](SKILLS.md) (index) and [SKILL.md](SKILL.md) (full guide). Commands run from the kb-taejoon root
with `export KB_INBOX=/mnt/d/pdf2md`.

Quick summary:
1. **Inbox**: Put PDFs in `$KB_INBOX` (outside the vault; the old `ko/pdf/` folder is no longer used)
2. **Convert**: `bash tools/pdf2md/pdf2md.sh "$KB_INBOX" --lite` → full-text notes + figures in `$KB_INBOX/notes/{stem}.md` + `.img/`
3. **Rename**: `python3 tools/pdf2md/rename_notes.py plan "$KB_INBOX"` → an LLM reads each note, fills `keyword` and checks `type`
   (article/review/protocol/sm/news) → `apply "$KB_INBOX" --dry-run` →
   `apply "$KB_INBOX" --check-dir en/articles --check-dir en/reviews --check-dir ko/articles --check-dir ko/reviews --check-dir ko/protocols`
4. **Tags**: Propose topic tags from the vault's `KEYWORDS.md` per paper in a table (paper / proposed tags / evidence / confidence)
   and wait for user review
5. **Generate**: An LLM reads the **whole** note (figures only when needed; parallel sub-agents are fine, each reads its full note)
   and writes the note in **English** — `en/articles/{stem}.md`, `en/reviews/{stem}.md`, `en/protocols/{stem}.md`
   (`SKILL.md` / `SKILL_REVIEW.md` / `SKILL_PROTOCOL.md`). Korean only on request: `ko/articles/{stem}-ko.md` etc. (`-ko` suffix mandatory)
6. **Extract + index**: Append the full pdf2md note to `extract/YYYY-MM-DD_pNN.txt` under `===== <stem> =====`
   (companions inside as `[SM]`/`[NEWS]`), set `extract_file`, and add the paper to `en/{Tag}.md`
   with name wikilinks `[[{stem}|en]] · [[{stem}-ko|ko]]`
7. **Metadata**: frontmatter `tags: [YYYY-MM, <Tag>…]`, `log`, and the `*Processed by …*` footer
8. **Commit**: Follow the vault's `CLAUDE.md` (e.g., `add: Wu2021_NatComm`)
9. **Archive**: `python3 tools/pdf2md/archive_drive.py "$KB_INBOX" --drive /mnt/d/GD-taejoon.kwon --tag <MainTag> STEM... [--dry-run|--delete-inbox]`
