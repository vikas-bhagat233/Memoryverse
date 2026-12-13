"""Weaviate collection definition: self-provided vectors, cosine similarity, BM25 on text, multi-tenancy per workspace."""
import weaviate.classes.config as wc

COLLECTION = "AgentMemory"


def ensure_schema(client) -> None:
    if client.collections.exists(COLLECTION):
        return
    common = dict(
        multi_tenancy_config=wc.Configure.multi_tenancy(enabled=True, auto_tenant_creation=True),
        inverted_index_config=wc.Configure.inverted_index(bm25_b=0.75, bm25_k1=1.2),
        properties=[
            wc.Property(name="memory_id", data_type=wc.DataType.TEXT, index_searchable=False, index_filterable=True),
            wc.Property(name="title", data_type=wc.DataType.TEXT),
            wc.Property(name="content", data_type=wc.DataType.TEXT),
            wc.Property(name="tags", data_type=wc.DataType.TEXT_ARRAY),
            wc.Property(name="memory_type", data_type=wc.DataType.TEXT, index_searchable=False, index_filterable=True),
            wc.Property(name="verification_status", data_type=wc.DataType.TEXT, index_searchable=False, index_filterable=True),
            wc.Property(name="archived", data_type=wc.DataType.BOOL, index_filterable=True),
        ],
    )
    try:
        # Uses Weaviate's default vector index (hfresh on Weaviate Cloud serverless, hnsw on self-hosted) with cosine distance
        client.collections.create(COLLECTION, vector_config=wc.Configure.Vectors.self_provided(), **common)
    except Exception:
        client.collections.create(
            COLLECTION,
            vector_config=wc.Configure.Vectors.self_provided(
                vector_index_config=wc.Configure.VectorIndex.hfresh(distance_metric=wc.VectorDistances.COSINE)
            ),
            **common,
        )
