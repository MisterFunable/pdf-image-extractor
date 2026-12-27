# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

A Python script that extracts the largest embedded image from a given page of PDF files. Built for Bandai Metal Build instruction manuals but works on any PDF with embedded images.

## Commands

```bash
make install    # pip install -r requirements.txt
make download   # bash download-pdfs.sh (fetches PDFs to downloaded-pdfs/)
make extract    # python3 extract-images.py (extracts to extracted-images/)
make test       # pytest
make all        # full pipeline: install → download → extract
```

`make test` runs the tests (needs `pip install pytest`). They cover picking the image, the page option and the download script, not how CMYK colors look: check the extracted PNGs for that.

## Architecture

This is a single-script project with two data-flow stages:

1. **download-pdfs.sh** reads `pdfs.json` (array of `{name, pdf}` objects), downloads each URL to `downloaded-pdfs/`
2. **extract-images.py** scans each PDF's target page for XObject images, picks the largest by pixel area, handles color conversion, saves to `extracted-images/`

### CMYK Color Handling (the tricky part)

~15% of PDFs use CMYK color space. Two codec-specific behaviors:

- **DCTDecode (JPEG)**: Adobe YCCK convention — channels are inverted. Must call `ImageChops.invert()` before converting to RGB.
- **JPXDecode (JPEG2000)**: Standard CMYK values — convert directly, no inversion.

Both go through ICC profile-based conversion (`_cmyk_to_rgb_image`) for accurate colors. The profile is loaded from macOS system paths at module level; falls back to naive `Pillow.convert("RGB")` if unavailable.

### Key detail

The `--page` CLI flag is 1-indexed (user-facing) but converted to 0-indexed internally (`page_index = args.page - 1`). The `extract_largest_image()` function takes a 0-based page number.
