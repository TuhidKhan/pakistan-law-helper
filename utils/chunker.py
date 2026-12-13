"""
Step 3: Section-Based Chunker (utils/chunker.py)
------------------------------------------------
Yeh file data/clean_laws/*.txt files ko parhti hai aur unhe SIRF section headings
par todti hai (word count par kabhi nahi, taake koi section beech mein se na toote).

Har chunk ke saath 4 metadata fields save hote hain:
  - law_name       (jaise: "Muslim Family Laws Ordinance")
  - year           (jaise: 1961)
  - section_number (jaise: "7", "13-A")
  - province       ("Federal" ya "KP")
"""

import json
from pathlib import Path
import re


CLEAN_LAWS_DIR = Path("data/clean_laws")
CHUNKS_FILE = CLEAN_LAWS_DIR / "chunks.json"

# Section heading pehchanne ka pattern:
# Shuru mein kabhi '*' ya amendment bracket '1[' / '3[4[ ' ho sakta hai, phir number
SECTION_HEADING_RE = re.compile(
    r"^(?:\*|\d+\[\s*)*(\d+(?:-?[A-Z]{1,2})?)(?:\.\s+|\s+(?=\(\d+\)))(.+)$"
)

# Ek hi line mein kai omitted sections ki range (jaise CrPC mein '18 to 21. [...] Omitted')
SECTION_RANGE_RE = re.compile(
    r"^(?:\*|\d+\[)*(\d+)\s+(?:to|and)\s+(\d+)\.\s+(.+)$",
    flags=re.IGNORECASE,
)

# Law ke aakhir mein aane wale Schedule ki ALL-CAPS heading
# ('SCHEDULE', 'SCHEDULE I.__', 'THE FIRST SCHEDULE', 'THE SECOND SCHEDULE.—' sab pakadta hai)
SCHEDULE_HEADING_RE = re.compile(
    r"^(?:THE\s+)?((?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH)\s+SCHEDULE|SCHEDULE(?:\s+[IVX]+)?)(?:\s*$|[\._—\-]+)"
)

# Footnotes pehchanne ka pattern (jo asli section nahi hote, balke amendment notes hote hain)
FOOTNOTE_RE = re.compile(
    r"^(in\s+(sub-section|section|clause)|the\s+(words?|following\s+properties|w\.?\s*p\.)|"
    r"section[\s\-]+\d+|cause\s*\(|clause\s*\(|proviso\s+|"
    r"subs\.?|inserted|omitted|renumbered|added\s+by|add:|ins\s+by|for\s+the\s+words)",
    flags=re.IGNORECASE,
)


def parse_law_metadata(file_path: Path) -> dict:
    """
    File ke naam se law_name, year aur province nikalta hai.
    Example: '22_KP_West_Pakistan_Urban_Rent_Restriction_Ordinance_1959.txt'
      -> province='KP', year=1959, law_name='West Pakistan Urban Rent Restriction Ordinance'
    """
    stem = file_path.stem  # e.g. '15_Muslim_Family_Laws_Ordinance_1961'
    parts = stem.split("_")

    # Agar shuru mein serial number hai (jaise '15'), to usay hata do
    if parts and parts[0].isdigit():
        parts = parts[1:]

    # Agar 'KP' likha hai to province KP hai, warna Federal
    if parts and parts[0].upper() == "KP":
        province = "KP"
        parts = parts[1:]
    else:
        province = "Federal"

    # Aakhir mein 4-digit saal hota hai (jaise '1961')
    year = 0
    if parts and re.match(r"^\d{4}$", parts[-1]):
        year = int(parts[-1])
        parts = parts[:-1]

    law_name = " ".join(parts)
    return {
        "law_name": law_name,
        "year": year,
        "province": province,
    }


def find_body_start_index(lines: list[str]) -> int:
    """
    CONTENTS (fihrist) wala hissa chhod kar woh line dhoondhta hai
    jahan se asli law sections shuru hote hain (Act, Ordinance, ya President's Order).
    Agar 'enacted as\\nfollows' do lines mein toot gaya ho to usay bhi pehchanta hai.
    """
    for idx, line in enumerate(lines):
        lower = line.strip().lower()
        if (
            "enacted as follows" in lower
            or "following ordinance" in lower
            or "following order" in lower
            or re.match(r"^order\s*:[—\-⸺_]*$", lower)
        ):
            return idx + 1

        # Two-line wrap check (jaise Limitation Act mein 'It is hereby enacted as' + 'follows :-')
        if idx + 1 < len(lines):
            next_lower = lines[idx + 1].strip().lower()
            combined = f"{lower} {next_lower}"
            if (
                "enacted as follows" in combined
                or "following ordinance" in combined
                or "following order" in combined
            ):
                return idx + 2

    # Fallback: agar upar wali line na mile to 0 se shuru karo
    return 0


def extract_base_number(section_num: str) -> int:
    """
    '13-A' ya '7' mein se shuru ka integer (13 ya 7) nikalta hai,
    taake hum check kar sakein ke sections tarteeb se aage badh rahe hain.
    """
    match = re.match(r"^(\d+)", section_num)
    return int(match.group(1)) if match else 0


def split_into_sections(text: str, meta: dict) -> list[dict]:
    """
    Poore law text ko section headings par todta hai aur har section ka chunk banata hai.
    """
    lines = text.splitlines()
    start_idx = find_body_start_index(lines)

    chunks: list[dict] = []
    current_section: str | None = None
    current_lines: list[str] = []
    highest_section_num = 0
    in_schedule = False
    prev_nonempty_line = ""

    # Body mein maujood saare plain section numbers ka quick set (fake big jumps rokne ke liye)
    body_lines = lines[start_idx:]
    upcoming_plain_nums: dict[int, int] = {}
    for b_idx, b_line in enumerate(body_lines):
        b_strip = b_line.strip()
        if SCHEDULE_HEADING_RE.match(b_strip):
            break
        bm = re.match(r"^(?:\*|\d+\[\s*)*(\d+)\.\s+([A-Z“\"\[])", b_strip)
        if bm:
            upcoming_plain_nums.setdefault(int(bm.group(1)), b_idx)

    def flush_current():
        if current_section is not None and current_lines:
            chunks.append({
                "law_name": meta["law_name"],
                "year": meta["year"],
                "section_number": current_section,
                "province": meta["province"],
                "text": "\n".join(current_lines).strip(),
            })

    for b_idx, line in enumerate(body_lines):
        stripped = line.strip()

        # Agar sections ke baad ALL-CAPS SCHEDULE shuru ho jaye, to usay alag Schedule chunk banao
        sched_match = SCHEDULE_HEADING_RE.match(stripped)
        if sched_match and current_section is not None:
            flush_current()
            in_schedule = True
            base_label = sched_match.group(1).title()  # e.g. 'Schedule' ya 'Schedule I'
            existing_secs = {c["section_number"] for c in chunks}
            sched_label = base_label
            suffix = 2
            while sched_label in existing_secs:
                sched_label = f"{base_label} ({suffix})"
                suffix += 1
            current_section = sched_label
            current_lines = [stripped]
            prev_nonempty_line = stripped
            continue

        # Schedule ke andar ke table numbers ko naya section mat samjho
        if in_schedule:
            if stripped:
                current_lines.append(stripped)
                prev_nonempty_line = stripped
            continue

        # Check karo ke kahin omitted sections ki range to nahi (e.g. '18 to 21. Omitted')
        range_match = SECTION_RANGE_RE.match(stripped)
        if range_match:
            r_start, r_end = int(range_match.group(1)), int(range_match.group(2))
            max_jump = 2 if highest_section_num < 10 else 80
            if highest_section_num < r_start <= highest_section_num + max_jump and r_start < r_end <= r_start + 80:
                flush_current()
                current_section = f"{r_start}-{r_end}"
                highest_section_num = r_end
                current_lines = [stripped]
                prev_nonempty_line = stripped
                continue

        match = SECTION_HEADING_RE.match(stripped)

        # Agar pichhli line ke aakhir mein currency ('£', 'Rs.') tha aur number wrap hokar neeche aaya
        # (jaise Contract Act Sec 129 mein 'value of £\n200. C fails to pay.'), to woh section NAHI hai!
        wrapped_currency = bool(
            re.search(r"(?:£|\$|\brs\.?|\brupees)\s*$", prev_nonempty_line, flags=re.IGNORECASE)
        )

        is_new_section = False
        resolved_sec_str = ""
        if match and not wrapped_currency:
            sec_num_str = match.group(1)
            rest_of_line = match.group(2).strip()
            sec_base_num = extract_base_number(sec_num_str)

            # Footnote ko ghalti se section mat samjho
            if not FOOTNOTE_RE.match(rest_of_line):
                has_letter = bool(re.search(r"[A-Z]", sec_num_str))
                is_letter_subsection = (
                    sec_base_num == highest_section_num
                    and has_letter
                    and sec_num_str != current_section
                )
                max_jump = 2 if highest_section_num < 10 else 80
                is_next_number = (highest_section_num < sec_base_num <= highest_section_num + max_jump)

                # Agar jump > 2 hai (e.g. 129 -> 200), to check karo ke kahin agla asli section (130)
                # neeche maujood to nahi hai. Agar 130 aage maujood hai, to 200 fake inline number hai!
                if is_next_number and sec_base_num > highest_section_num + 2:
                    next_expected_pos = upcoming_plain_nums.get(highest_section_num + 1, -1)
                    if next_expected_pos > b_idx:
                        is_next_number = False

                if is_next_number or is_letter_subsection:
                    is_new_section = True
                    resolved_sec_str = sec_num_str
                elif sec_base_num > highest_section_num + max_jump:
                    # PDF Footnote Merge Fix: kabhi footnote digit section number se chipak jata hai
                    # (jaise '499' ke baad '1500.' = footnote '1' + section '500', ya '54' ke baad '655.' = '6' + '55').
                    # Shuru ke 1 ya 2 digits hata kar check karo ke kya agla expected section banta hai.
                    for trim in (1, 2):
                        if len(sec_num_str) > trim and sec_num_str[trim].isdigit() and sec_num_str[trim] != "0":
                            candidate = sec_num_str[trim:]
                            cand_base = extract_base_number(candidate)
                            cand_letter = bool(re.search(r"[A-Z]", candidate))
                            if (highest_section_num < cand_base <= highest_section_num + 2) or (
                                cand_base == highest_section_num and cand_letter and candidate != current_section
                            ):
                                is_new_section = True
                                resolved_sec_str = candidate
                                break

        if is_new_section and resolved_sec_str:
            flush_current()
            current_section = resolved_sec_str
            highest_section_num = extract_base_number(current_section)
            current_lines = [stripped]
        else:
            if current_section is not None and stripped:
                current_lines.append(stripped)

        if stripped:
            prev_nonempty_line = stripped

    # Aakhri section/schedule ko bhi save karna mat bhoolo
    flush_current()
    return chunks


def chunk_all_laws(clean_dir: Path = CLEAN_LAWS_DIR, out_file: Path = CHUNKS_FILE) -> list[dict]:
    """
    data/clean_laws/ ki saari .txt files ko sections mein tod kar chunks.json mein save karta hai.
    """
    txt_files = sorted(clean_dir.glob("*.txt"))
    all_chunks: list[dict] = []

    for txt_path in txt_files:
        meta = parse_law_metadata(txt_path)
        text = txt_path.read_text(encoding="utf-8")
        sections = split_into_sections(text, meta)
        all_chunks.extend(sections)
        sec_list = [s["section_number"] for s in sections]
        print(
            f"{meta['law_name']} ({meta['year']}, {meta['province']}): "
            f"{len(sections)} sections -> {sec_list}"
        )

    out_file.write_text(json.dumps(all_chunks, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTotal chunks saved: {len(all_chunks)} -> {out_file}")
    return all_chunks


if __name__ == "__main__":
    chunk_all_laws()
