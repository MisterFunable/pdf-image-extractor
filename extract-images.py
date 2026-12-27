#!/usr/bin/env python3
"""Extract the main product image from page 1 of Bandai instruction manual PDFs.

For each PDF, finds the largest embedded image (by pixel area) on page 0
and saves it to the output directory.
"""

import argparse
import sys
from io import BytesIO
from pathlib import Path

import pikepdf
from PIL import Image, ImageChops, ImageCms

# ICC-based CMYK→RGB transform for accurate color conversion.
# Falls back to naive Pillow conversion if no system CMYK profile is found.
_CMYK_PROFILE_PATHS = [
    "/System/Library/ColorSync/Profiles/Generic CMYK Profile.icc",  # macOS
    "/usr/share/color/icc/ghostscript/default_cmyk.icc",            # Linux
]
_cmyk_to_rgb = None
for _path in _CMYK_PROFILE_PATHS:
    try:
        _cmyk_prof = ImageCms.getOpenProfile(_path)
        _srgb_prof = ImageCms.createProfile("sRGB")
        _cmyk_to_rgb = ImageCms.buildTransform(
            _cmyk_prof, _srgb_prof, "CMYK", "RGB",
            renderingIntent=ImageCms.Intent.PERCEPTUAL,
        )
        break
    except (OSError, ImageCms.PyCMSError):
        continue


def _cmyk_to_rgb_image(cmyk_image: Image.Image) -> Image.Image:
    """Convert a CMYK PIL image to RGB using ICC profiles when available."""
    if _cmyk_to_rgb is not None:
        return ImageCms.applyTransform(cmyk_image, _cmyk_to_rgb)
    return cmyk_image.convert("RGB")


def extract_largest_image(pdf_path: Path, page_number: int = 0) -> Image.Image | None:
    """Extract the largest image from the given page of a PDF."""
    pdf = pikepdf.open(pdf_path)
    if page_number >= len(pdf.pages):
        print(f"only has {len(pdf.pages)} page(s)")
        pdf.close()
        return None
    page = pdf.pages[page_number]

    resources = page.get("/Resources", {})
    xobjects = resources.get("/XObject", {})

    best_image = None
    best_area = 0

    for name, xobj_ref in xobjects.items():
        xobj = xobj_ref
        if xobj.get("/Subtype") != "/Image":
            continue

        width = int(xobj.get("/Width", 0))
        height = int(xobj.get("/Height", 0))
        area = width * height

        if area <= best_area:
            continue

        try:
            pdfimage = pikepdf.PdfImage(xobj)
            pil_image = pdfimage.as_pil_image()

            if pil_image.mode == "CMYK":
                # CMYK JPEGs (DCTDecode) use Adobe's inverted YCCK convention —
                # channels must be inverted before conversion. JPEG2000 (JPXDecode)
                # stores standard CMYK and converts correctly as-is.
                image_filter = str(xobj.get("/Filter", ""))
                if "DCTDecode" in image_filter:
                    pil_image = ImageChops.invert(pil_image)
                pil_image = _cmyk_to_rgb_image(pil_image)
            elif pil_image.mode not in ("RGB", "RGBA", "L"):
                pil_image = pil_image.convert("RGB")

            best_image = pil_image
            best_area = area
        except Exception as e:
            print(f"  Warning: could not decode image {name} in {pdf_path.name}: {e}")

    pdf.close()
    return best_image


def main():
    parser = argparse.ArgumentParser(description="Extract product images from Bandai PDF manuals")
    parser.add_argument("--input-dir", default="downloaded-pdfs", help="Directory containing PDFs (default: downloaded-pdfs)")
    parser.add_argument("--output-dir", default="extracted-images", help="Directory for extracted images (default: extracted-images)")
    parser.add_argument("--format", choices=["png", "jpeg"], default="png", help="Output image format (default: png)")
    parser.add_argument("--page", type=int, default=1, help="Page number to extract from, starting at 1 (default: 1)")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    fmt = args.format
    page_index = args.page - 1
    if page_index < 0:
        print("Error: --page must be 1 or greater")
        sys.exit(1)

    if not input_dir.is_dir():
        print(f"Error: input directory '{input_dir}' does not exist")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(input_dir.glob("*.pdf"))
    if not pdfs:
        print(f"No PDF files found in {input_dir}")
        sys.exit(0)

    print(f"Processing {len(pdfs)} PDFs from {input_dir} -> {output_dir}")

    extracted = 0
    skipped = 0
    failed = 0

    for pdf_path in pdfs:
        stem = pdf_path.stem
        # Other pages get their own name, or page 1's image would count as done
        suffix = "" if args.page == 1 else f"-page{args.page}"
        out_path = output_dir / f"{stem}{suffix}.{fmt}"

        if out_path.exists():
            skipped += 1
            continue

        print(f"  {pdf_path.name} ...", end=" ", flush=True)

        try:
            image = extract_largest_image(pdf_path, page_index)
            if image is None:
                print("no image found")
                failed += 1
                continue

            save_kwargs = {}
            if fmt == "jpeg":
                save_kwargs["quality"] = 95
                if image.mode == "RGBA":
                    image = image.convert("RGB")

            image.save(out_path, **save_kwargs)
            print(f"OK ({image.size[0]}x{image.size[1]})")
            extracted += 1
        except Exception as e:
            print(f"FAILED: {e}")
            failed += 1

    print(f"\nDone: {extracted} extracted, {skipped} skipped, {failed} failed")


if __name__ == "__main__":
    main()
