# pdf2md

Convert every PDF in a folder to **text-only markdown + separate figure images**, for LLM processing (not for human viewing).

```
<pdf folder>/
├── paper1.pdf
└── notes/
    ├── paper1.md          # text only; figures appear as plain-text lines: [IMAGE: paper1.img/paper1.pdf-0003-02.jpg]
    └── paper1.img/        # extracted figures (jpg by default; page number is in the file name)
```

Why: reading the markdown costs far fewer tokens than reading the PDF, and the LLM opens only the figure images it needs.

## Files

| File | Role |
|---|---|
| `pdf2md.py` | Cross-platform converter (does all the work) |
| `pdf2md.ps1` | Windows wrapper (PowerShell) |
| `pdf2md.sh` | Linux / WSL2 wrapper (bash) |
| `rename_notes.py` | Rename PDFs + notes to the kb-tools naming rule, from the notes (see below) |

## Install

Python 3.12+ with:

```bash
python -m pip install pymupdf4llm
python -m pip install rapidocr        # optional, for scanned PDFs (slower: ~+40%)
```

Use the same interpreter the wrapper uses (`python` on Windows, see below on Linux).
On Ubuntu/WSL2 system-wide pip is blocked (PEP 668), so use a venv next to the script (`sudo apt install python3-venv` first if needed):

```bash
python3 -m venv .venv && .venv/bin/pip install pymupdf4llm
```

`pdf2md.sh` picks the interpreter in this order: `$PDF2MD_PYTHON`, `./.venv/bin/python`, `python3`.

## Usage

Run from the folder that holds the PDFs (or pass the folder):

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File D:\Git\taejoonlab\kb-tools\pdf2md\pdf2md.ps1 -Lite
```

```bash
# Linux / WSL2
bash /path/to/kb-tools/pdf2md/pdf2md.sh --lite
```

| Option (ps1 / sh) | Default | Meaning |
|---|---|---|
| `-Dir` / `DIR` | current folder | Folder with the PDFs |
| `-OutDir` / `-o` | `<dir>/notes` | Output folder |
| `-Format` / `--format` | `jpg` | Figure format (`jpg` or `png`) |
| `-Dpi` / `--dpi` | `150` | Figure resolution |
| `-MinSize` / `--min-size` | `300` | Drop images whose longer side is below this many px (logos, badges) |
| `-Lite` / `--lite` | off | `<sup>x</sup>` → `^x^`, drop `<mark>` (plainer markdown) |
| `-Force` / `--force` | off | Re-convert even if the `.md` exists |

- If `notes/<name>.md` already exists the PDF is **skipped**, so re-running only converts new PDFs.
- One PDF failing does not stop the rest; failures are listed at the end (exit code 1).

## Rename to the naming rule (`rename_notes.py`)

After pdf2md, rename each PDF **and** its note to `{Author}{Year}_{Journal}_{Keyword}[-review|-protocol|-sm|-news]`
(see `../SKILL.md`). Metadata comes from the full note, not a truncated text dump. Standard library only; needs network (Crossref).

```bash
python3 rename_notes.py plan  [DIR]            # -> notes/rename_plan.tsv
#   fill the `keyword` column (and fix fields flagged in `check`), reading notes/<name>.md as needed
python3 rename_notes.py apply [DIR] --dry-run  # review
python3 rename_notes.py apply [DIR] [--check-dir ko/articles --check-dir ko/reviews]
python3 rename_notes.py undo  [DIR]            # revert the last apply
```

- **plan** verifies each DOI candidate against Crossref by checking that the Crossref title appears at the top of the note
  (the first DOI in a PDF is often a reference, and line breaks can drop a hyphen). If none verifies, it searches Crossref by the note's
  first heading/lines. Author = first author's surname, Year = print year, Journal = `../doi_journal_map.json` (longest DOI prefix),
  else Crossref's short title (flagged). Type is guessed (article/review/protocol/sm/news).
- `keyword` is left empty, except when the current name already follows the rule (then it is kept; for `news`/`sm` the existing name's
  author/year/journal are kept too, because the name points at the main paper). Rows with an empty keyword are skipped by apply.
- `check` lists what to verify: `NO-VERIFIED-DOI`, `doi-from-title-search`, `group-or-no-author`, `journal-crossref-*`,
  `preprint-match`, `existing name changes`, and `news`/`sm` (use the **main** paper's author/year/journal/keyword → `{MainStem}-news`).
- **apply** renames the PDF, `<name>.md`, `<name>.img/`, the figure files and the `[IMAGE: ...]` paths in the md to one stem
  (pdf2md skips a PDF whose `notes/<stem>.md` exists, so they must match). It refuses invalid tokens, placeholders (`Unknown`, `XXXX`),
  duplicate targets (case-insensitive) and existing files, and renames nothing if any row fails. Log: `notes/rename_log.tsv`.
- Re-running plan keeps rows already in the plan (`--refresh` rebuilds them). Line endings of the notes are preserved.

## What gets cleaned up

- Figure links are rewritten as plain-text `[IMAGE: ...]` references (no image rendering in editors).
- Tiny images (publisher logos, "Check for updates" badges) are deleted.
- `<!-- Start of picture text -->` blocks (garbled characters + hundreds of `<br>`) are removed; they made MarkText hang.

## Notes

- Vector graphs that are not embedded raster images may not be extracted as figures.
- `process_pdf.py` in this repo also writes to `notes/<name>.md`. Use `-OutDir` / `-o` to a different folder if both tools run in the same PDF folder.
- Keep `pdf2md.ps1` ASCII-only: Windows PowerShell 5.1 reads BOM-less UTF-8 as ANSI and non-ASCII text can break the script.
- On WSL2, keep PDFs on the Linux filesystem (`~/...`) for speed; `/mnt/d/...` works but is slower.
