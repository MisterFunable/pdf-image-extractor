import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pikepdf
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("extract_images", ROOT / "extract-images.py")
extract = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extract)


def add_image(pdf, page, name, size, color):
    image = Image.new("RGB", size, color)
    stream = pikepdf.Stream(pdf, image.tobytes(), Type=pikepdf.Name.XObject,
                            Subtype=pikepdf.Name.Image, Width=size[0], Height=size[1],
                            ColorSpace=pikepdf.Name.DeviceRGB, BitsPerComponent=8)
    page.Resources.XObject[name] = pdf.make_indirect(stream)


@pytest.fixture
def pdf_file(tmp_path):
    path = tmp_path / "pdfs" / "Zeta.pdf"
    path.parent.mkdir()
    pdf = pikepdf.new()
    for color in ("red", "blue"):
        page = pdf.add_blank_page()
        page.obj.Resources = pikepdf.Dictionary(XObject=pikepdf.Dictionary())
        add_image(pdf, page.obj, "/Logo", (10, 10), "white")
        add_image(pdf, page.obj, "/Photo", (40, 30), color)
    pdf.save(path)
    return path


def test_picks_the_largest_image_of_the_page(pdf_file):
    first = extract.extract_largest_image(pdf_file, 0)
    assert (first.size, first.getpixel((0, 0))) == ((40, 30), (255, 0, 0))
    assert extract.extract_largest_image(pdf_file, 1).getpixel((0, 0)) == (0, 0, 255)
    assert extract.extract_largest_image(pdf_file, 2) is None


def test_pages_get_their_own_files(pdf_file, tmp_path, monkeypatch):
    out = tmp_path / "out"
    for page in ("1", "2"):
        monkeypatch.setattr("sys.argv", ["x", "--input-dir", str(pdf_file.parent),
                                         "--output-dir", str(out), "--page", page])
        extract.main()
    assert sorted(p.name for p in out.iterdir()) == ["Zeta-page2.png", "Zeta.png"]


def test_download_list():
    items = json.loads((ROOT / "pdfs.json").read_text())
    names = [i["name"] for i in items]
    assert len(names) == len(set(names))
    assert all("\t" not in n and "\n" not in n for n in names)


FAKE_CURL = """#!/bin/bash
while [[ $# -gt 0 ]]; do case "$1" in -o) out="$2"; shift;; --) url="$2"; shift;; esac; shift; done
case "$url" in *good*) printf '%%PDF-1.7' > "$out";; *html*) printf '<html>' > "$out";; *) exit 22;; esac
"""


def test_downloads_only_real_pdfs_over_https(tmp_path):
    (tmp_path / "bin").mkdir()
    curl = tmp_path / "bin" / "curl"
    curl.write_text(FAKE_CURL)
    curl.chmod(0o755)
    (tmp_path / "download-pdfs.sh").write_text((ROOT / "download-pdfs.sh").read_text())
    (tmp_path / "pdfs.json").write_text(json.dumps([
        {"name": "A/B", "pdf": "https://x/good"}, {"name": "Page", "pdf": "https://x/html"},
        {"name": "Gone", "pdf": "https://x/404"}, {"name": "Plain", "pdf": "http://x/good"},
        {"name": "Local", "pdf": "manuals/good.pdf"}]))
    run = subprocess.run(["bash", str(tmp_path / "download-pdfs.sh"), str(tmp_path / "out")],
                         capture_output=True, text=True,
                         env={**os.environ, "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}"})
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["A_B.pdf"]
    assert "2 skipped, 2 failed" in run.stdout and run.returncode == 1
