# Pakistan Law Helper

A strict, citation-verified **RAG (Retrieval-Augmented Generation)** legal information assistant for Pakistani Law, built with **Streamlit**, **ChromaDB + BM25 Hybrid Search**, **Gemini / Groq automatic failover**, and **post-generation regex section validation**.

> **Disclaimer:** *Yeh sirf information hai, legal advice nahi. Apne case ke liye real lawyer se milein.* (This tool provides legal information grounded strictly in official statute texts, not legal advice.)

---

## Key Features & Corpus

- **20 Official Pakistani Statutes (`3,213` Section Chunks):**
  - **18 Federal Laws:** Pakistan Penal Code (1860), Code of Criminal Procedure (1898), Qanun-e-Shahadat Order (1984), Prevention of Electronic Crimes Act / PECA (2016), Companies Act (2017), Succession Act (1925), Contract Act (1872), Negotiable Instruments Act (1881), Transfer of Property Act (1882), Registration Act (1908), Sale of Goods Act (1930), Specific Relief Act (1877), Limitation Act (1908), Family Courts Act (1964), Payment of Wages Act (1936), Muslim Family Laws Ordinance (1961), Protection Against Harassment of Women at the Workplace Act (2010), Dissolution of Muslim Marriages Act (1939).
  - **2 Khyber Pakhtunkhwa (KP) Laws:** West Pakistan Urban Rent Restriction Ordinance (1959), KP Consumers Protection Act (1997).
- **Section-Heading Chunking (Never Fixed Word Count):** Preserves every legal provision whole with `law_name`, `year`, `section_number`, and `province` metadata.
- **Hybrid Retrieval (Reciprocal Rank Fusion):** Combines multilingual semantic vectors (`paraphrase-multilingual-MiniLM-L12-v2` in ChromaDB) with stopword-filtered & synonym-expanded `BM25Okapi` keyword search, strictly isolated by jurisdiction (`Federal` vs `KP`).
- **Zero-Hallucination Guardrails:** Low-temperature (`0.1`) strict prompt + automatic **Gemini → Groq** API fallback + regex citation validator (`validate_answer_sections`) that blocks any response citing an unretrieved section number.

---

## Quick Start (Run Locally)

1. **Clone & install dependencies:**
   ```powershell
   git clone https://github.com/TuhidKhan/pakistan-law-helper.git
   cd pakistan-law-helper
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure API keys:**
   Copy `.env.example` to `.env` and paste your free Gemini and/or Groq API keys:
   ```env
   GEMINI_API_KEY=your_gemini_key_here
   GROQ_API_KEY=your_groq_key_here
   ```
   *(On Streamlit Community Cloud, add `GEMINI_API_KEY` and `GROQ_API_KEY` under **App Settings → Secrets**.)*

3. **Run the Streamlit app:**
   ```powershell
   streamlit run app.py
   ```
   *(The pre-built `data/chroma_db/` and `data/clean_laws/chunks.json` are included so no embedding rebuild is needed on startup.)*

---

## Folder Structure

```text
pakistan-law-helper/
├── .streamlit/config.toml      # Custom UI theme
├── data/
│   ├── raw_laws/               # Place official law PDFs here for offline ingestion
│   ├── clean_laws/chunks.json  # 3,213 section-level chunks with metadata
│   └── chroma_db/              # Pre-built persistent ChromaDB vector index
├── docs/
│   └── PROJECT_EXPLAINED.md    # Complete beginner-to-interview architecture guide
├── prompts/
│   └── answer_prompt.txt       # Strict 5-rule system prompt template
├── utils/
│   ├── loader.py               # PDF extraction & repeating header/page-number cleaner
│   ├── chunker.py              # Legal section-heading & schedule chunker
│   ├── search.py               # ChromaDB + BM25 RRF hybrid search engine
│   └── llm.py                  # Gemini/Groq failover & regex citation validator
├── tests/
│   ├── questions.csv           # 50 in-scope + 10 out-of-scope evaluation set
│   ├── questions_draft.csv     # 55 verified multi-rule & search benchmark set
│   ├── run_tests.py            # Automated 74-case QA test runner
│   ├── test_search.py          # Search & RAG accuracy evaluator
│   └── test_report.md          # Detailed QA findings report
├── app.py                      # Streamlit web application
├── requirements.txt            # Pinned dependencies (CPU-only PyTorch)
└── .env.example                # Environment variable template
```

---

## Evaluation & Lessons Learned

- **Search Benchmark (`tests/run_tests.py` & `tests/test_search.py`):** `49/50` (`98%`) Top-5 retrieval on starter evaluation; `30/30` (`100%` Top-5, `29/30` Top-1) on the 30-question verified clean-file benchmark; **`0` hallucinated fake sections** across all live LLM tests.
- **What Did Not Work Initially (Real Engineering Challenges):**
  1. **PDF Footnote Superscripts & Wrapped Currency:** Government PDFs merged footnote numbers onto section numbers (e.g. `1500.` for Section `500`) and wrapped currency lines (`£\n200. C fails to pay.` inside Contract Act Sec 129). Fixed via leading-digit trimming and lookahead validation in `utils/chunker.py`.
  2. **Stopword & Terminology Mismatch (`penalty` vs `punishment`):** 19th-century statutes use *"punishment"* rather than *"penalty"*, and common stopwords (`the`, `is`, `to`) inflated BM25 scores on long sections. Adding stopword filtering and legal synonym expansion moved PPC Section 379 (Theft) directly to Rank `#1`.
  3. **Abbreviated & Sub-Section Citations:** Regex validation needed to catch short forms (`Sec.`, `s.`, `u/s`) while distinguishing sub-section references.

---

## Author

Developed by **Tuhid Khan** — [LinkedIn](https://www.linkedin.com/in/tuhid-khan/) | [GitHub](https://github.com/TuhidKhan)
