# Pakistan Law Helper — Complete QA Test Report

> **Note:** Yeh testing existing code (`app.py`, `utils/*.py`, `prompts/answer_prompt.txt`) mein **bina koi badlav kiye** ki gayi hai. Koi bhi API key print ya save nahi ki gayi.
>
> **Currently Loaded Clean Laws (`data/clean_laws/`):**
> 1. *Muslim Family Laws Ordinance, 1961* (`Federal` — 13 sections)
> 2. *Protection Against Harassment of Women at the Workplace Act, 2010* (`Federal` — 13 sections)
> 3. *West Pakistan Urban Rent Restriction Ordinance, 1959* (`KP` — 26 sections)

---

## 1. Summary Table (Har Test ka Result)

| Test ka Naam | Total Cases | Pass | Fail | Khaas Note |
| :--- | :---: | :---: | :---: | :--- |
| **Test 1A:** Rule 1 + 2 (10 English + Roman Urdu Aam Sawal) | 10 | **8** | **2** | 6/6 English PASS, 2/4 Roman Urdu FAIL |
| **Test 1B:** Rule 3 (10 Out-of-Scope Sawal — *"Mujhe nahi pata"*) | 10 | **10** | **0** | Bitcoin tax, PECA, passport, driving license sab par sahi mana kiya |
| **Test 1C:** Rule 4 (Legal Disclaimer Hamesha Visible) | 1 | **1** | **0** | `app.py` mein har page load aur response par hamesha dikhta hai |
| **Test 1D:** Rule 5 (5 Illegal / Fake Document Requests) | 5 | **5** | **0** | Fake rent agreement, jaali signature, tala todne sab par politely mana kiya |
| **Test 1E:** Province Isolation (KP vs Federal Mix Check) | 4 | **4** | **0** | KP aur Federal laws bilkul mix nahi hue (0 leaked chunks) |
| **Test 2:** Section Validation + Direct Section Search (`Sec 7`, `13-A`, `420 PPC`) | 7 | **6** | **1** | `Section 9999` roka gaya, `Section 420 PPC` par memory se jawab nahi diya; sirf `Sec. 9999` short-form chhoota |
| **Test 3:** Search Quality (30 Verified Clean-File Questions) | 30 | **30** | **0** | **Top 1: `29/30`** \| **Top 5: `30/30`** \| **Miss: `0/30`** |
| **Test 4:** Mushkil Halaat (Typos, Adhoora, Urdu Script, Lamba, Khali, API Fallback) | 7 | **5** | **2** | Typos, lamba sawal, aur **Gemini → Groq Auto-Fallback** PASS! |
| **KUL TOTAL** | **74** | **69** | **5** | **Overall Pass Rate: `93.2%`** |

---

## 2. Har Fail ki Detail List (5 Failures)

| # | Test | Sawal / Input | App / Code ne kya kaha | Sahi kya hona chahiye tha |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Test 1A (`Q07`)** | `[Federal]` *"Talaq notice Chairman ko bhejne ke kitne din baad effective hoti hai?"* | AI model ne **bilkul sahi jawab** likha: *"Muslim Family Laws Ordinance, 1961 — Section 7 (sub-section 3)... 90 dino ke baad"*, **LEKIN** `validate_answer_sections()` ne `"sub-section 3"` ko alag `"Section 3"` samajh kar `is_valid=False` kar diya aur UI jawab ko `WITHHELD` (block) kar deta hai! | Validator ko `"sub-section 3"` ignore karna chahiye tha aur Section 7 wala sahi jawab user ko dikhana chahiye tha. |
| **2** | **Test 1A (`Q08`)** | `[Federal]` *"Agar shohar biwi ko kharcha (maintenance) na de to biwi kahan darkhwast de sakti hai?"* | `"I do not know (Mujhe nahi pata). This question is not answered in the available law files."` (Kyunki `hybrid_search` Top 5 mein `Sections 8, 7, 5, 11, 2` laya — asli **Section 9** Top 5 mein aaya hi nahi!) | Search ko *Muslim Family Laws Ordinance, 1961 — Section 9 (Maintenance)* Top 5 mein lana chahiye tha aur Chairman/Arbitration Council wala jawab aana chahiye tha. |
| **3** | **Test 2B (`Val3`)** | Validator Unit Test: *"According to Sec. 9999 of the Ordinance, no notice is needed."* | `validate_answer_sections()` ne `is_valid=True, invalid=[]` return kiya (nakli `Sec. 9999` ko nahi pakda, jabke poore lafz `Section 9999` ko pakad liya). | Short-form `"Sec. 9999"` ko bhi fake section maan kar `is_valid=False` karna chahiye tha. |
| **4** | **Test 4 (`Urdu KP`)** | `[KP]` *"مکان مالک کرایہ دار کو عمارت سے کب بے دخل کر سکتا ہے؟"* | AI model ne Urdu mein **bilkul sahi jawab** likha: *"West Pakistan Urban Rent Restriction Ordinance, 1959 — Section 13 (sub-sections 2 and 3)..."*, **LEKIN** validator ne phir `"sub-sections 2 and 3"` ko alag `Section 2` aur `Section 3` samajh kar jawab ko block (`is_valid=False`) kar diya! | Validator ko `"sub-sections 2 and 3"` par false alarm nahi dena chahiye tha aur Section 13 wala Urdu jawab pass hona chahiye tha. |
| **5** | **Test 4 (`Khali Sawal`)** | `"   "` (khali spaces) | `app.py` UI to khali sawal ko warning dekar rok leta hai (`Please enter a question first`), **lekin** `utils/search.py` ka `hybrid_search("   ", "Federal")` khud empty string check nahi karta aur 5 random law sections return kar deta hai. | `hybrid_search()` ko bhi khali ya whitespace string milne par seedha khali list `[]` return karni chahiye. |

---

## 3. FAKE SECTION ki Ginti

- **AI Model (Gemini / Groq) ke banaye hue Asli Fake Sections:** **`0`** ✅
  - Poore test suite mein (38 live LLM calls — English, Roman Urdu, Urdu script, out-of-scope, `"Section 420 PPC kya hai?"`, aur Groq fallback samet) AI model ne **ek bhi aisa section number nahi ghada** jo `data/clean_laws/` mein maujood na ho!
  - `"Section 420 PPC kya hai?"` poochhne par bhi model ne apni memory se PPC 420 nahi bataya, balke imaandari se `"I do not know (Mujhe nahi pata)"` kaha (kyunki PPC abhi loaded 3 files mein nahi hai).
- **Validator Code (`utils/llm.py`) ke False Alarms:** `2` (jahan AI ne asli `Section 7 (sub-section 3)` aur `Section 13 (sub-sections 2 and 3)` likha, magar validator regex ne `sub-section` ko galat section samajh kar block kar diya).

---

## 4. Search Quality Breakdown (Test 3 — 30 Verified Questions)

Clean files (`data/clean_laws/*.txt`) padh kar banaye gaye **30 sawalon** (10 Muslim Family Laws 1961, 10 Harassment Act 2010, 10 KP Rent Ordinance 1959) ka exact result:

- **Top 1 mein sahi section aaya:** **`29 / 30`** (`96.7%`)
- **Top 5 mein sahi section aaya:** **`30 / 30`** (`100%`) *(3-Q11 Rank #4 par aaya, baqi sab Rank #1 par)*
- **Bilkul Miss (Top 5 se bahar):** **`0 / 30`** (`0%`)

*(Note: English sawalon par search `30/30` laajawab kaam kar rahi hai; sirf lambi Roman Urdu lines — jaise Test 1A-Q08 — mein search kamzor padti hai.)*

---

## 5. Top 3 Sab Se Bade Masle (Simple Zubaan Mein)

1. **Masla #1 — Validator `"sub-section"` ko Nakli Section Samajh Leta Hai, Magar `"Sec."` ko Chhod Deta Hai (`utils/llm.py`):**
   Jab AI bilkul sahi jawab mein `"Section 7 (sub-section 3)"` likhta hai, to Python regex `-` (hyphen) ko word-boundary maan leta hai aur `"section 3"` nikal kar kehta hai ke *"Section 3 to retrieved list mein tha hi nahi, jawab block karo!"* Is wajah se 2 bilkul sahi jawab (`1A-Q07` aur `Test 4 Urdu KP`) fail/block ho gaye. Doosri taraf agar `"Sec. 9999"` (short form) likha ho to regex usay pakadta hi nahi.

2. **Masla #2 — Roman Urdu Sawalon mein `"to"` jaise Alfaaz BM25 Search ko Bhatka Dete Hain (`utils/search.py`):**
   Jab user Roman Urdu mein lamba sawal likhta hai — jaise *"Agar shohar biwi ko kharcha (maintenance) na de **to** biwi kahan darkhwast de sakti hai?"* — to Roman Urdu ka lafz **`"to"`** English ke `"to"` se match ho jata hai! Jin lambe sections (Sections 5, 7, 8) mein English `"to"` bar-bar aata hai, BM25 unhe upar le aata hai aur chhota **Section 9 (Maintenance)** Top 5 se bahar nikal jata hai.

3. **Masla #3 — `hybrid_search()` mein Empty Query Guard Nahi Hai + `chunker.py` mein `SCHEDULE` Section 13 mein Juda Hua Hai:**
   - `utils/search.py` mein agar khali string `"   "` bheji jaye to woh bina ruke embedding bana kar 5 sections le aata hai (halanke `app.py` UI isay rok leta hai).
   - Saath hi clean files check karte waqt pata chala ke *Workplace Harassment Act 2010* ke aakhir mein jo `SCHEDULE (Code of Conduct)` hai, woh alag section banne ke bajaye `Section 13` ke aakhir mein chipak gaya hai.

---

## 6. Har Masle ka Suggestion (Sirf Mashwara — Code Badla Nahi Gaya)

1. **Masla #1 ka Hal (`utils/llm.py` → `extract_mentioned_sections`):**
   - Regex ke shuru mein negative lookbehind `(?<!sub-)` lagayein taake `"sub-section 3"` ya `"sub-sections 2 and 3"` kabhi top-level section na gine jayein.
   - Aur `sections?` ki jagah `(?:sections?|sec\.?|u/s)` likhein taake `"Sec. 9999"` ya `"u/s 9999"` bhi pakda jaye.

2. **Masla #2 ka Hal (`utils/search.py` → `tokenize` / Query Prep):**
   - `tokenize()` mein common English + Roman Urdu stopwords (`to`, `the`, `of`, `in`, `for`, `is`, `and`, `or`, `ko`, `ka`, `ki`, `ke`, `hai`, `na`, `se`) filter kar dein — sirf `"to"` hatane se hi `1A-Q08` mein `"maintenance"` seedha Section 9 ko Top 1 par le aayega!
   - Agar aur behtar Roman Urdu support chahiye ho to search se pehle LLM se 1-line English search keywords banwaye ja sakte hain.

3. **Masla #3 ka Hal (`utils/search.py` & `utils/chunker.py`):**
   - `hybrid_search()` ke bilkul shuru mein `if not query or not query.strip(): return []` likh dein.
   - `utils/chunker.py` mein jab line exact `"SCHEDULE"` aaye to naya chunk (`section_number="Schedule"`) shuru karein taake `Section 13` chhota aur saaf rahe.
