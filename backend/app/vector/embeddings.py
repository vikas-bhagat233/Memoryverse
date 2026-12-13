"""Embeddings. Production: Sentence Transformers all-MiniLM-L6-v2 (384-d, normalized).
`hash` backend is a lightweight 384-d lexical hashing embedder for low-RAM deployments (e.g. Render free tier) and tests."""
import hashlib
import logging
import math
import re
from functools import lru_cache

from app.config import get_settings

log = logging.getLogger(__name__)
DIM = 384
_tok = re.compile(r"[a-z0-9_]+")


class HashEmbedder:
    name = "hash-lexical"

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * DIM
            toks = _tok.findall(t.lower())
            for tok in toks + [a + "_" + b for a, b in zip(toks, toks[1:])]:
                h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
                v[h % DIM] += 1.0 if (h >> 64) & 1 else -1.0
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out


class STEmbedder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer
        self.name = model_name
        self.model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, normalize_embeddings=True).tolist()


@lru_cache
def get_embedder():
    s = get_settings()
    if s.embedding_backend == "hash":
        return HashEmbedder()
    try:
        return STEmbedder(s.embedding_model)
    except ImportError:
        log.warning("sentence-transformers is not installed; falling back to HashEmbedder. "
                    "Set EMBEDDING_BACKEND=hash or install backend/requirements-ml.txt.")
        return HashEmbedder()
