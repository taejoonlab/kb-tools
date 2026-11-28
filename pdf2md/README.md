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

## What gets cleaned up

- Figure links are rewritten as plain-text `[IMAGE: ...]` references (no image rendering in editors).
- Tiny images (publisher logos, "Check for updates" badges) are deleted.
- `<!-- Start of picture text -->` blocks (garbled characters + hundreds of `<br>`) are removed; they made MarkText hang.

## Notes

- Vector graphs that are not embedded raster images may not be extracted as figures.
- `process_pdf.py` in this repo also writes to `notes/<name>.md`. Use `-OutDir` / `-o` to a different folder if both tools run in the same PDF folder.
- Keep `pdf2md.ps1` ASCII-only: Windows PowerShell 5.1 reads BOM-less UTF-8 as ANSI and non-ASCII text can break the script.
- On WSL2, keep PDFs on the Linux filesystem (`~/...`) for speed; `/mnt/d/...` works but is slower.
