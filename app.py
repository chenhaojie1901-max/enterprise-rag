"""本机单用户演示，启动命令为 python app.py。"""

import os
from functools import lru_cache
from pathlib import Path

# 本项目无需云端跟踪，也不读取外部模型的 API 密钥。
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["ANONYMIZED_TELEMETRY"] = "false"

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from kb.ingest import MAX_FILE_BYTES
from kb.metrics import evaluate
from kb.rag import Question, Space, ask
from kb.store import CHAT_MODEL, EMBED_MODEL, OLLAMA_URL, Library

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="知页 · 本地知识库", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])


@lru_cache
def library() -> Library:
    return Library(ROOT / "data" / "chroma")


@app.middleware("http")
async def local_only(request, call_next):
    if request.method != "GET" and request.headers.get("X-Zhiye") != "local":
        return JSONResponse({"detail": "请从本地应用页面操作。"}, status_code=403)
    if request.url.path == "/api/upload":
        size = request.headers.get("content-length", "")
        if not size.isdecimal() or int(size) > MAX_FILE_BYTES + 65536:
            return JSONResponse({"detail": "单个文件不能超过 10 MB。"}, status_code=413)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'"
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(Exception)
async def unexpected_error(request, exc):
    return JSONResponse({"detail": "处理失败，请检查 Ollama、模型和本地终端提示后重试。"},
                        status_code=500)


@app.get("/api/status")
def status():
    names = []
    online = False
    try:
        result = httpx.get(f"{OLLAMA_URL}/api/tags", trust_env=False, timeout=3)
        result.raise_for_status()
        names = [item["name"] for item in result.json()["models"]]
        online = True
    except (httpx.HTTPError, KeyError, ValueError):
        pass
    return {"online": online, "chat": CHAT_MODEL, "embedding": EMBED_MODEL,
            "missing": [model for model in (CHAT_MODEL, EMBED_MODEL) if model not in names]}


@app.get("/api/files")
def files(space: Space):
    return library().files(space)


class FileRequest(BaseModel):
    space: Space
    source: str = Field(min_length=1, max_length=255)


@app.post("/api/preview")
def preview(req: FileRequest):
    return library().preview(req.space, req.source)


@app.post("/api/upload")
def upload(file: UploadFile):
    try:
        return library().upload(file.filename or "", file.file.read(MAX_FILE_BYTES + 1))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/remove")
def remove(req: FileRequest):
    if req.space != "mine":
        raise HTTPException(status_code=400, detail="示例资料只读。")
    library().remove(req.source)
    return {"ok": True}


@app.post("/api/ask")
def answer(req: Question):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="请先输入问题。")
    return ask(library(), req)


@app.post("/api/evaluate")
def benchmark(k: int = 3):
    if k not in (1, 2, 3, 4, 5):
        raise HTTPException(status_code=400, detail="请选择 1 到 5 之间的整数。")
    return evaluate(lambda q, n: library().search("demo", q, n), k)


app.mount("/", StaticFiles(directory=ROOT / "static", html=True), name="web")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8765, access_log=False)
