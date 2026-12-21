"""把演示制度与自己的文件放在不同的 Chroma 集合中。"""

from collections import Counter
from hashlib import sha256
from pathlib import Path
from threading import RLock

import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings

from .ingest import split_file
from .sample import sample_docs

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "qwen3-embedding:0.6b"
CHAT_MODEL = "qwen3.5:4b"
LOCAL_HTTP = {"trust_env": False, "timeout": 180.0}


class Library:
    def __init__(self, folder: Path | None = None, embeddings=None):
        settings = Settings(anonymized_telemetry=False)
        client = (chromadb.PersistentClient(path=str(folder), settings=settings)
                  if folder else chromadb.EphemeralClient(settings=settings))
        embeddings = embeddings or OllamaEmbeddings(
            model=EMBED_MODEL, base_url=OLLAMA_URL, client_kwargs=LOCAL_HTTP
        )
        self.lock = RLock()
        self.books = {
            name: Chroma(
                client=client, collection_name=f"zhiye_{name}_v1",
                embedding_function=embeddings, collection_metadata={"hnsw:space": "cosine"},
            )
            for name in ("demo", "mine")
        }

    def _ensure_demo(self):
        # 示例改动后自动重建，不能把旧向量和新原文配在一起。
        db = self.books["demo"]
        docs = sample_docs()
        ids = [sha256(str(doc).encode()).hexdigest() for doc in docs]
        old = set(db.get(include=[])["ids"])
        if set(ids) != old:
            db.add_documents(docs, ids=ids)
            if stale := old.difference(ids):
                db.delete(ids=list(stale))

    def search(self, space: str, query: str, k: int) -> list[Document]:
        with self.lock:
            if space == "demo":
                self._ensure_demo()
            elif not self.books[space].get(limit=1, include=[])["ids"]:
                return []
            # LangChain 先将问题向量化，再请 Chroma 找最接近的 k 段。
            return self.books[space].similarity_search(query, k=k)

    def files(self, space: str) -> list[dict]:
        if space == "demo":
            metadata = [doc.metadata for doc in sample_docs()]
        else:
            with self.lock:
                metadata = self.books[space].get(include=["metadatas"])["metadatas"]
        counts = Counter(item["source"] for item in metadata)
        return [{"source": name, "count": n} for name, n in sorted(counts.items())]

    def preview(self, space: str, source: str) -> list[dict]:
        if space == "demo":
            return [dict(doc.metadata, text=doc.page_content) for doc in sample_docs()
                    if doc.metadata["source"] == source]
        with self.lock:
            items = self.books[space].get(where={"source": source})
        rows = [dict(meta, text=text) for meta, text in zip(items["metadatas"], items["documents"])]
        return sorted(rows, key=lambda row: row["chunk"])

    def upload(self, filename: str, data: bytes) -> dict:
        docs = split_file(filename, data)
        source = docs[0].metadata["source"]
        file_id = sha256(data).hexdigest()
        db = self.books["mine"]
        with self.lock:
            if db.get(where={"file_id": file_id}, limit=1, include=[])["ids"]:
                raise ValueError("这份文件已入库，无需重复上传。")
            if db.get(where={"source": source}, limit=1, include=[])["ids"]:
                raise ValueError("已有同名文件。请先改名，或移除旧版本后再上传。")
            for doc in docs:
                doc.metadata["file_id"] = file_id
            try:
                for start in range(0, len(docs), 32):
                    db.add_documents(docs[start:start + 32])
            except Exception:
                # 模型中途失败时清理这批已写入的数据，方便重试。
                db.delete(where={"file_id": file_id})
                raise
        return {"source": source, "count": len(docs)}

    def remove(self, source: str):
        with self.lock:
            self.books["mine"].delete(where={"source": source})
