"""
Step 4 & 5: Embeddings, ChromaDB & Hybrid Search (utils/search.py)
-------------------------------------------------------------------
Step 4: Chunks ko multilingual embeddings mein badal kar ChromaDB (disk) par save karta hai.
Step 5: Hybrid Search chalata hai:
  1. Meaning search (ChromaDB vector search)
  2. Exact words / section number search (BM25)
  Dono ko Reciprocal Rank Fusion (RRF) se jodta hai aur province filter lagata hai
  taake Federal aur KP ke laws kabhi mix na hon.
"""

import json
from pathlib import Path
import re
import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


CHUNKS_FILE = Path("data/clean_laws/chunks.json")
CHROMA_DIR = Path("data/chroma_db")
COLLECTION_NAME = "pakistan_laws"

# Multilingual model jo English aur Urdu dono ke meaning samajhta hai
EMBEDDING_MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

# Model ko ek baar load karke memory mein rakhenge taake har sawal par dubara load na ho
_EMBEDDING_MODEL: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    """Embedding model ko sirf ek baar load karta hai."""
    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is None:
        _EMBEDDING_MODEL = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _EMBEDDING_MODEL


def load_chunks(chunks_file: Path = CHUNKS_FILE) -> list[dict]:
    """chunks.json se saare section chunks load karta hai."""
    if not chunks_file.exists():
        raise FileNotFoundError(f"Chunks file nahi mili: {chunks_file}. Pehle chunker.py chalayein.")
    return json.loads(chunks_file.read_text(encoding="utf-8"))


def get_chroma_collection(chroma_dir: Path = CHROMA_DIR):
    """Disk par save ChromaDB client aur collection kholta hai."""
    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))
    return client.get_or_create_collection(name=COLLECTION_NAME)


def make_chunk_id(chunk: dict) -> str:
    """Har chunk ke liye ek unique ID banata hai."""
    return f"{chunk['province']}_{chunk['law_name']}_{chunk['year']}_sec_{chunk['section_number']}"


def build_vector_db(rebuild: bool = False):
    """
    Chunks ko numbers (embeddings) mein badal kar disk par ChromaDB mein save karta hai.
    Agar database pehle se disk par maujood hai to dubara nahi banata (jab tak rebuild=True na ho).
    """
    collection = get_chroma_collection()

    if collection.count() > 0 and not rebuild:
        print(f"ChromaDB pehle se disk par save hai ({collection.count()} chunks). Dubara nahi banaya.")
        return collection

    chunks = load_chunks()
    print(f"Embedding model load ho raha hai: {EMBEDDING_MODEL_NAME} ...")
    model = get_embedding_model()

    documents = [chunk["text"] for chunk in chunks]
    metadatas = [
        {
            "law_name": chunk["law_name"],
            "year": int(chunk["year"]),
            "section_number": str(chunk["section_number"]),
            "province": chunk["province"],
        }
        for chunk in chunks
    ]
    ids = [make_chunk_id(chunk) for chunk in chunks]

    print(f"{len(documents)} sections ke embeddings ban rahe hain...")
    embeddings = model.encode(documents, show_progress_bar=False).tolist()

    if rebuild and collection.count() > 0:
        existing_ids = collection.get()["ids"]
        if existing_ids:
            collection.delete(ids=existing_ids)

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    print(f"Saved {collection.count()} chunks to ChromaDB on disk -> {CHROMA_DIR}")
    return collection


# Fix 1: Common English aur Roman Urdu stopwords jo search ko bhatkate hain
STOPWORDS = {
    # English
    "what", "is", "the", "for", "of", "to", "in", "and", "or", "a",
    # Roman Urdu
    "ko", "ka", "ki", "ke", "hai", "na", "se",
}


# Fix 2: Aam alfaaz ko qanooni alfaaz se jodne ke liye chhota synonym dictionary
QUERY_SYNONYMS = {
    "penalty": "punishment",
    "saza": "punishment",
    "jurmana": "fine",
    "qaid": "imprisonment",
}


def expand_query_synonyms(query: str) -> str:
    """Agar sawal mein penalty/saza/jurmana/qaid aaye to uska qanooni synonym query mein jodta hai."""
    words = set(re.findall(r"\w+", query.lower()))
    extras = [
        syn for word, syn in QUERY_SYNONYMS.items()
        if word in words and syn not in words
    ]
    if not extras:
        return query
    return f"{query} {' '.join(extras)}"


def tokenize(text: str) -> list[str]:
    """BM25 ke liye text ko lowercase tokens mein todta hai aur stopwords hatata hai."""
    tokens = re.findall(r"\w+(?:-\w+)*", text.lower())
    return [t for t in tokens if t not in STOPWORDS]


def extract_section_numbers_from_query(query: str) -> set[str]:
    """
    Agar user ne sawal mein section number likha ho (jaise 'Section 7' ya 'sec 13-A'),
    to woh number nikalta hai taake exact section ko boost mil sake.
    """
    matches = re.findall(r"(?:section|sec|s\.?)\s*(\d+(?:-[a-zA-Z]+)?)", query, flags=re.IGNORECASE)
    return {m.upper() for m in matches}


def hybrid_search(query: str, province: str, top_k: int = 5) -> list[dict]:
    """
    Meaning search (ChromaDB) + Exact word search (BM25) ko mila kar top_k sections laata hai.
    Sirf chune hue province ('Federal' ya 'KP') ke andar hi search karta hai.
    """
    # Chunks ko sirf chune hue province ke liye filter karo (kabhi 2 provinces mix na hon)
    all_chunks = load_chunks()
    prov_chunks = [c for c in all_chunks if c["province"].lower() == province.lower()]
    if not prov_chunks:
        return []

    # Query mein zaroori qanooni synonyms jodo (e.g. penalty -> punishment)
    search_query = expand_query_synonyms(query)

    # --- Search 1: Meaning Search (ChromaDB) ---
    collection = get_chroma_collection()
    model = get_embedding_model()
    query_emb = model.encode([search_query], show_progress_bar=False).tolist()

    n_semantic = min(15, len(prov_chunks))
    sem_results = collection.query(
        query_embeddings=query_emb,
        n_results=n_semantic,
        where={"province": province},
    )
    sem_ids = sem_results["ids"][0] if sem_results["ids"] else []

    # --- Search 2: Exact Words Search (BM25) ---
    corpus_tokens = [
        tokenize(f"{c['law_name']} section {c['section_number']} {c['text']}")
        for c in prov_chunks
    ]
    bm25 = BM25Okapi(corpus_tokens)
    query_tokens = tokenize(search_query)
    bm25_scores = bm25.get_scores(query_tokens)

    # BM25 scores ke hisaab se rank nikalo (highest score = rank 1)
    bm25_ranked_indices = sorted(
        range(len(prov_chunks)),
        key=lambda i: bm25_scores[i],
        reverse=True,
    )

    # --- Combine with Reciprocal Rank Fusion (RRF) ---
    rrf_scores: dict[str, float] = {}
    chunk_by_id: dict[str, dict] = {make_chunk_id(c): c for c in prov_chunks}

    # Semantic ranks add karo
    for rank, cid in enumerate(sem_ids, start=1):
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (60 + rank)

    # BM25 ranks add karo (sirf jahan score > 0 ho)
    for rank, idx in enumerate(bm25_ranked_indices[:15], start=1):
        if bm25_scores[idx] > 0:
            cid = make_chunk_id(prov_chunks[idx])
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (60 + rank)

    # Agar user ne exact section number likha hai (e.g. 'Section 7'), to usay extra boost do
    queried_sections = extract_section_numbers_from_query(query)
    if queried_sections:
        for cid, chunk in chunk_by_id.items():
            if chunk["section_number"].upper() in queried_sections:
                rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 0.05

    # Top_k results ko score ke hisaab se sort karke return karo
    sorted_ids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)
    results: list[dict] = []
    for cid in sorted_ids[:top_k]:
        chunk = chunk_by_id[cid].copy()
        chunk["score"] = round(rrf_scores[cid], 5)
        results.append(chunk)

    return results


if __name__ == "__main__":
    build_vector_db()
