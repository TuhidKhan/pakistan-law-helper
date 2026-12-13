# Pakistan Law Helper — Complete Project Guide (Beginner to Interview Ready)

> **Ek Sawal Jo Hum Poore Guide Mein Follow Karenge:**
> `"What is the punishment for hacking into someone's social media account?"`
> **Hamari App ka Verified Jawab:** *Prevention of Electronic Crimes Act (PECA), 2016 — Section 3* (3 mahine tak qaid, ya Rs. 50,000 tak jurmana, ya dono).

---

## Hissa 1: Poora Concept (Big Picture)

### 1.1 Yeh Project Kya Hai aur Kis Masle ka Hal Hai?

Aam Pakistani shehri ko jab koi qanooni sawal darpesh hota hai (jaise hacking, talaq ka tareeqa, ya kirayedar ka masla), to uske samne **3 bade masle** aate hain:

| Aam Aadmi ka Masla | Pakistan Law Helper Isay Kaise Hal Karta Hai | Project ki Asli File |
| :--- | :--- | :--- |
| **1. Sarkari PDFs bohot lambi aur mushkil English mein hoti hain** (jaise PPC ke 511 sections, Companies Act ke 401 pages). | App 20 official Pakistani laws (`3,213` sections) mein se **1 second mein exact section** dhoondh laati hai. | `utils/loader.py`, `utils/chunker.py`, `utils/search.py` |
| **2. Google ya aam AI chatbots galat ya Indian law (IPC) mila dete hain.** | App **sirf tumhari download ki hui official Pakistani PDFs** (`data/raw_laws/`) se jawab deti hai — bahar se ek lafz nahi leti. | `prompts/answer_prompt.txt` |
| **3. AI aksar nakli (fake) section numbers bana deta hai.** | Jawab dikhane se pehle Python code har section number ko asli retrieved sections se match karta hai — match na ho to jawab rok deta hai! | `utils/llm.py`, `app.py` |

**Asli Code ki Jhalak (`app.py`):**
```python
# Step 5: Sirf chune hue province (Federal ya KP) ke laws mein search karo
retrieved = hybrid_search(question.strip(), province=province, top_k=5)

# Step 6: AI model (Gemini -> Groq fallback) se sirf retrieved text par jawab lo
answer, model_used = generate_answer(question.strip(), retrieved)

# Step 7: Check karo ke AI ne koi nakli section number to nahi likha
is_valid, invalid_secs = validate_answer_sections(answer, retrieved)
```

---

### 1.2 RAG Kya Hai? Normal Chatbot (ChatGPT) se Kya Farq Hai?

**RAG** ka poora naam hai: **R**etrieval-**A**ugmented **G**eneration. Iske 3 lafzon mein poora kaam chhupa hai:

1. **R — Retrieval (Dhoondhna):** Sawal aate hi `utils/search.py` hamari `3,213` law sections mein se sab se milte-julte **Top 5 sections** nikalta hai (jaise hacking wale sawal par **PECA 2016 — Section 3**).
2. **A — Augmented (Prompt mein Asli Saboot Jodna):** `utils/llm.py` un Top 5 asli sections ka text AI ke prompt (`prompts/answer_prompt.txt`) ke andar चिपका (paste kar) deta hai.
3. **G — Generation (Jawab Likhna):** AI model (Gemini ya Groq) apni yaaddasht use karne ke bajaye **sirf unhi 5 sections ko parh kar** aasan zubaan mein jawab likh deta hai.

#### Normal Chatbot vs Hamara RAG App

| Cheez | Normal Chatbot (jaise aam ChatGPT) | Hamara RAG App (`Pakistan Law Helper`) |
| :--- | :--- | :--- |
| **Jawab kahan se aata hai?** | Purani internet training memory se. | Sirf `data/clean_laws/chunks.json` aur `data/chroma_db/` se. |
| **Saboot (Proof) dikhta hai?** | Nahi — sirf chat text aata hai. | Haan — Law Name, Year, Section Number + side panel mein asli law ke alfaaz (`app.py`). |
| **Jawab na aata ho to?** | Aksar andaza (hallucination) laga deta hai. | Saaf bolta hai: `"I do not know. This question is not answered in the available law files."` |
| **Naya Amendment aaye to?** | Model ko pata hi nahi hota. | Bas nayi PDF `data/raw_laws/` mein daalo (jaise PECA 2025 Amendment ke Sections `2A–2X`!). |

**Asli Code ki Jhalak (`prompts/answer_prompt.txt`):**
```text
1. ONLY use the law sections provided below under "RETRIEVED LAW SECTIONS". Do NOT use your own memory or outside knowledge.
2. In every answer, clearly state the exact Law Name, Year, and Section Number(s)...
3. If the answer is NOT present in the provided law sections, reply ONLY with:
   "I do not know. This question is not answered in the available law files."

RETRIEVED LAW SECTIONS:
{context}

USER QUESTION:
{question}
```

---

### 1.3 Law ke Liye "Sirf Files Se Jawab" Wala Rule Kyun Zaroori Hai?

Qanoon (Law) mein **90% sahi jawab bhi 100% khatarnak** ho sakta hai. Agar hum AI ko apni memory se bolne ki ijazat dete, to yeh 4 badi ghaltiyan hotin:

1. **Nakli Section Numbers (Hallucination):** AI aत्म-vishwas (confidence) ke saath *"PECA Section 99"* likh sakta hai jo wajood hi nahi rakhta.
2. **Indian Law aur Pakistani Law ka Mix Hona:** Internet par Indian Penal Code (IPC) ka data bohot zyada hai; aam AI aksar Pakistani PPC ki jagah Indian IPC ki saza bata deta hai.
3. **Federal aur Provincial (KP) Qanoon ka Mix Hona:** Kiraye (Rent) aur Consumer Protection ke qawaneen har subay (province) ke alag hote hain.
4. **Purani Saza Batana:** Qanoon badalta rehta hai — sirf hamari latest official PDF hi asli saza bata sakti hai.

**Isiliye humne Do-Manzila Taala (2-Layer Lock) lagaya hai:**
- **Taala #1 (Prompt Lock — `prompts/answer_prompt.txt`):** AI ko sakhti se mana kiya ke bahar se kuch mat likho.
- **Taala #2 (Python Code Lock — `utils/llm.py`):** AI par andha bharosa nahi kiya! `validate_answer_sections()` AI ke jawab se har section number nikal kar check karta hai:

```python
# utils/llm.py — AI ke jawab ka har section number retrieved chunks se match karo
def validate_answer_sections(answer: str, retrieved_chunks: list[dict]) -> tuple[bool, list[str]]:
    valid_sections = {str(c["section_number"]).upper() for c in retrieved_chunks}
    mentioned = extract_mentioned_sections(answer)
    invalid = [sec for sec in mentioned if sec not in valid_sections]
    return (len(invalid) == 0), invalid
```

---

### 1.4 Aam Zindagi ki Misal se RAG Samjho: "Open-Book Exam"

Socho do students qanoon ka imtihan (exam) de rahe hain, aur sawal aaya hai:
> *"Kisi ke social media account mein bina ijazat ghusne (hacking) ki saza kya hai?"*

- **Student A (Normal Chatbot — Closed-Book Exam):** Kitab band hai. Woh 2 saal pehle parhi hui baaton se andaza lagata hai — kabhi sahi bolta hai, kabhi galat section likh aata hai.
- **Student B (Hamara RAG App — Open-Book Exam):** Iske samne mez par **20 asli qanoon ki kitabein** rakhi hain, aur isay sakht rule mila hai: *"Sirf kitab khol kar dekh kar likho, page/section number zaroor likho, aur kitab mein na mile to 'Nahi Pata' likh do!"*

#### Open-Book Exam ka Har Kadam = Hamare Project ki File

| Open-Book Exam mein Student B kya karta hai | Hamare Project mein Kaun Karta Hai | Hamare Sawal par Kya Hua |
| :--- | :--- | :--- |
| **1. Imtihan se pehle** kitabon ke safhe saaf karke har Section par sticky-tab lagata hai. | `utils/loader.py` + `utils/chunker.py` | `05_Prevention_of_Electronic_Crimes_Act_2016.pdf` ko saaf karke **Section 3** ka alag tukda (chunk) banaya. |
| **2. Sawal sunte hi** index se relevant 5 sections nikal kar samne khol leta hai. | `utils/search.py` (`hybrid_search`) | `"hacking social media account"` par **PECA 2016 — Section 3** (*Unauthorized access to information system or data*) Top 5 mein nikal laya. |
| **3. Khule hue section ko parh kar** chhota jawab aur section number likhta hai. | `utils/llm.py` (`generate_answer`) | Section 3 parh kar likha: *PECA 2016, Section 3 — up to 3 months imprisonment or Rs. 50,000 fine or both.* |
| **4. Paper jama karne se pehle** teacher check karta hai ke likha hua section khuli kitab mein waqai maujood hai ya nahi. | `utils/llm.py` (`validate_answer_sections`) + `app.py` | Check kiya ke `"3"` waqai retrieved sections mein tha → `VERIFIED` badge ke saath screen par dikha diya! |

---

## Hissa 2: Jo-Jo Concepts Is Project Mein Use Hue (16 Core Concepts)

Har concept ko ek hi sawal (`"What is the punishment for hacking into someone's social media account?"` → **PECA 2016, Section 3**) ke zariye samjho:

| # | Concept | Kya Hai (1 Line) | Kahan Use Hua | Hamare Sawal par Asli Misal | Agar Na Hota to Kya Bigarta? |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **1** | **PDF Text Extraction (`pdfplumber`)** | PDF ke safhon ke andar band text ko Python string mein bahar nikalna. | `utils/loader.py` (`clean_pdf_text`) | `05_Prevention_of_Electronic_Crimes_Act_2016.pdf` ke 39 pages se `99,770` characters nikale. | Python PDF file ko seedha parh hi nahi sakta (sirf binary bytes dikhte). |
| **2** | **Text Cleaning** | Har page ke upar/neeche repeat hone wale titles aur page numbers (`Page 1 of 39`, `2 \| Pag e`) hatana. | `utils/loader.py` (`is_page_number_line`, `find_repeating_lines`) | PECA ke har safhe se page numbers aur `Updated till...` hataya taake Section 3 ka text beech se ganda na ho. | Section ke beech mein `"Page 14 of 39"` ghus jata aur search ko kachra milta. |
| **3** | **Section-Wise Chunking** | Lambi kitab ko fixed words (300 words) par kaatne ke bajaye **qanooni Section Headings (`3.`, `13-A.`)** par kaatna. | `utils/chunker.py` (`split_into_sections`) | PECA ko `81` poore sections mein kaata; **Section 3** poora ek chunk bana (beech se toota nahi). | 300-word cut lagta to Section 3 ka jurm ek tukde mein aur uski `"three months / Rs. 50,000"` saza agle tukde mein kat jati! |
| **4** | **Metadata** | Har chunk ke saath uska **ID card** (`law_name`, `year`, `section_number`, `province`) chipkana. | `utils/chunker.py` (`parse_law_metadata`) & `chunks.json` | Section 3 ke chunk par `{law_name: "Prevention of Electronic Crimes Act", year: 2016, section_number: "3", province: "Federal"}` laga. | AI ko text to milta magar woh bata hi na pata ke yeh kis qanoon, kis saal, aur kis subay ka section hai. |
| **5** | **Embeddings** | Text ke **matlab (meaning)** ko `384` numbers ki list (vector) mein badalna (English + Urdu dono ke liye). | `utils/search.py` (`paraphrase-multilingual-MiniLM-L12-v2`) | User ne `"hacking social media account"` likha aur qanoon mein `"unauthorized access to information system"` likha tha — numbers kareeb hone se dono match ho gaye! | Computer sirf exact lafz `"hacking"` dhoondhta, aur PECA mein `"hacking"` lafz na milne par khaali hath laut aata! |
| **6** | **ChromaDB (Vector DB)** | Hazaron chunks ke embeddings (numbers) ko disk par save karke 1 second mein nearest-meaning vectors dhoondhna. | `utils/search.py` (`data/chroma_db/`) | `3,213` chunks ke vectors `data/chroma_db/chroma.sqlite3` mein save hain; app start hote hi ready milte hain. | Har baar app kholne par 20 laws ke `3,213` embeddings dobara banane mein 10–15 minute lag jate! |
| **7** | **BM25 (Exact-Word Search)** | Sawal ke exact alfaaz aur section numbers ko gin kar match karne wala classic keyword search. | `utils/search.py` (`BM25Okapi`) | Jab koi `"punishment"`, `"information system"`, ya `"Section 3 PECA"` likhta hai to BM25 exact alfaaz turant pakad leta hai. | Sirf embeddings par rehte to `"Section 13-B"` aur `"Section 13-A"` ek jaise dikhte aur ghalat section aa jata. |
| **8** | **Hybrid Search + RRF** | Meaning Search (ChromaDB) aur Exact Search (BM25) dono ki rankings ko `1 / (60 + rank)` formula se milana. | `utils/search.py` (`hybrid_search`) | Hacking sawal par ChromaDB ne `"unauthorized access"` pakda aur BM25 ne `"punishment"` — RRF ne PECA Section 3 ko Top par la khada kiya! | Ek search ki kamzori doosri search poori na kar paati (jaise `"penalty for theft"` par dekha tha). |
| **9** | **Stopwords & Synonyms** | Faltu aam lafz (`what, is, the, ko, ka, hai, to`) hatana aur aam lafz mein qanooni lafz (`penalty -> punishment`) jodna. | `utils/search.py` (`STOPWORDS`, `QUERY_SYNONYMS`) | `"What is the..."` hat gaya, aur agar user `"saza"` ya `"penalty"` likhe to `"punishment"` khud jud kar Section 3 se match hota hai. | Lambe sections jinmein `"the"`, `"is"`, `"to"` 50 baar aata hai, woh BM25 mein chhote asli section ko hara dete! |
| **10** | **Province Filter** | Search ko sirf user ke chune hue jurisdiction (`"Federal"` ya `"KP"`) tak mehdood rakhna. | `utils/search.py` (`where={"province": province}`) & `app.py` | User ne `"Federal"` chuna to KP ke 55 chunks search se pehle hi bahar ho gaye (`3,158` Federal chunks mein search hua). | Federal aur KP ke qanoon ek hi jawab mein mix ho jate (jo qanooni taur par badi ghalti hai). |
| **11** | **LLM System Prompt** | AI model ke liye alag text file mein likha gaya sakht qanoon-nama (5 Rules). | `prompts/answer_prompt.txt` | AI ko batata hai: sirf `{context}` (PECA Sec 3) se likho, Law + Year + Section likho, na mile to `"I do not know"` bolo. | AI apni marzi se lambe bhashan, legal advice, ya bahar ki baatein likhna shuru kar deta. |
| **12** | **Temperature (`0.1`)** | AI ki creativity / tukke-baazi ko control karne wala knob (`0.0` = bilkul strict, `1.0` = full creative). | `utils/llm.py` (`TEMPERATURE = 0.1`) | `0.1` hone ki wajah se AI kahani nahi banata, seedha `"three months imprisonment or Rs. 50,000 fine"` likhta hai. | High temperature (`0.8+`) par AI har baar alag andaaz mein likhta aur ghalat baat jodne ka khatra barh jata. |
| **13** | **Section Number Validation** | AI ke jawab mein likhe har section (`Section`, `Sec.`, `s.`, `u/s`) ko retrieved chunks se match karna. | `utils/llm.py` (`extract_mentioned_sections`, `validate_answer_sections`) | AI ne `"Section 3"` likha → code ne check kiya ke `"3"` retrieved Top 5 mein tha → `is_valid = True`! Agar `"Sec. 99"` likhta to block ho jata. | AI agar ek bhi nakli section bol deta to user ko ghalat qanooni hawaala chala jata. |
| **14** | **API Fallback (Gemini → Groq)** | Pehla AI provider (Gemini) rate-limit ya error de to bina ruke doosre provider (Groq) par switch hona. | `utils/llm.py` (`generate_answer`) | Free Gemini ki minute limit khatam hote hi `except` block turant `call_groq()` chala kar jawab le aata hai. | Free API quota khatam hote hi live demo ya teacher ke samne app crash ho jati! |
| **15** | **`.env` & `st.secrets`** | Secret API keys ko code se bahar local `.env` ya cloud `st.secrets` mein chhupa kar rakhna. | `.env`, `.gitignore`, `utils/llm.py` (`_get_secret`) | Code GitHub par public hai magar tumhari Gemini aur Groq keys kisi ko nazar nahi aatin. | GitHub par key leak hote hi bots chori kar lete aur provider tumhara account block kar deta. |
| **16** | **Streamlit UI** | Pure Python mein interactive web page (sidebar, input box, answer card, expandable source text) banana. | `app.py`, `.streamlit/config.toml` | Left par verified jawab (`PECA 2016 — Section 3`) aur right par PECA Section 3 ka asli qanooni text khul kar dikhta hai. | User ko terminal/command-line chalana padta; aam insaan app use hi na kar pata. |

---

## Hissa 3: Folder Structure (Kaun Kya Karta Hai aur Alag Kyun Hai?)

### 3.1 Har File aur Folder ka Kaam

| Folder / File | Kya Kaam Karti Hai | Alag File Mein Kyun Hai? | Agar Yeh Na Hoti To Kya Masla Hota? |
| :--- | :--- | :--- | :--- |
| `data/raw_laws/*.pdf` | Official sarkari Pakistani law PDFs yahan rakhi hain. | Raw data ko clean data aur code se alag rakhne ke liye. | Nayi law ya re-chunking ke waqt asli source PDF hi na milti. |
| `data/clean_laws/*.txt` | `loader.py` se saaf kiya hua plain text (bina page numbers/headers). | Taake chunker bar-bar bhari PDFs na khole, seedha fast `.txt` parhe. | Har chunker test par 400-page PDFs parhne mein 10 minute zaya hote! |
| `data/clean_laws/chunks.json` | Saare `3,213` sections + unka metadata (`law_name, year, section_number, province`). | BM25 keyword search aur UI sidebar laws list isi JSON se 0.1s mein load hoti hai. | BM25 chalane aur chunks inspect karne ka koi aasan zariya na rehta. |
| `data/chroma_db/` | Disk par save Vector Database (`chroma.sqlite3` + index). | Embeddings pehle se bane-banaye rakhne ke liye (cloud deploy ke liye). | App har startup par `3,213` embeddings dobara banati aur server hang ho jata. |
| `prompts/answer_prompt.txt` | AI ke 5 sakht rules aur `{context}` / `{question}` template. | Prompt badalne ke liye Python code chhedna na pare. | Prompt Python strings ke andar dafan ho jata aur parhna/sudharna mushkil hota. |
| `utils/loader.py` | Step 2: PDF → Clean `.txt` (headers, footers, page numbers safai). | Data cleaning ko chunking aur UI se bilkul alag rakhne ke liye. | Ganda PDF text seedha chunks mein chala jata. |
| `utils/chunker.py` | Step 3: Clean `.txt` → Section-wise chunks + metadata → `chunks.json`. | Qanooni regex (`13-A`, `*273.`, `£ 200.`, `SCHEDULE`) complex hai; alag hone se test aasan raha. | Sections fixed words par kat'te ya footnotes par toot jate. |
| `utils/search.py` | Step 4 & 5: ChromaDB + BM25 + Stopwords + Synonyms + RRF Hybrid Search. | Search engine ko UI aur LLM se independent rakhne ke liye (bina API key ke test ho sake). | Hum bina LLM kharch kiye 30/50 sawalon par search accuracy test hi na kar paate! |
| `utils/llm.py` | Step 6 & 7: `.env`/`st.secrets` keys, Gemini→Groq fallback, aur Section Validator. | AI call aur safety check ek jagah band hain. | `app.py` 600 lines ka khichdi code ban jata. |
| `app.py` | Step 8: Streamlit Web UI (Disclaimer, Province Menu, Answer Card, Side Sources). | Sirf dikhane (Presentation) ka kaam — baqi dimaag `utils/` mein hai. | Web interface hi na hota. |
| `tests/run_tests.py` & `questions_draft.csv` | Step 9: 5 Rules, Validator, 30-Search Benchmark, aur Fallback ka automated test. | App ko chhede baghair quality aur bugs pakadne ke liye. | `"Sec. 9999"` aur `"sub-section 3"` jaise chhupe hue bugs kabhi pakde na jate! |
| `requirements.txt` & `.gitignore` | Pinned libraries list (CPU torch samet) aur `.env` chhupane ka guard. | Cloud deployment aur security ke liye. | Cloud deploy fail hota aur `.env` API keys GitHub par leak ho jatin! |

### 3.2 Kaun Si File Kis File Ko Call Karti Hai (Arrow Flow Diagram)

```text
[1. OFFLINE DATA PIPELINE — Sirf Nayi PDF Add Karte Waqt Ek Baar Chalta Hai]

  data/raw_laws/*.pdf
         │
         ▼
   utils/loader.py      ──(saaf text banata hai)──▶  data/clean_laws/*.txt
                                                            │
                                                            ▼
   utils/chunker.py     ──(sections mein kaatta hai)─▶  data/clean_laws/chunks.json
                                                            │
                                                            ▼
   utils/search.py      ──(build_vector_db embeddings)▶ data/chroma_db/ (Disk DB)


[2. LIVE USER FLOW — Jab User Browser Mein Sawal Poochhta Hai]

   User Browser  ──▶  app.py (Streamlit UI)
                        │
                        ├──(1) call karta hai──▶ utils/search.py :: hybrid_search()
                        │                           ├── parhta hai: data/clean_laws/chunks.json (BM25)
                        │                           └── parhta hai: data/chroma_db/ (ChromaDB Meaning)
                        │
                        ├──(2) call karta hai──▶ utils/llm.py :: generate_answer()
                        │                           ├── parhta hai: prompts/answer_prompt.txt
                        │                           ├── keys leta hai: .env ya st.secrets
                        │                           └── call karta hai: Gemini API ──(fail ho to)──▶ Groq API
                        │
                        └──(3) call karta hai──▶ utils/llm.py :: validate_answer_sections()
                                                    └── Sahi ho to Answer + Side Law Text dikhao!
```

---

## Hissa 3B: Important Code aur Functions (Har Function ki Chhoti Cheergarh)

### 3B.1 Sab Bade Functions ka Master Table

| Function ka Naam | Kis File Mein | Kya Kaam Karta Hai (1–2 Line) | Input Kya Leta Hai | Output Kya Deta Hai | Hamare Hacking Sawal par Misal |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `is_page_number_line()` | `utils/loader.py` | Check karta hai ke line sirf page number (`Page 5 of 39`, `2 \| Pag e`, `14`) to nahi. | `line: str` | `True` ya `False` | `"Page 14 of 39"` → `True` (hata do). |
| `find_repeating_lines()` | `utils/loader.py` | Jo chhoti line 40%+ pages par repeat ho usay header/footer pehchanta hai. | `pages_lines: list[list[str]]` | `set[str]` | `{"THE PREVENTION OF ELECTRONIC CRIMES ACT, 2016"}` |
| `clean_pdf_text()` | `utils/loader.py` | PDF khol kar page numbers, repeating headers aur `Updated till` saaf karta hai. | `pdf_path: Path` | Poora saaf `str` | PECA PDF → `99,770` saaf characters. |
| `parse_law_metadata()` | `utils/chunker.py` | Filename se `law_name`, `year`, aur `province` (`KP` ya `Federal`) nikalta hai. | `file_path: Path` | `dict` | `05_Prevention_of_Electronic_Crimes_Act_2016.txt` → `{law_name: "Prevention of Electronic Crimes Act", year: 2016, province: "Federal"}` |
| `find_body_start_index()` | `utils/chunker.py` | Shuru ki `CONTENTS` fihrist skip karke `"enacted as follows"` / `"Order:—"` ke baad asli Section 1 dhoondhta hai. | `lines: list[str]` | `int` (line index) | PECA ki `CONTENTS` skip karke line `65` (asli Sec 1) deta hai. |
| `split_into_sections()` | `utils/chunker.py` | Regex, footnote-trim, currency-wrap guard aur Schedule rules se har section ka alag chunk banata hai. | `text: str, meta: dict` | `list[dict]` (chunks) | PECA → `81` chunks (jis mein `section_number: "3"` poora maujood hai). |
| `expand_query_synonyms()` | `utils/search.py` | Query mein `penalty/saza/jurmana/qaid` ho to qanooni synonym (`punishment/fine/imprisonment`) jodta hai. | `query: str` | Expanded `str` | Agar `"penalty for hacking"` ho → `"penalty for hacking punishment"`. |
| `tokenize()` | `utils/search.py` | Text ko chhote lafzon mein tod kar English + Roman Urdu `STOPWORDS` hatata hai. | `text: str` | `list[str]` | `"What is the punishment for hacking..."` → `['punishment', 'hacking', 'into', 'someone', 's', 'social', 'media', 'account']` |
| `hybrid_search()` | `utils/search.py` | Province filter laga kar ChromaDB (Meaning) + BM25 (Keywords) ko RRF formula se jod kar Top 5 chunks deta hai. | `query, province, top_k=5` | `list[dict]` (Top 5) | Top 5 mein **PECA (2016) Section 3** le aata hai! |
| `generate_answer()` | `utils/llm.py` | `answer_prompt.txt` mein Top 5 chunks bhar kar `temp=0.1` par Gemini (ya fail hone par Groq) se jawab leta hai. | `question, retrieved_chunks` | `(answer, model_used)` | `("Prevention of Electronic Crimes Act, 2016 — Section 3...", "Gemini (...)")` |
| `extract_mentioned_sections()` | `utils/llm.py` | AI ke jawab se `Section`, `Sec.`, `Sec`, `s.`, `u/s` ke baad aane wale saare section numbers nikalta hai. | `answer: str` | `list[str]` | `"...PECA, 2016 — Section 3..."` → `['3']` |
| `validate_answer_sections()` | `utils/llm.py` | Jawab ke section numbers ko Top 5 retrieved sections se match karta hai. | `answer, retrieved_chunks` | `(is_valid, invalid_list)` | `['3']` Top 5 mein hai → `(True, [])` |

---

### 3B.2 Important Code Blocks (Line-by-Line Beginner Comments ke Saath)

#### 1. `utils/loader.py` — PDF Safai (`clean_pdf_text`)
```python
# Har page ki har line ko check karo
for line in lines:
    stripped = line.strip()
    # Agar line sirf page number hai ('Page 1 of 39' ya '2 | Pag e') to chhod do
    if is_page_number_line(stripped):
        continue
    # Agar line 40% se zyada pages par repeat hui hai (header/footer) to chhod do
    if stripped in repeating_lines:
        continue
    # 'Updated till 22.8.2022' jaisi line bhi hata do
    if re.match(r"^updated\s+till\b", stripped, flags=re.IGNORECASE):
        continue
    # Saaf line ko bacha kar rakh lo
    good_lines.append(stripped)
```
- **Hacking Sawal ke Liye Kya Kiya:** `05_Prevention_of_Electronic_Crimes_Act_2016.pdf` se page headers hata kar **Section 3** ka bilkul saaf paragraph tayyar kiya.

#### 2. `utils/chunker.py` — Section Heading Regex + `"1500."` Footnote & `"£ 200."` Bugs ka Hal
```python
# Heading pattern: '*' ya '1[' ke baad section number ('3.', '13-A.', '295A.') pakadta hai
SECTION_HEADING_RE = re.compile(
    r"^(?:\*|\d+\[\s*)*(\d+(?:-?[A-Z]{1,2})?)(?:\.\s+|\s+(?=\(\d+\)))(.+)$"
)

# Bug Fix A ('£ 200.'): Agar pichhli line '£' ya 'Rs.' par khatam hui to yeh paison ki raqam hai, section nahi!
wrapped_currency = bool(re.search(r"(?:£|\$|\brs\.?|\brupees)\s*$", prev_nonempty_line, re.I))

# Bug Fix B (Contract Act 129->200): Agar jump > 2 hai magar agla asli section (130.) neeche maujood hai, to jump fake hai!
if is_next_number and sec_base_num > highest_section_num + 2:
    if upcoming_plain_nums.get(highest_section_num + 1, -1) > b_idx:
        is_next_number = False

# Bug Fix C ('1500.' = footnote '1' + section '500'): Shuru ke 1-2 digits hata kar check karo
for trim in (1, 2):
    candidate = sec_num_str[trim:]  # '1500' -> '500'
```
- **Hacking Sawal ke Liye Kya Kiya:** PECA ke `CONTENTS` ko `find_body_start_index()` se skip kiya, `2A..2X` aur `3.` ko alag-alag kaata, aur `{law_name: "Prevention of Electronic Crimes Act", year: 2016, section_number: "3", province: "Federal"}` chunk banaya.

#### 3. `utils/search.py` — Stopwords, Synonyms aur RRF Hybrid Search Formula
```python
# Step A: Aam lafz ('penalty'/'saza') ho to qanooni lafz ('punishment') jodo
search_query = expand_query_synonyms(query)

# Step B: Meaning search (ChromaDB) se Top 15 semantic ranks lo (sirf selected province mein)
sem_results = collection.query(query_embeddings=query_emb, n_results=15, where={"province": province})

# Step C: Stopwords hata kar BM25 keyword search ke scores nikalo
query_tokens = tokenize(search_query)
bm25_scores = bm25.get_scores(query_tokens)

# Step D: Reciprocal Rank Fusion (RRF) — dono searches ke ranks ko ek score mein jodo
for rank, cid in enumerate(sem_ids, start=1):
    rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (60 + rank)
for rank, idx in enumerate(bm25_ranked_indices[:15], start=1):
    if bm25_scores[idx] > 0:
        cid = make_chunk_id(prov_chunks[idx])
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (60 + rank)
```
- **Hacking Sawal par Kya Leta/Deta Hai:**
  - **Input:** `query="What is the punishment for hacking into someone's social media account?", province="Federal"`
  - **Output:** Top 5 chunks ki list jisme **PECA (2016) Section 3** (`Unauthorized access to information system or data`) shamil hota hai!

#### 4. `utils/llm.py` — Gemini → Groq Auto-Fallback & Section Validator
```python
# 1. Pehle low temperature (0.1) par Gemini API try karo
if gemini_key:
    try:
        answer = call_gemini(full_prompt, gemini_key)
        if answer:
            return answer, f"Gemini ({GEMINI_MODEL})"
    except Exception as exc:
        errors.append(f"Gemini failed: {exc}")

# 2. Agar Gemini ki limit khatam ho ya error aaye, to khud-ba-khud Groq par switch ho jao!
if groq_key:
    answer = call_groq(full_prompt, groq_key)
    return answer, f"Groq ({GROQ_MODEL})"
```
- **Validator (`extract_mentioned_sections`):** `Section`, `Sec.`, `Sec`, `s.`, `u/s` sab pakadta hai:
  - **Input:** `"Prevention of Electronic Crimes Act, 2016 — Section 3: Whoever with dishonest intention gains unauthorized access..."`
  - **Output:** `extract_mentioned_sections` → `['3']` → `validate_answer_sections` → `(True, [])`!

#### 5. `app.py` — Disclaimer, Province Menu, Verified Answer & Matching Side Sources
```python
# Rule 4: Disclaimer har waqt page ke top par bina kisi 'if' ke hamesha dikhta hai
st.markdown('<div class="disclaimer">Yeh sirf information hai, legal advice nahi...</div>', unsafe_allow_html=True)

# Validator fail hua to jawab chhupa lo (WITHHELD)
if not result["is_valid"]:
    st.markdown('<span class="pill stop">WITHHELD</span>...', unsafe_allow_html=True)
# Jawab files mein na ho to peela 'NOT FOUND' dikhao aur right side par unrelated sections mat dikhao
elif "do not know" in result["answer"].lower():
    st.markdown('<span class="pill warn">NOT FOUND IN LAW FILES</span>...', unsafe_allow_html=True)
# Sab sahi ho to hara 'VERIFIED' card aur right side par sirf cited section (PECA Sec 3) ka asli text dikhao!
```

---

## Hissa 4: Ek Sawal ka Poora Safar (Search Bar se Jawab Dikhne Tak — 10 Steps)

Maan lo user ne sidebar mein **`Federal`** chuna aur search box mein likha:
> **`"What is the punishment for hacking into someone's social media account?"`**

Ab dekho parde ke peeche **1 se 10 tak** kya hota hai:

| Step | Kaun Si File / Function Chalta Hai | Andar Kya Gaya → Bahar Kya Nikla | Yeh Step Kyun Hota Hai? | Is Step Mein Kya Ghalat Ho Sakta Hai? |
| :-: | :--- | :--- | :--- | :--- |
| **1** | `app.py` (`ask_clicked` button check) | Raw text gaya → `question.strip()` ne check kiya ke sawal khali to nahi. | Khali button dabane par API call zaya na ho. | Agar user ne ghalat province (`KP`) chuna ho to Federal PECA wahan nahi milega! |
| **2** | `utils/search.py` (`prov_chunks` filter) | `3,213` kul chunks → filter hokar sirf **`3,158` Federal chunks** bache (`55` KP chunks bahar). | Federal aur KP laws ko mix hone se rokne ke liye. | Law load karte waqt metadata mein province ghalat likha gaya ho. |
| **3** | `utils/search.py` (`expand_query_synonyms` + `tokenize`) | Sawal se `what, is, the, for` stopwords hate → saaf keywords bane: `['punishment', 'hacking', 'into', 'someone', 's', 'social', 'media', 'account']`. | Faltu lafz (`the`, `is`) BM25 ko bhatka na dein. | Agar Roman Urdu mein aisa aam lafz ho jo stopwords mein nahi hai, to noise aa sakti hai. |
| **4** | `utils/search.py` (ChromaDB Meaning Search) | Sawal `384` numbers (vector) mein badla → `data/chroma_db/` se `where={"province": "Federal"}` laga kar **15 sabse kareebi meaning chunks** nikle. | PECA mein `"hacking"` lafz nahi hai balke `"unauthorized access to information system"` hai — meaning search yeh rishta pakadti hai! | Bohot chhota ya be-maani sawal ho to meaning vector kamzor banta hai. |
| **5** | `utils/search.py` (BM25 Keyword Search) | Keywords ko `3,158` Federal chunks mein gina → Top 15 exact-word matches nikle (jinmein `"punishment"` waghera aaya). | Exact qanooni alfaaz aur section numbers pakadne ke liye. | User bilkul alag synonyms use kare jo dictionary aur law text dono mein na hon. |
| **6** | `utils/search.py` (RRF Fusion → Top 5) | Dono Top-15 lists par `1/(60 + rank)` laga → sabse zyada score wale **Top 5 Chunks** bahar aaye (jis mein **PECA 2016 — Section 3** hai!). | Meaning aur exact words dono ki taqat jodne ke liye. | Agar sahi section Top 5 mein hi na aaya, to aage AI kabhi sahi jawab nahi de payega. |
| **7** | `utils/llm.py` (`format_context` + `load_prompt_template`) | Top 5 chunks + user sawal `prompts/answer_prompt.txt` ke `{context}` aur `{question}` mein bhare gaye. | AI ko "Open-Book" safhe aur 5 sakht rules ek saath dene ke liye. | Context bohot bada ho jaye to free API ki token limit hit ho sakti hai. |
| **8** | `utils/llm.py` (`generate_answer` → Gemini / Groq) | Prompt + `temperature=0.1` Gemini ko gaya (fail ho to Groq ko) → jawab aaya: *"Prevention of Electronic Crimes Act, 2016 — Section 3: up to 3 months imprisonment or Rs. 50,000 fine or both."* | Mushkil qanooni English parh kar insaan ke samajhne layak seedha jawab likhne ke liye. | Dono APIs ka internet ya key invalid ho to `RuntimeError` card dikhega. |
| **9** | `utils/llm.py` (`validate_answer_sections`) | Jawab se `['3']` nikala aur Top 5 retrieved sections (`{..., '3', ...}`) se match kiya → **`(True, [])`**. | Check karne ke liye ke AI ne koi farzi section number to nahi ghada. | Agar AI `"Section 3 (sub-section 1)"` likhe to `-` boundary ki wajah se `"1"` bhi check hota hai. |
| **10** | `app.py` (Render UI) | Left par hara **`VERIFIED`** Answer Card + Model badge, Right par **PECA (2016) — Section 3** ka asli law text expander, aur upar **Disclaimer**! | User ko jawab ke saath asli sarkari alfaaz ka saboot dikhane ke liye. | — |

---

### Aakhir Mein 3 Alag Halaat (3 Real Scenarios)

| Halaat (Scenario) | Misal Sawal | Search + AI Kya Karta Hai | Validator + `app.py` Screen Par Kya Dikhata Hai |
| :--- | :--- | :--- | :--- |
| **1. Jawab Mil Jaye (Happy Path)** | *"What is the punishment for hacking into someone's social media account?"* | Search **PECA 2016 Sec 3** laata hai → AI Sec 3 se 3 mahine qaid / Rs. 50,000 fine likhta hai. | Hara **`VERIFIED`** badge + Jawab + Right side par **PECA (2016) - Section 3** ka asli text! |
| **2. Jawab Files Mein Na Ho (`"Nahi Pata"`)** | *"Bitcoin par Pakistan mein tax kitna hai?"* (Income Tax Ordinance hamari files mein nahi hai) | Search zبردستی 5 qareebi chunks laata hai → AI parh kar dekhta hai Bitcoin tax kahin nahi hai → Rule 3 follow karke `"I do not know..."` bolta hai. | Peela **`NOT FOUND IN LAW FILES`** card + Right side par unrelated sections chhupa kar *"No matching law section was found"* warning! |
| **3. AI Nakli Section Likh De (Validator Block)** | Maan lo AI ghalti se likh de: *"According to Sec. 9999, hacking carries 20 years jail."* | `extract_mentioned_sections()` `'9999'` pakad leta hai → Top 5 mein `'9999'` nahi milta → `is_valid = False`! | Laal **`WITHHELD`** card (*"Safety check failed. Cited section 9999 not found..."*) — **galat jawab user ko dikhaya hi nahi jata!** |

---

## Bonus: Interview Prep, Real-Life Applications & Future Improvements

### A. 10 Interview Sawal aur Chhote, Asardaar Jawab

1. **Q: Tumhara Pakistan Law Helper project ek line mein kya hai?**
   **A:** Yeh ek strict citation-verified RAG web app hai jo 20 official Pakistani laws (`3,213` sections) se sawalon ka jawab exact Law Name, Year, aur Section Number ke saath deta hai aur har section citation ko code se verify karta hai.
2. **Q: Tumne fixed word-count (jaise 500 tokens) chunking kyun nahi use ki?**
   **A:** Qanoon mein fixed word-count section ko beech se tod deta hai (jurm upar reh jata hai aur saza agle chunk mein chali jati hai). Isliye humne regex se **section-heading chunking** ki taake har qanooni section poora aur salamat rahe.
3. **Q: Sirf ChromaDB vector search kafi kyun nahi tha? Hybrid search (BM25 + Vector) kyun lagaya?**
   **A:** Vector search *meaning* (`"hacking"` ↔ `"unauthorized access"`) acha pakadti hai, magar exact section numbers (`"Section 13-B"`) aur exact legal terms mein BM25 behtar hai. Dono ko **Reciprocal Rank Fusion (`1 / (60 + rank)`)** se jodne par 30-question benchmark mein `30/30` Top-5 accuracy mili.
4. **Q: PDFs clean aur chunk karte waqt sab se mushkil real-world bug kya aaya?**
   **A:** Do bade bugs aaye: (1) Sarkari PDFs mein footnote numbers section numbers se chipak gaye the (jaise Section 500 `"1500."` ban gaya tha), jise 1–2 leading digit trim aur sequential check se hal kiya; (2) Contract Act Sec 129 mein `"£\n200. C fails to pay."` agli line par wrap hokar nakli Section 200 ban gaya tha, jise currency-wrap aur lookahead guard se theek kiya.
5. **Q: Hallucination (AI ka khud se nakli qanoon banana) kaise roka?**
   **A:** Teen layers se: (1) `temperature = 0.1`, (2) strict system prompt (`answer_prompt.txt`) jo `"I do not know"` bolne par majboor karta hai, aur (3) post-generation regex validator (`validate_answer_sections`) jo jawab ke har section number ko retrieved chunks se match karta hai aur mismatch par jawab block (`WITHHELD`) kar deta hai.
6. **Q: `"What is the penalty for theft?"` par pehle Section 379 neeche kyun chala gaya tha?**
   **A:** Kyunki PPC 1860 mein `"penalty"` ki jagah `"Punishment"` lafz use hua hai aur `"what, is, the, for"` stopwords lambe sections ko BM25 mein upar le ja rahe the. Stopwords hatane aur `penalty -> punishment` synonym expansion ke baad Section 379 seedha Rank `#1` par aa gaya.
7. **Q: Federal aur Provincial (KP) laws ko mix hone se kaise bachaya?**
   **A:** Har chunk ke metadata mein `province` (`"Federal"` ya `"KP"`) save kiya aur ChromaDB query (`where={"province": province}`) + BM25 corpus dono par search se pehle hard filter lagaya.
8. **Q: Free LLM APIs ki rate-limit ka masla kaise hal kiya?**
   **A:** `utils/llm.py` mein automatic provider fallback banaya — pehle Gemini (`gemini-3.5-flash-lite`) call hota hai, aur agar quota ya network error aaye to `try/except` bina user ko roke Groq (`openai/gpt-oss-120b`) par switch kar deta hai.
9. **Q: Streamlit Cloud par deploy karte waqt sab se bada challenge kya hota hai?**
   **A:** (1) `data/chroma_db/` ko pre-build karke commit karna taake startup par embeddings rebuild na hon, (2) CPU-only `torch` wheel lagana taake multi-GB CUDA libraries download na hon, aur (3) `os.getenv` ke saath `st.secrets` fallback dena.
10. **Q: Kaise prove karoge ke tumhara system waqai kaam karta hai?**
    **A:** Humne `tests/run_tests.py` mein 74 automated QA checks chalaye (5 Rules, fake `Sec. 9999` injection, 30-question search benchmark jisme `29/30` Top-1 aur `30/30` Top-5 aaye, province isolation, aur live Gemini→Groq failover) jisme AI ke banaye hue fake sections ki ginti **`0`** rahi.

---

### B. Yehi RAG Architecture Asli Duniya (Real Life) Mein Kahan Use Hota Hai?

| Concept / Component | Asli Duniya (Industry) Mein Kahan Use Hota Hai? |
| :--- | :--- |
| **Strict Grounded RAG ("Sirf files se jawab")** | **Company HR & Policy Bot:** Employees poochhte hain *"Maternity leave kitne din ki hai?"* — bot sirf company ke official HR handbook PDF se jawab deta hai. |
| **Section-Wise Chunking + Citations** | **Hospital Clinical Guidelines / Banking Compliance:** Doctor ya bank officer ko jawab ke saath exact *SBP Circular No. / Clause No.* dikhana zaroori hota hai. |
| **Metadata Filtering (jaise hamara `province` filter)** | **Multi-Tenant SaaS Customer Support:** Ek hi database mein 100 companies ka data hota hai, magar `where={"company_id": "X"}` filter har customer ko sirf uski company ke documents dikhata hai. |
| **Hybrid Search (Vector + BM25)** | **E-Commerce & Spare Parts Search:** User *"budget gaming laptop"* (meaning) bhi likhta hai aur exact model *"RTX-4060G15"* (exact keyword) bhi — hybrid search dono sambhalta hai. |
| **Post-Generation Output Validator** | **Fintech & Tax Assistants:** AI ke jawab mein likhe numbers/account codes ko database se match karke hi customer ko dikhaya jata hai. |
| **Multi-Provider LLM Fallback (Gemini → Groq)** | **Production AI Apps:** Jab OpenAI ya Gemini down ho jaye, to production apps customers ko error dikhane ke bajaye backup model par traffic mod deti hain. |

---

### C. 5 Cheezein Jo Is Project Mein Abhi Kamzor Hain (Aur Kaise Behtar Ho Sakti Hain)

1. **Constitution (Articles) aur CPC (Orders & Rules) Abhi Load Nahi Hain:**
   - *Behtari:* `chunker.py` mein `ORDER I..LI` ke andar Rule counter reset (`"Order VII, Rule 11"`) aur validator mein `Article / Order / Rule` citations add karke baqi dono laws bhi shamil ki ja sakti hain.
2. **Validator mein `"sub-section 3"` aur Cross-Reference Edge Case:**
   - *Behtari:* `utils/llm.py` ke `extract_mentioned_sections()` mein `(?<!sub-)` lagana (taake `"Section 7 (sub-section 3)"` mein `"3"` ko alag section na samjha jaye) aur retrieved section ke andar likhe cross-referenced sections (jaise CrPC 154 ke andar likha PPC 354) ko allow karna.
3. **Lambi Roman Urdu / Hinglish Queries:**
   - *Behtari:* Law files English mein hain, isliye theth Roman Urdu (*"malik makan kirayedar ko kab nikal sakta hai"*) mein exact keywords match nahi hote. Search se pehle ek chhota LLM query-translation step (Roman Urdu → English legal query) lagane se Hinglish 100% strong ho jayegi.
4. **Local `torch` Embedding Model ka Cloud RAM Size (~1 GB Free Tier Risk):**
   - *Behtari:* Streamlit free tier par RAM kam hoti hai; local `sentence-transformers` (`torch` ~520 MB + model ~457 MB) ki jagah Gemini Embedding API (`gemini-embedding-001`) use karne se app ka RAM usage 80% kam ho jayega.
5. **Single-Turn Sawal Jawab (Chat History / Follow-up Memory Nahi Hai):**
   - *Behtari:* Abhi har sawal naya hota hai. Agar user pehle *"What is PECA Section 3?"* poochhe aur agla sawal *"Is it bailable?"* poochhe, to pichhle sawal ka reference jod kar search karne (Conversational Query Rewriting) se follow-up sawal bhi chalne lagenge.
