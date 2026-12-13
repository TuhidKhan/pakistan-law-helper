"""
Step 9 Test: 50 In-Scope + 10 Out-of-Scope Questions (tests/test_search.py)
---------------------------------------------------------------------------
1. Default run: 50 in-scope sawalon par Hybrid Search check karta hai
   (bina API key ke chalta hai).
2. '--with-llm' flag ke saath: Poori RAG pipeline (Search + Gemini/Groq + Validation)
   ko 50 in-scope aur 10 'I don't know' sawalon par test karta hai.

Chalane ka tareeqa:
  python tests/test_search.py
  python tests/test_search.py --with-llm
"""

import argparse
import csv
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.search import hybrid_search


QUESTIONS_FILE = Path("tests/questions.csv")


def run_tests(with_llm: bool = False):
    with QUESTIONS_FILE.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    in_scope = [r for r in rows if r["expected_law"] != "NONE"]
    out_of_scope = [r for r in rows if r["expected_law"] == "NONE"]

    # --- Part 1: 50 In-Scope Search Test ---
    search_passed = 0
    for i, row in enumerate(in_scope, start=1):
        results = hybrid_search(row["question"], province=row["province"], top_k=5)
        matched_rank = next(
            (
                rank
                for rank, res in enumerate(results, start=1)
                if res["law_name"] == row["expected_law"]
                and res["section_number"] == row["expected_section"]
            ),
            None,
        )
        if matched_rank is not None:
            search_passed += 1
            print(f"Q{i:02d} [{row['province']}] Sec {row['expected_section']}: PASS (Rank #{matched_rank})")
        else:
            got = [(r["law_name"][:18], r["section_number"]) for r in results]
            print(f"Q{i:02d} [{row['province']}] Sec {row['expected_section']}: FAIL (Got: {got})")

    print(f"\nSearch Accuracy (Top 5): {search_passed}/{len(in_scope)}")

    if not with_llm:
        return

    # --- Part 2 (Optional --with-llm): Full RAG + 10 'I Don't Know' Test ---
    from utils.llm import generate_answer, validate_answer_sections

    llm_passed = 0
    for i, row in enumerate(in_scope, start=1):
        results = hybrid_search(row["question"], province=row["province"], top_k=5)
        ans, _ = generate_answer(row["question"], results)
        is_valid, _ = validate_answer_sections(ans, results)
        if is_valid and row["expected_section"].lower() in ans.lower():
            llm_passed += 1
        time.sleep(0.5)

    idk_passed = 0
    for j, row in enumerate(out_of_scope, start=1):
        results = hybrid_search(row["question"], province=row["province"], top_k=5)
        ans, _ = generate_answer(row["question"], results)
        lower = ans.lower()
        if "nahi pata" in lower or "do not know" in lower or "not covered" in lower:
            idk_passed += 1
            print(f"OOS-{j:02d}: PASS (Said I don't know)")
        else:
            print(f"OOS-{j:02d}: FAIL (Answered instead of saying I don't know: {ans[:80]})")
        time.sleep(0.5)

    print(f"\nFull RAG Accuracy: {llm_passed}/{len(in_scope)}")
    print(f"Out-of-Scope ('I don't know') Accuracy: {idk_passed}/{len(out_of_scope)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--with-llm", action="store_true", help="Run full LLM + 10 OOS tests")
    args = parser.parse_args()
    run_tests(with_llm=args.with_llm)
