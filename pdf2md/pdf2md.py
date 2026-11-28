#!/usr/bin/env python3
"""Convert every PDF in a folder to LLM-friendly markdown + figure images.

For each <name>.pdf in DIR this writes
    <out>/<name>.md       text only; figures appear as plain-text "[IMAGE: <name>.img/<file>]" lines
    <out>/<name>.img/     extracted figures (jpg/png), file name carries the page number

Existing <out>/<name>.md is skipped unless --force is given.
Requires: pip install pymupdf4llm   (optional: pip install rapidocr, for scanned PDFs)
"""
import argparse
import os
import pathlib
import re
import sys


def convert(pdf, out, dpi, fmt, min_size, lite):
    import pymupdf
    import pymupdf4llm

    imgname = pdf.stem + ".img"
    img = out / imgname
    img.mkdir(parents=True, exist_ok=True)
    md = pymupdf4llm.to_markdown(
        str(pdf), write_images=True, image_path=str(img), image_format=fmt, dpi=dpi
    )

    # make image links relative to the md file (pymupdf4llm may write absolute or cwd-relative paths)
    cands = {str(img), str(img).replace("\\", "/")}
    try:
        rel = os.path.relpath(img)
        cands |= {rel, rel.replace("\\", "/")}
    except ValueError:  # different drive on Windows
        pass
    for c in sorted(cands, key=len, reverse=True):
        md = md.replace(c, imgname)

    # drop tiny images (logos, badges) and their links
    for f in list(img.iterdir()):
        try:
            pm = pymupdf.Pixmap(str(f))
        except Exception:
            continue
        if max(pm.width, pm.height) < min_size:
            f.unlink()
            pat = r"!\[[^\]]*\]\(" + re.escape(imgname + "/" + f.name) + r"\)[ \t]*\r?\n?"
            md = re.sub(pat, "", md)

    # drop "picture text" dumps (garbled chars + hundreds of <br>) that make editors hang
    md = re.sub(
        r"<!-- Start of picture text -->.*?<!-- End of picture text -->[ \t]*\r?\n?",
        "", md, flags=re.S,
    )
    md = md.replace(chr(0xFFFD), "")

    # image links -> plain-text references (no rendering)
    md = re.sub(r"!\[[^\]]*\]\(([^)\r\n]+)\)", r"[IMAGE: \1]", md)

    if lite:  # <sup>**x**</sup> / <sup>x</sup> -> ^x^ ; drop <mark> tags
        md = re.sub(r"<sup>\s*\*\*(.*?)\*\*\s*</sup>", r"^\1^", md)
        md = re.sub(r"<sup>(.*?)</sup>", r"^\1^", md)
        md = re.sub(r"</?mark>", "", md)

    md = re.sub(r"\n{3,}", "\n\n", md)
    (out / (pdf.stem + ".md")).write_text(md, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dir", nargs="?", default=".", help="folder with PDFs (default: current folder)")
    ap.add_argument("-o", "--out-dir", help="output folder (default: <dir>/notes)")
    ap.add_argument("--format", choices=["jpg", "png"], default="jpg", help="figure format (default: jpg)")
    ap.add_argument("--dpi", type=int, default=150, help="figure resolution (default: 150)")
    ap.add_argument("--min-size", type=int, default=300,
                    help="drop images whose longer side is below this many pixels (default: 300)")
    ap.add_argument("--lite", action="store_true", help="replace inline HTML (<sup>, <mark>) with plain markdown")
    ap.add_argument("--force", action="store_true", help="re-convert even if the .md already exists")
    a = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)  # keep stdout/stderr in order when piped

    src = pathlib.Path(a.dir).resolve()
    out = pathlib.Path(a.out_dir).resolve() if a.out_dir else src / "notes"

    pdfs = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    if not pdfs:
        print(f"No PDF files in {src}")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    failed, done, skipped = [], 0, 0
    for i, pdf in enumerate(pdfs, 1):
        if (out / (pdf.stem + ".md")).exists() and not a.force:
            print(f"[{i}/{len(pdfs)}] skip    {pdf.name}")
            skipped += 1
            continue
        print(f"[{i}/{len(pdfs)}] convert {pdf.name}", flush=True)
        try:
            convert(pdf, out, a.dpi, a.format, a.min_size, a.lite)
            done += 1
        except Exception as e:  # keep going with the remaining PDFs
            print(f"  FAILED: {type(e).__name__}: {e}", file=sys.stderr)
            failed.append(pdf.name)
        finally:  # no leftover empty <name>.img/ (failed PDF, or no figures kept)
            try:
                (out / (pdf.stem + ".img")).rmdir()
            except OSError:  # not empty or does not exist
                pass

    print(f"\nDone: converted {done}, skipped {skipped}, failed {len(failed)}  ->  {out}")
    if failed:
        print("Failed:\n  " + "\n  ".join(failed), file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
