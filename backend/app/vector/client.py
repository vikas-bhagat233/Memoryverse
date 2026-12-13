"""Vector store factory + Weaviate implementation (client v4, self-provided vectors, tenant = workspace)."""
import atexit
import logging
from functools import lru_cache
from urllib.parse import urlparse

from app.config import get_settings
from app.vector.hybrid_search import InMemoryStore

log = logging.getLogger(__name__)


def tenant(workspace_id) -> str:
    return "ws_" + str(workspace_id).replace("-", "")


class WeaviateStore:
    backend = "weaviate"

    def __init__(self, url: str, grpc_port: int, api_key: str = ""):
        import weaviate
        from weaviate.classes.init import Auth
        from app.vector.schema import COLLECTION, ensure_schema

        url = url.strip().rstrip("/")
        api_key = api_key.strip()
        u = urlparse(url if "://" in url else f"https://{url}")
        host = u.hostname or "localhost"
        secure = u.scheme == "https"
        auth = Auth.api_key(api_key) if api_key else None

        if api_key and (host.endswith(".weaviate.cloud") or host.endswith(".weaviate.network")):
            self.client = weaviate.connect_to_weaviate_cloud(cluster_url=url, auth_credentials=auth)
        else:
            self.client = weaviate.connect_to_custom(
                http_host=host,
                http_port=u.port or (443 if secure else 80),
                http_secure=secure,
                grpc_host=host,
                grpc_port=443 if (secure and grpc_port == 50051 and u.port is None) else grpc_port,
                grpc_secure=secure,
                auth_credentials=auth,
            )
        ensure_schema(self.client)
        self._name = COLLECTION
        atexit.register(self.close)

    def close(self) -> None:
        try:
            self.client.close()
        except Exception:
            pass

    def _base_col(self):
        return self.client.collections.get(self._name)

    def _tenant_exists(self, workspace_id) -> bool:
        try:
            return bool(self._base_col().tenants.exists(tenant(workspace_id)))
        except Exception:
            return True

    def _col(self, workspace_id):
        return self._base_col().with_tenant(tenant(workspace_id))

    def ping(self) -> bool:
        return bool(self.client.is_ready())

    def upsert(self, workspace_id, memory_id, vector, props):
        col = self._col(workspace_id)
        if self._tenant_exists(workspace_id) and col.data.exists(str(memory_id)):
            col.data.replace(uuid=str(memory_id), properties=props, vector=vector)
        else:
            col.data.insert(uuid=str(memory_id), properties=props, vector=vector)

    def delete(self, workspace_id, memory_id):
        if not self._tenant_exists(workspace_id):
            return
        self._col(workspace_id).data.delete_by_id(str(memory_id))

    def delete_tenant(self, workspace_id):
        try:
            self._base_col().tenants.remove([tenant(workspace_id)])
        except Exception:  # tenant may not exist
            log.debug("tenant removal skipped", exc_info=True)

    def _filter(self, memory_type):
        from weaviate.classes.query import Filter
        f = Filter.by_property("archived").equal(False)
        return f & Filter.by_property("memory_type").equal(memory_type) if memory_type else f

    def vector_search(self, workspace_id, vector, limit=5, memory_type=None):
        if not self._tenant_exists(workspace_id):
            return []
        from weaviate.classes.query import MetadataQuery
        r = self._col(workspace_id).query.near_vector(
            near_vector=vector, limit=limit, filters=self._filter(memory_type),
            return_metadata=MetadataQuery(distance=True))
        return [(str(o.uuid), 1.0 - (o.metadata.distance or 0.0)) for o in r.objects]

    def hybrid_search(self, workspace_id, query, vector, limit=5, alpha=0.5, memory_type=None):
        if not self._tenant_exists(workspace_id):
            return []
        from weaviate.classes.query import MetadataQuery
        r = self._col(workspace_id).query.hybrid(
            query=query, vector=vector, alpha=alpha, limit=limit, filters=self._filter(memory_type),
            query_properties=["title", "content", "tags"], return_metadata=MetadataQuery(score=True))
        return [(str(o.uuid), float(o.metadata.score or 0.0)) for o in r.objects]


@lru_cache
def get_vector_store():
    s = get_settings()
    if s.vector_backend == "memory":
        return InMemoryStore()
    return WeaviateStore(s.weaviate_url, s.weaviate_grpc_port, s.weaviate_api_key)
