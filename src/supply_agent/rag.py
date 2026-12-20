import json
import math
import httpx
import os
from functools import lru_cache

from supply_agent.paths import POLICIES_DIR, POLICY_INDEX, PROJECT_ROOT

OLLAMA_URL = "http://localhost:11434/api/embed"
EMBED_MODEL = "nomic-embed-text"
EMBED_BACKEND = os.getenv("EMBED_BACKEND", "ollama")
FASTEMBED_MODEL = "BAAI/bge-small-en-v1.5"


def chunk_markdown(text: str, source: str) -> list[dict]:
    """One chunk per '## ' section, each starting with the document title."""
    lines = text.strip().splitlines()
    title = lines[0].lstrip("# ").strip() if lines else source
    chunks, current = [], []
    for line in lines[1:]:
        if line.startswith("## ") and current:
            chunks.append(current)
            current = []
        current.append(line)
    if current:
        chunks.append(current)
    return [
        {"source": source, "text": f"{title}\n" + "\n".join(c).strip()}
        for c in chunks
        if "\n".join(c).strip()
    ]


def _embed_ollama(texts: list[str], batch_size: int = 4) -> list[list[float]]:
    vectors = []
    with httpx.Client(timeout=300, trust_env=False) as client:
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            try:
                r = client.post(OLLAMA_URL, json={"model": EMBED_MODEL, "input": batch})
                r.raise_for_status()
            except httpx.ConnectError:
                raise RuntimeError("Can't reach Ollama. Make sure the Ollama app is running.")
            except httpx.ReadTimeout:
                raise RuntimeError(
                    "Ollama is taking too long. Run 'ollama ps' to check it, or restart the Ollama app."
                )
            vectors += r.json()["embeddings"]
    return vectors


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def build_index() -> int:
    chunks = []
    for path in sorted(POLICIES_DIR.glob("*.md")):
        chunks += chunk_markdown(path.read_text(encoding="utf-8"), path.name)
    vectors = embed([c["text"] for c in chunks], kind="document")
    for chunk, vector in zip(chunks, vectors):
        chunk["embedding"] = vector
    POLICY_INDEX.write_text(json.dumps(chunks), encoding="utf-8")
    return len(chunks)


def search(query: str, k: int = 3) -> list[dict]:
    if not POLICY_INDEX.exists():
        raise FileNotFoundError("Policy index not found. Run: python scripts/build_policy_index.py")
    chunks = json.loads(POLICY_INDEX.read_text(encoding="utf-8"))
    q = embed([query], kind="query")[0]
    scored = [(cosine(q, c["embedding"]), c) for c in chunks]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [{"source": c["source"], "score": round(s, 3), "text": c["text"]} for s, c in scored[:k]]

def embed(texts: list[str], kind: str) -> list[list[float]]:
    """kind is 'document' when indexing, 'query' when searching."""
    if EMBED_BACKEND == "fastembed":
        return [v.tolist() for v in _fastembed_model().embed(texts)]
    prefix = "search_document: " if kind == "document" else "search_query: "
    return _embed_ollama([prefix + t for t in texts])


@lru_cache(maxsize=1)
def _fastembed_model():
    from fastembed import TextEmbedding
    return TextEmbedding(FASTEMBED_MODEL, cache_dir=str(PROJECT_ROOT / ".cache" / "fastembed"))