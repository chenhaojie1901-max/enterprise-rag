<p align="center"><img src="static/book.svg" width="170" alt="知页的书本标志"></p>

# 知页 · 本地企业知识库

输入「入职满一年能休几天年假？」，得到 **7 天** 和《员工休假制度》第 1 条。接着问「那要提前几天申请？」，系统会补全年假这个主题，再检索第 2 条。打开「查看检索过程」，还能检查模型读过哪些段落、最终引用了哪一段。

这是一个面向个人学习和作品展示的中文 RAG 项目。Python 负责处理文件，LangChain 连接检索与生成，Chroma 保存文本片段和向量，Ollama 在本机运行两个模型。网页由 FastAPI 提供，模型下载完成后无需云端 API 密钥。

**[从零开始做四个小实验](docs/learn.md)**　·　[查看完整的最小示例](lessons/04_rag.py)　·　[学习提交和推送代码](docs/github.md)

## 先运行一次

Windows 上使用 Python 3.13、Git 和 [Ollama](https://ollama.com/download)。从开始菜单启动 Ollama，在 PowerShell 逐行执行。已搭好环境的电脑可以直接在项目目录双击 `start.cmd`。

```powershell
git clone https://github.com/chenhaojie1901-max/enterprise-rag.git
cd enterprise-rag
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen3-embedding:0.6b
ollama pull qwen3.5:4b
.\.venv\Scripts\python.exe app.py
```

浏览器打开 [http://127.0.0.1:8765](http://127.0.0.1:8765)。保留终端，按 `Ctrl+C` 可停止在这个窗口启动的服务。首次加载模型会慢一些。遇到问题可点页面左下角的模型状态，窄屏先打开左上角菜单。

1. 保持「示例知识库」，依次提问「入职满一年能休几天年假？」和「那要提前几天申请？」。核对 **7 天** 与 **提前 3 个工作日** 的出处。
2. 新建对话，问「公司有健身房吗？」。示例中没有相关制度。观察检索返回的片段和系统的资料不足提示。
3. 上传一份自己编写的文本型 PDF 或 Word（.docx），页面自动切换到「我的知识库」。点文件名查看切分结果，再到「知识问答」提问。
4. 打开「检索评测」，选择 K 并运行。它只用内置的虚构制度和固定题目，不会把个人文档混入评测。

## 一次提问经过哪些步骤

```mermaid
flowchart LR
  A["PDF / Word"] --> B["按页或段落切分<br/>保留文件名和位置"]
  B --> C["嵌入模型"]
  C --> D[("Chroma")]
  E["问题与最近对话"] --> F["补全追问"]
  F --> G["向量检索"]
  D --> G
  G --> H["前 K 段原文 + 问题"]
  H --> I["本地聊天模型"]
  I --> J["回答与引用编号"]
  J --> K["按编号展示原文和位置"]
```

| 要看的功能 | 建议先读 | 关键设计 |
| --- | --- | --- |
| 提取文字和切分 | [kb/ingest.py](kb/ingest.py) | PDF 用页码，Word 用正文段号或表格行号。长段按 500 字符切分，重叠上限 60 字符 |
| 向量索引 | [kb/store.py](kb/store.py) | 使用余弦距离。示例与个人资料分别存储，重复文件和同名冲突会提示 |
| 多轮对话与溯源 | [kb/rag.py](kb/rag.py) | 最多拿最近 3 轮补全问题。回答只能引用本次检索的有效编号，显示原文供核对 |
| 评测 | [kb/sample.py](kb/sample.py) 和 [kb/metrics.py](kb/metrics.py) | 每题标注目标文件和片段，计算命中率和平均倒数排名 |
| 网页和接口 | [app.py](app.py) 和 [static/](static/) | 可切换知识库、查看候选片段、上传、预览及移除文件索引 |

## 如何验证效果

使用 `qwen3-embedding:0.6b`，在 3 份虚构制度、9 个片段和 6 道标注问题上，本地实测如下。每题只有一个标注目标。

| 取回数量 | 命中题数 | Hit@K | MRR@K |
| --- | ---: | ---: | ---: |
| 1 | 6 / 6 | 100% | 1.000 |
| 3 | 6 / 6 | 100% | 1.000 |

本次每道题的正确片段都排在第 1。因此增大 K 没有改善这组结果。样本很小，数字只描述示例检索表现，无法衡量回答是否正确，也不能外推到真实企业文档。可以在 [学习指南](docs/learn.md) 里跟着添加更难的问题。

自动化测试在内存中构造 PDF 和 Word，用测试向量验证索引和接口。运行测试无需启动 Ollama。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

## 本地数据与限制

- 这是本机单用户演示，监听 `127.0.0.1`。未实现账户、权限隔离、审计或恶意文件沙箱。请只上传可信且已脱敏的练习材料，勿直接对外提供服务。
- 个人库会把提取的原文、文件名、位置和向量保存在 `data/chroma/`，重启后仍可检索。移除索引不会改动原文件。对话保存在当前页面内，刷新即清空。
- 单个文件最多 10 MB、20 万字和 2,000 个片段。PDF 最多 150 页，纯扫描件需要先做 OCR。旧版 `.doc` 需另存为 `.docx`。复杂版式和跨段内容可能丢失上下文。
- 本机以 CPU 运行聊天模型以节省显存。模型可能选错引用或误解制度，涉及实际决策时请核对原始文件。索引和模型权重均不随 GitHub 仓库发布。

## 延伸阅读

[LangChain 检索原理](https://docs.langchain.com/oss/python/langchain/retrieval) · [Chroma 集成](https://docs.langchain.com/oss/python/integrations/vectorstores/chroma) · [ChatOllama 用法](https://docs.langchain.com/oss/python/integrations/chat/ollama) · [Qwen3 Embedding](https://ollama.com/library/qwen3-embedding:0.6b)
