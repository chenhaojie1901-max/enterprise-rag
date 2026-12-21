"""第二关：用 LangChain 和 Chroma 找出意思相近的原文。"""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings
from ollama import ResponseError

passages = [
    ("员工手册 第 1 段", "星桥公司员工工作满一年，年假为 7 天。"),
    ("员工手册 第 2 段", "申请年假需提前 3 个工作日在员工平台提交。"),
    ("财务制度 第 1 段", "差旅报销须在返程后 15 个自然日内提交。"),
]
questions = [
    "差旅报销最晚什么时候提交？",
    "出差回来多久内可以报销？",
]

# 1. LangChain 的 Document 把每段文字和它的来源放在一起。
documents = [
    Document(page_content=text, metadata={"source": source})
    for source, text in passages
]

# 2. 向量模型把文本转成一串数字。文档和问题要用同一个模型。
embeddings = OllamaEmbeddings(
    model="qwen3-embedding:0.6b", base_url="http://127.0.0.1:11434",
    client_kwargs={"trust_env": False},  # 访问本机无需使用系统代理
)

try:
    # 3. Chroma 调用模型给每段原文生成向量，保存在内存里，退出后即清空。
    db = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        collection_name="lesson_02",
        collection_metadata={"hnsw:space": "cosine"},  # 用余弦距离比较向量
    )

    # 4. 用完整问题检索。k=2 表示按距离从近到远取两段原文。
    for question in questions:
        vector = embeddings.embed_query(question)
        print(f"\n问题：{question}  向量维数：{len(vector)}")
        results = db.similarity_search_by_vector(vector, k=2)
        for rank, doc in enumerate(results, start=1):
            print(f"第 {rank} 名：{doc.page_content}  来源：{doc.metadata['source']}")
except (ConnectionError, ResponseError) as error:
    raise SystemExit(
        "请启动 Ollama，确认已运行 ollama pull qwen3-embedding:0.6b。"
        f"\n模型服务提示：{error}"
    ) from None

print("\n观察：两次排第一的原文都能回答问题吗？检索排名靠前也可能不相关。")
print("练习：把第二个问题改成“公司有健身房吗？”，看看返回的原文有没有依据。")
