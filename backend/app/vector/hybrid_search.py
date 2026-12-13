"""In-process vector store implementing the same interface as the Weaviate store.
Cosine similarity + BM25, fused with `alpha` (1.0 = pure vector, 0.0 = pure BM25), mirroring
Weaviate's hybrid semantics. Used for tests and Weaviate-less local dev; data is NOT persistent."""
import math
import re
from collections import defaultdict

_tok = re.compile(r"[a-z0-9_]+")


def tokenize(t: str) -> list[str]:
    return _tok.findall(t.lower())


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))  # vectors are L2-normalized


def bm25_scores(query: str, docs: dict[str, str], k1: float = 1.2, b: float = 0.75) -> dict[str, float]:
    toks = {k: tokenize(v) for k, v in docs.items()}
    n = len(toks) or 1
    avg = sum(len(t) for t in toks.values()) / n or 1.0
    df: dict[str, int] = defaultdict(int)
    for t in toks.values():
        for w in set(t):
            df[w] += 1
    scores = {}
    for k, t in toks.items():
        s = 0.0
        for w in set(tokenize(query)):
            f = t.count(w)
            if not f:
                continue
            idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
            s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / avg))
        scores[k] = s
    return scores


class InMemoryStore:
    backend = "memory"

    def __init__(self):
        self.rows: dict[str, dict[str, dict]] = defaultdict(dict)  # tenant -> id -> {vector, props}

    def ping(self) -> bool:
        return True

    def upsert(self, workspace_id, memory_id, vector, props):
        self.rows[str(workspace_id)][str(memory_id)] = {"vector": vector, "props": props}

    def delete(self, workspace_id, memory_id):
        self.rows[str(workspace_id)].pop(str(memory_id), None)

    def delete_tenant(self, workspace_id):
        self.rows.pop(str(workspace_id), None)

    def _candidates(self, workspace_id, memory_type):
        return {k: v for k, v in self.rows[str(workspace_id)].items()
                if not v["props"].get("archived") and (not memory_type or v["props"]["memory_type"] == memory_type)}

    def vector_search(self, workspace_id, vector, limit=5, memory_type=None):
        c = self._candidates(workspace_id, memory_type)
        res = sorted(((k, cosine(vector, v["vector"])) for k, v in c.items()), key=lambda x: -x[1])
        return res[:limit]

    def hybrid_search(self, workspace_id, query, vector, limit=5, alpha=0.5, memory_type=None):
        c = self._candidates(workspace_id, memory_type)
        if not c:
            return []
        bm = bm25_scores(query, {k: v["props"]["content"] + " " + v["props"]["title"] for k, v in c.items()})
        mx = max(bm.values()) or 1.0
        out = []
        for k, v in c.items():
            vec = max(0.0, cosine(vector, v["vector"]))
            out.append((k, alpha * vec + (1 - alpha) * (bm[k] / mx)))
        return sorted(out, key=lambda x: -x[1])[:limit]
