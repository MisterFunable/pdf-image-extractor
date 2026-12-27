# PDF Image Extractor

Extract clean product photos from PDFs, no text, no logos, just the base image.

## Why This Exists

I keep links to Bandai Metal Build instruction manual PDFs on [mydollinventory.com](https://mydollinventory.com), and plain URLs don't look great. Each PDF has a high-res product photo embedded on the first page, buried alongside logos, text, and layout elements. This tool extracts just the clean image so I can display the links with a nice preview instead of a boring list.

## How It Works

PDF pages aren't flat images, they're containers holding multiple embedded objects (images, fonts, vector paths). Each object is stored as an **XObject** with its own resolution, color space, and compression. The product photo is always the largest embedded image (by pixel area) on the page, separate from the small logo graphics and text.

The script opens each PDF with `pikepdf`, scans the target page's XObjects, finds the biggest one, and extracts it directly. Because it reads the raw embedded image data rather than rendering the page, you get the original photo without any overlaid text or logos.

### The CMYK Challenge

About 15% of these PDFs store their images in CMYK color space (intended for print). Two issues come up:

1. **CMYK JPEGs are inverted** — Adobe's convention stores CMYK JPEG data with inverted channel values (0 = full ink, 255 = no ink). Without correcting this, you get a photographic negative.

2. **Naive conversion looks wrong** — A simple `CMYK → RGB` formula produces oversaturated colors with color-shifted backgrounds. The script uses ICC color profiles (macOS system `Generic CMYK Profile.icc`) for perceptual-intent conversion, which produces accurate, natural colors.

## Technologies Used

- **Python 3.11 or later** — Script runtime
- **pikepdf** — PDF object-level access and image extraction
- **Pillow** — Image decoding, CMYK→RGB conversion via ICC profiles
- **Bash** — PDF download helper script
- **Claude Code** — AI-assisted development

## Setup

```bash
# Install dependencies
make install

# Or manually
pip install -r requirements.txt
```

## Usage

### Full pipeline

```bash
make all        # install deps → download PDFs → extract images
```

### Step by step

```bash
make download   # download PDFs to downloaded-pdfs/
make extract    # extract images to extracted-images/
```

### CLI options

```bash
# Defaults: page 1, PNG format
python3 extract-images.py

# Extract from page 2 instead
python3 extract-images.py --page 2

# Output as JPEG
python3 extract-images.py --format jpeg

# Custom directories
python3 extract-images.py --input-dir my-pdfs --output-dir my-images
```

| Flag | Default | Description |
|------|---------|-------------|
| `--page` | `1` | Page number to extract from |
| `--format` | `png` | Output format (`png` or `jpeg`) |
| `--input-dir` | `downloaded-pdfs` | Source PDF directory |
| `--output-dir` | `extracted-images` | Destination image directory |

The script is idempotent — it skips images that already exist. Delete an output file to re-extract it. Images from other pages are saved as `<name>-page2.png`, and so on.

### Cleanup

```bash
make clean-images   # remove extracted images only
make clean          # remove both PDFs and images
```
