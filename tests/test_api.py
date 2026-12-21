"""用内存中的 Chroma 与测试向量模拟上传、查找、删除，不碰个人库。"""

import unittest
from unittest.mock import patch

from docx import Document
from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings

from app import app
from kb.store import Library
from tests.test_ingest import word_bytes


class TinyEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text):
        return [float("打印" in text), float("年假" in text), 0.1]


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.lib = Library(embeddings=TinyEmbeddings())
        swap = patch("app.library", return_value=self.lib)
        swap.start()
        self.addCleanup(swap.stop)
        self.client = TestClient(app, headers={"X-Zhiye": "local"})
        self.addCleanup(self.client.close)
        self.ref = {"space": "mine", "source": "手册.docx"}

    def test_upload_search_preview_duplicate_delete(self):
        doc = Document()
        doc.add_paragraph("办公区可以免费打印。")
        doc.add_paragraph("本手册不涉及休假。")
        data = word_bytes(doc)
        files = {"file": ("手册.docx", data)}
        result = self.client.post("/api/upload", files=files)
        self.assertEqual(result.json(), {"source": "手册.docx", "count": 2})
        self.addCleanup(self.lib.remove, "手册.docx")
        self.assertEqual(self.client.post("/api/upload", files=files).status_code, 400)
        self.assertEqual(self.lib.search("mine", "打印", 1)[0].metadata["location"], "第 1 段")
        self.assertTrue(all(x.metadata["source"] != "手册.docx"
                            for x in self.lib.search("demo", "打印", 5)))
        chunks = self.client.post("/api/preview", json=self.ref).json()
        self.assertEqual(chunks[0]["text"], "办公区可以免费打印。")
        self.client.post("/api/remove", json=self.ref).raise_for_status()
        self.assertEqual(self.client.get("/api/files?space=mine").json(), [])

    def test_invalid_requests(self):
        res = self.client.post("/api/upload", files={"file": ("坏.docx", b"bad")})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.client.post("/api/remove", json=dict(self.ref, space="demo")).status_code, 400)
        self.assertEqual(self.client.post("/api/ask", json={"question": "a", "k": 0}).status_code, 422)
        self.assertEqual(self.client.post("/api/evaluate?k=7").status_code, 400)
        with TestClient(app) as other:
            self.assertEqual(other.post("/api/remove", json=self.ref).status_code, 403)
