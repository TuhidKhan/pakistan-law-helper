"""
Step 2: PDF Loader & Text Cleaner (utils/loader.py)
--------------------------------------------------
Yeh file data/raw_laws/ folder se PDF files parhti hai,
unmein se page numbers aur har page par repeat hone wali lines hatati hai,
aur saaf text ko data/clean_laws/ folder mein .txt files ke taur par save karti hai.
"""

from collections import Counter
from pathlib import Path
import re
import pdfplumber


# Project ke folders ke paths (relative to law_helper/)
RAW_LAWS_DIR = Path("data/raw_laws")
CLEAN_LAWS_DIR = Path("data/clean_laws")


def is_page_number_line(line: str) -> bool:
    """
    Check karta hai ke kya yeh line sirf ek page number hai.
    Example: 'Page 1 of 7', '2 | Pag e', ya akela number '5'.
    """
    text = line.strip()
    if not text:
        return False

    # Pattern 1: 'Page 1 of 7' ya 'Page 2'
    if re.match(r"^page\s+\d+(\s+of\s+\d+)?$", text, flags=re.IGNORECASE):
        return True

    # Pattern 2: '1 | Page' ya '2 | Pag e' (KP PDFs mein 'Pag e' space ke saath aata hai)
    if re.match(r"^\d+\s*\|\s*p\s*a\s*g\s*e$", text, flags=re.IGNORECASE):
        return True

    # Pattern 3: Line mein sirf akela number ho (jaise '3')
    if re.match(r"^\d{1,4}$", text):
        return True

    return False


def find_repeating_lines(pages_lines: list[list[str]]) -> set[str]:
    """
    Woh lines dhoondhta hai jo kai pages par bar-bar repeat hoti hain
    (jaise har page ke upar law ka title ya 'Updated till ...').
    """
    # Agar PDF bahut chhoti hai (3 se kam pages), to repeat check zaroori nahi
    if len(pages_lines) < 3:
        return set()

    # Har line kitne alag-alag pages par aayi, yeh count karo
    page_counts = Counter()
    for lines in pages_lines:
        unique_lines_on_page = {line.strip() for line in lines if line.strip()}
        for line in unique_lines_on_page:
            page_counts[line] += 1

    # Jo line kam az kam 3 pages par (ya 40% pages par) aaye, usay repeating header/footer maano
    threshold = max(3, int(len(pages_lines) * 0.4))
    repeating = {
        line for line, count in page_counts.items()
        if count >= threshold and len(line) < 120
    }
    return repeating


def clean_pdf_text(pdf_path: Path) -> str:
    """
    Ek PDF file se saare pages ka text nikalta hai,
    page numbers aur repeating lines hatata hai, aur saaf text return karta hai.
    """
    pages_lines: list[list[str]] = []

    # Step A: pdfplumber se har page ki lines nikalo
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            raw_text = page.extract_text() or ""
            lines = raw_text.splitlines()
            pages_lines.append(lines)

    # Step B: Repeat hone wali header/footer lines pehchano
    repeating_lines = find_repeating_lines(pages_lines)

    # Step C: Har page ki lines ko filter aur clean karo
    cleaned_pages: list[str] = []
    for lines in pages_lines:
        good_lines: list[str] = []
        for line in lines:
            stripped = line.strip()

            # Page number wali line hatao
            if is_page_number_line(stripped):
                continue

            # Har page par repeat hone wali line hatao
            if stripped in repeating_lines:
                continue

            # 'Updated till ...' wali line hatao
            if re.match(r"^updated\s+till\b", stripped, flags=re.IGNORECASE):
                continue

            good_lines.append(stripped)

        page_text = "\n".join(good_lines).strip()
        if page_text:
            cleaned_pages.append(page_text)

    # Saare pages ko jod do aur extra khali lines kam kar do
    full_text = "\n\n".join(cleaned_pages)
    full_text = re.sub(r"\n{3,}", "\n\n", full_text)
    return full_text.strip()


def load_all_pdfs(raw_dir: Path = RAW_LAWS_DIR, clean_dir: Path = CLEAN_LAWS_DIR) -> list[Path]:
    """
    raw_dir mein maujood saari PDFs ko clean karke clean_dir mein .txt save karta hai.
    """
    clean_dir.mkdir(parents=True, exist_ok=True)
    pdf_files = sorted(raw_dir.glob("*.pdf"))

    if not pdf_files:
        print(f"Koi PDF file nahi mili: {raw_dir}")
        return []

    saved_files: list[Path] = []
    for pdf_path in pdf_files:
        print(f"Processing: {pdf_path.name} ...")
        cleaned_text = clean_pdf_text(pdf_path)

        # Output file ka naam same rakho, bas .pdf ki jagah .txt
        out_path = clean_dir / f"{pdf_path.stem}.txt"
        out_path.write_text(cleaned_text, encoding="utf-8")
        saved_files.append(out_path)
        print(f"  -> Saved: {out_path} ({len(cleaned_text)} characters)")

    return saved_files


if __name__ == "__main__":
    load_all_pdfs()
