"""
Step 6: LLM Answer Generator with Gemini + Groq Auto-Fallback (utils/llm.py)
---------------------------------------------------------------------------
Yeh file:
  1. .env file se GEMINI_API_KEY aur GROQ_API_KEY safely load karti hai.
  2. prompts/answer_prompt.txt se strict instructions parhti hai.
  3. Pehle Gemini API (low temperature = 0.1) se jawab leti hai.
  4. Agar Gemini ki limit/quota poori ho jaye ya error aaye, to automatically
     Groq API par switch kar deti hai!
"""

import os
from pathlib import Path
import re
from dotenv import load_dotenv
from google import genai
from google.genai import types
from groq import Groq


PROMPT_FILE = Path("prompts/answer_prompt.txt")

# Low temperature taake model andaza na lagaye aur sirf diye gaye text par rahe
TEMPERATURE = 0.1
# Model names can be overridden in .env (GEMINI_MODEL / GROQ_MODEL) when providers retire old models
load_dotenv()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def load_prompt_template(prompt_file: Path = PROMPT_FILE) -> str:
    """Alag file (prompts/answer_prompt.txt) se prompt template parhta hai."""
    if not prompt_file.exists():
        raise FileNotFoundError(f"Prompt file nahi mili: {prompt_file}")
    return prompt_file.read_text(encoding="utf-8")


def format_context(chunks: list[dict]) -> str:
    """Retrieved law sections ko saaf format mein jodta hai taake LLM parh sake."""
    if not chunks:
        return "No matching law sections were found."

    blocks: list[str] = []
    for c in chunks:
        header = f"[{c['law_name']}, {c['year']} | Province: {c['province']} | Section {c['section_number']}]"
        blocks.append(f"{header}\n{c['text']}")
    return "\n\n---\n\n".join(blocks)


def call_gemini(prompt: str, api_key: str) -> str:
    """Gemini API ko low temperature ke saath call karta hai."""
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=TEMPERATURE),
    )
    return (response.text or "").strip()


def call_groq(prompt: str, api_key: str) -> str:
    """Groq API ko low temperature ke saath call karta hai."""
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=TEMPERATURE,
    )
    return (response.choices[0].message.content or "").strip()


def _get_secret(name: str) -> str:
    """
    Reads a key from environment variables (.env locally) or Streamlit st.secrets (cloud).
    """
    val = os.getenv(name, "").strip()
    if val:
        return val
    try:
        import streamlit as st
        if name in st.secrets:
            return str(st.secrets[name]).strip()
    except Exception:
        pass
    return ""


def generate_answer(question: str, retrieved_chunks: list[dict]) -> tuple[str, str]:
    """
    Retrieved sections ki buniyad par LLM se jawab leta hai.
    Pehle Gemini try karta hai; agar limit/error aaye to automatically Groq par switch karta hai.
    Returns: (answer_text, model_used)
    """
    # .env ya Streamlit st.secrets se API keys load karo (code mein kabhi hardcode mat karo)
    load_dotenv()
    gemini_key = _get_secret("GEMINI_API_KEY")
    groq_key = _get_secret("GROQ_API_KEY")

    # Prompt tayyar karo
    template = load_prompt_template()
    context = format_context(retrieved_chunks)
    full_prompt = template.format(context=context, question=question)

    errors: list[str] = []

    # 1. Pehle Gemini try karo
    if gemini_key:
        try:
            answer = call_gemini(full_prompt, gemini_key)
            if answer:
                return answer, f"Gemini ({GEMINI_MODEL})"
        except Exception as exc:
            errors.append(f"Gemini failed: {exc}")

    # 2. Agar Gemini na chale ya limit poori ho jaye, to automatically Groq par switch karo
    if groq_key:
        try:
            answer = call_groq(full_prompt, groq_key)
            if answer:
                return answer, f"Groq ({GROQ_MODEL})"
        except Exception as exc:
            errors.append(f"Groq failed: {exc}")

    if not gemini_key and not groq_key:
        raise RuntimeError(
            "Koi API key nahi mili! .env file mein GEMINI_API_KEY ya GROQ_API_KEY set karein."
        )

    raise RuntimeError("Dono APIs fail ho gayin:\n" + "\n".join(errors))


def extract_mentioned_sections(answer: str) -> list[str]:
    """
    Step 7 Helper: Jawab mein likhe gaye har section number ko dhoondhta hai.
    Yeh 'Section', 'Sections', 'Sec.', 'Sec', 's.', aur 'u/s' sab formats pakadta hai.
    Example: 'Section 7', 'Sec. 13-A', 'u/s 9' -> ['7', '13-A', '9']
    """
    found: list[str] = []
    # Section likhne ke saare aam qanooni tareeqe (Section, Sec., Sec, s., u/s)
    sec_prefix = r"(?:sections?\s+|secs?\.\s*|secs?\s+|s\.\s*|u/s\.?\s*)"
    sec_num = r"\d+(?:-[A-Za-z]+)?"

    # 'Section 7', 'Sec. 9999', 'Sections 7 and 8', 'u/s 13-A' jaise phrases pakdo
    pattern = rf"\b{sec_prefix}({sec_num}(?:\s*(?:,|and|&)\s*(?:{sec_prefix})?{sec_num})*)"
    phrases = re.findall(pattern, answer, flags=re.IGNORECASE)

    for phrase in phrases:
        nums = re.findall(rf"\b({sec_num})\b", phrase)
        for num in nums:
            norm = num.upper()
            if norm not in found:
                found.append(norm)
    return found


def validate_answer_sections(answer: str, retrieved_chunks: list[dict]) -> tuple[bool, list[str]]:
    """
    Step 7: Answer Validation
    Jawab ke har section number ko retrieved sections se match karta hai.
    Agar model ne koi aisa section number likha jo retrieved chunks mein nahi tha,
    to is_valid=False return karta hai taake galat jawab user ko na dikhe.
    """
    valid_sections = {str(c["section_number"]).upper() for c in retrieved_chunks}
    mentioned = extract_mentioned_sections(answer)
    invalid = [sec for sec in mentioned if sec not in valid_sections]
    return (len(invalid) == 0), invalid


if __name__ == "__main__":
    # Quick manual test (Step 6 check karne ke liye)
    from utils.search import hybrid_search

    test_q = "What is the procedure for talaq?"
    chunks = hybrid_search(test_q, province="Federal", top_k=5)
    ans, provider = generate_answer(test_q, chunks)
    print(f"Model Used: {provider}\n")
    print(ans)
