"""只用内存生成的示例，测试文档读取不需要 Ollama 或任何真实业务文档。"""

import unittest
from io import BytesIO
from unittest.mock import patch

from docx import Document as WordDocument
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from kb import ingest
from kb.ingest import split_file


def word_bytes(document):
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def pdf_bytes(writer):
    stream = BytesIO()
    writer.write(stream)
    return stream.getvalue()


class IngestTests(unittest.TestCase):
    def test_pdf_skips_blank_page_without_renumbering(self):
        writer = PdfWriter()
        writer.add_blank_page(300, 300)
        page = writer.add_blank_page(300, 300)
        # 在第 2 页放置一行文字，使用 PDF 自带字体，无需安装额外的字体包。
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
        })
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 12 Tf 20 120 Td (Receipt due in 30 days.) Tj ET")
        page[NameObject("/Contents")] = content

        chunks = split_file("uploads/policy.PDF", pdf_bytes(writer))
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].page_content, "Receipt due in 30 days.")
        self.assertEqual(chunks[0].metadata, {
            "source": "policy.PDF", "location": "第 2 页", "chunk": 1,
        })

    def test_docx_preserves_body_order_and_row_numbers(self):
        doc = WordDocument()
        doc.add_paragraph("")
        doc.add_paragraph("报销流程")
        table = doc.add_table(rows=2, cols=2)
        table.cell(1, 0).text = "餐补"
        table.cell(1, 1).text = "每天 60 元"
        doc.add_paragraph("请保留发票。")
        chunks = split_file(r"C:\private\手册.DOCX", word_bytes(doc))

        self.assertEqual([c.page_content for c in chunks], [
            "报销流程", "餐补 | 每天 60 元", "请保留发票。",
        ])
        self.assertEqual([c.metadata["location"] for c in chunks], [
            "第 2 段", "表 1 第 2 行", "第 3 段",
        ])
        self.assertEqual([c.metadata["chunk"] for c in chunks], [1, 2, 3])
        self.assertTrue(all(c.metadata["source"] == "手册.DOCX" for c in chunks))

    def test_long_paragraph_keeps_location_and_overlap(self):
        doc = WordDocument()
        text = "甲" * 440 + "乙" * 60 + "丙" * 120
        doc.add_paragraph(text)
        chunks = split_file("手册.docx", word_bytes(doc))
        self.assertEqual([c.page_content for c in chunks], [text[:500], text[440:]])
        self.assertEqual([c.metadata["location"] for c in chunks], ["第 1 段"] * 2)

    def test_rejects_unsupported_corrupt_and_empty_files(self):
        for name, data, message in [
            ("旧版.doc", b"data", "另存为"),
            ("空.pdf", b"", "文件为空"),
            ("乱码.docx", b"not a zip", "无法读取"),
            ("乱码.pdf", b"%PDF-1.4\n%%EOF", "无法读取"),
            ("空.docx", word_bytes(WordDocument()), "没有可提取的文字"),
            ("大.pdf", b"x" * (ingest.MAX_FILE_BYTES + 1), "10 MB"),
        ]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, message):
                split_file(name, data)

    def test_pdf_without_text_and_encrypted_pdf(self):
        writer = PdfWriter()
        writer.add_blank_page(300, 300)
        with self.assertRaisesRegex(ValueError, "OCR"):
            split_file("扫描件.pdf", pdf_bytes(writer))
        writer.encrypt("demo")
        with self.assertRaisesRegex(ValueError, "已加密"):
            split_file("加密.pdf", pdf_bytes(writer))

    def test_resource_limits(self):
        writer = PdfWriter()
        for _ in range(151):
            writer.add_blank_page(300, 300)
        with self.assertRaisesRegex(ValueError, "150 页"):
            split_file("长.pdf", pdf_bytes(writer))

        doc = WordDocument()
        doc.add_paragraph("字" * 200_001)
        data = word_bytes(doc)
        with self.assertRaisesRegex(ValueError, "20 万字"):
            split_file("长.docx", data)
        with patch.object(ingest, "MAX_DOCX_UNPACKED", 10):
            with self.assertRaisesRegex(ValueError, "解压后过大"):
                split_file("长.docx", data)
        with patch.object(ingest, "MAX_CHUNKS", 1):
            doc = WordDocument()
            doc.add_paragraph("第一段")
            doc.add_paragraph("第二段")
            with self.assertRaisesRegex(ValueError, "片段"):
                split_file("多段.docx", word_bytes(doc))
