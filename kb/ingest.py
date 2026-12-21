"""第一步：读取用户上传的文件，切成带有出处的 LangChain Document。"""

from collections.abc import Iterator
from io import BytesIO
from pathlib import PureWindowsPath
from zipfile import ZipFile

from docx import Document as WordDocument
from docx.text.paragraph import Paragraph
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PAGES = 150
MAX_CHARS = 200_000
MAX_CHUNKS = 2_000
MAX_DOCX_UNPACKED = 64 * 1024 * 1024


class _FileError(ValueError):
    """可以直接展示给用户的文件错误。"""


def _pdf_parts(data: bytes) -> Iterator[tuple[str, str]]:
    reader = PdfReader(BytesIO(data))
    if reader.is_encrypted:
        raise _FileError("PDF 已加密，请先解密再上传。")
    if len(reader.pages) > MAX_PAGES:
        raise _FileError(f"PDF 超过 {MAX_PAGES} 页，请拆分后上传。")
    for number, page in enumerate(reader.pages, 1):
        yield f"第 {number} 页", page.extract_text()


def _word_parts(data: bytes) -> Iterator[tuple[str, str]]:
    # DOCX 本身就是一个 ZIP 压缩包。先检查解压后的大小，再交给 Word 解析器。
    with ZipFile(BytesIO(data)) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_DOCX_UNPACKED:
            raise _FileError("Word 文档解压后过大，请移除大图或拆分后上传。")

    # Word 页码会随排版改变，改用正文段号和表格行号定位。
    paragraph = table = 0
    for block in WordDocument(BytesIO(data)).iter_inner_content():
        if isinstance(block, Paragraph):
            paragraph += 1
            yield f"第 {paragraph} 段", block.text
        else:
            table += 1
            for number, row in enumerate(block.rows, 1):
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    yield f"表 {table} 第 {number} 行", " | ".join(cells)


def split_file(filename: str, data: bytes) -> list[Document]:
    """解析内存里的 PDF / DOCX。每个片段只对应一个原文位置。"""
    source = PureWindowsPath(filename).name  # 同时识别斜杠和反斜杠，去掉本机路径
    extension = PureWindowsPath(source).suffix.lower()
    if extension not in {".pdf", ".docx"}:
        raise ValueError("仅支持 PDF 和 Word（.docx），旧版 .doc 请先另存为 .docx。")
    if not data:
        raise ValueError("文件为空，请检查后重新上传。")
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("单个文件不能超过 10 MB，请拆分后上传。")

    # 优先沿自然段、句子切分。长句切不开时，按字数切分并保留部分上下文。
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=60,
        separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""],
        keep_separator="end",
    )
    parts = _pdf_parts(data) if extension == ".pdf" else _word_parts(data)
    chunks = []
    total = 0
    try:
        for location, text in parts:
            total += len(text)
            if total > MAX_CHARS:
                raise _FileError("单个文件超过 20 万字，请拆分后上传。")
            for piece in splitter.split_text(text.strip()):
                if len(chunks) >= MAX_CHUNKS:
                    raise _FileError(f"单个文件超过 {MAX_CHUNKS} 个片段，请合并短段落或拆分文件。")
                chunks.append(Document(
                    page_content=piece,
                    metadata={"source": source, "location": location, "chunk": len(chunks) + 1},
                ))
    except _FileError:
        raise
    except Exception as exc:
        raise ValueError("无法读取文档，请检查文件是否损坏、加密或格式与扩展名不符。") from exc

    if not chunks:
        raise ValueError("没有可提取的文字。扫描件或图片请先用 OCR 识别为文字后再上传。")
    return chunks
