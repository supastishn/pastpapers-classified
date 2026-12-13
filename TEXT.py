import re
import shutil
import subprocess
import tempfile
from pathlib import Path

FOLDER_MAPPINGS = [
    (Path("papers"), Path("papers_txt")),
    (Path("papers_BIO"), Path("papers_BIO_text")),
    (Path("papers_CHEM"), Path("papers_CHEM_text")),
    (Path("papers_PHYS"), Path("papers_PHYS_text")),
    (Path("papers_BUS"), Path("papers_BUS_text")),
    (Path("papers_ISL"), Path("papers_ISL_text")),
    (Path("papers_MATH"), Path("papers_MATH_text")),
]
STRIP_DOTTED_LINES = True


def clean_text(text: str) -> str:
    if STRIP_DOTTED_LINES:
        text = re.sub(r"[._]{5,}", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def ocr_single_page(pdf_path: Path, page_num: int) -> str:
    if not shutil.which("tesseract") or not shutil.which("pdftoppm"):
        return ""

    with tempfile.TemporaryDirectory() as tmpdir:
        prefix = Path(tmpdir) / "page"
        subprocess.run(
            [
                "pdftoppm",
                "-png",
                "-r", "200",
                "-f", str(page_num),
                "-l", str(page_num),
                str(pdf_path),
                str(prefix),
            ],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        pngs = sorted(Path(tmpdir).glob("page*.png"))
        if not pngs:
            return ""

        res = subprocess.run(
            ["tesseract", str(pngs[0]), "stdout", "-l", "eng"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return res.stdout.strip()


def extract_pdf_to_txt(pdf_path: Path) -> str:
    # Extract all pages at once using poppler's pdftotext (fast C++ binary)
    res = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    raw = res.stdout
    pages = raw.split("\f")[:-1] if raw.endswith("\f") else raw.split("\f")
    pages_text = []

    for i, page_text in enumerate(pages, start=1):
        text = page_text.strip()

        if text.upper() == "BLANK PAGE":
            continue

        # Fall back to Tesseract OCR only if the page has little/no embedded text
        if len(text) < 20:
            ocr_text = ocr_single_page(pdf_path, i)
            if ocr_text:
                text = ocr_text

        if text:
            pages_text.append(f"--- Page {i} ---\n{text}")

    return clean_text("\n\n".join(pages_text))


def extract_directory(input_dir: Path, output_dir: Path) -> int:
    if not input_dir.exists():
        print(f"[SKIP] Input directory '{input_dir}/' does not exist.")
        return 0

    output_dir.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(input_dir.glob("*.pdf"))

    if not pdfs:
        print(f"No PDFs found in '{input_dir}/'.")
        return 0

    extracted_count = 0
    for pdf_path in pdfs:
        out_path = output_dir / f"{pdf_path.stem}.txt"
        if out_path.exists() and out_path.stat().st_size > 0:
            print(f"[SKIP] {pdf_path.name} -> {out_path.name} (already exists)")
            continue
        extracted = extract_pdf_to_txt(pdf_path)
        out_path.write_text(extracted, encoding="utf-8")
        extracted_count += 1
        print(f"[OK] {pdf_path.name} -> {out_path.name}")

    print(f"Done! Extracted {extracted_count} new file(s) into '{output_dir}/'.")
    return extracted_count


def main():
    if not shutil.which("pdftotext"):
        print("Error: 'pdftotext' not found. Run: pkg install poppler")
        return

    total_extracted = 0
    for input_dir, output_dir in FOLDER_MAPPINGS:
        total_extracted += extract_directory(input_dir, output_dir)

    print(f"\nAll done! Extracted {total_extracted} new file(s) total.")


if __name__ == "__main__":
    main()
