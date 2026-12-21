"""第四关：把前两关的检索和第三关的生成连在一起。"""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama, OllamaEmbeddings

# 先用三句话建库。改动这里的制度，无需重新训练模型。
docs = [
    Document(page_content="星桥公司员工工作满一年，年假为 7 天。", metadata={"source": "员工手册 第 1 段"}),
    Document(page_content="申请年假需提前 3 个工作日在员工平台提交。", metadata={"source": "员工手册 第 2 段"}),
    Document(page_content="差旅报销须在返程后 15 个自然日内提交。", metadata={"source": "财务制度 第 1 段"}),
]
url = "http://127.0.0.1:11434"
embedding = OllamaEmbeddings(model="qwen3-embedding:0.6b", base_url=url,
                             client_kwargs={"trust_env": False})
db = Chroma.from_documents(
    documents=docs, embedding=embedding,
    collection_metadata={"hnsw:space": "cosine"},
)
question = input("输入问题，直接回车试用默认问题：").strip() or "出差回来多久内可以报销？"

# R（检索）：问一句话，找出最接近的两段。
matches = db.similarity_search(question, k=2)

# A（增强）：把找到的原文和出处放进提示词。
context = "\n".join(
    f"[{i}] {doc.metadata['source']}：{doc.page_content}"
    for i, doc in enumerate(matches, 1)
)
print("检索结果：", context, sep="\n")
prompt = ChatPromptTemplate.from_messages([
    ("system", "只依据原文用中文回答，写出引用编号。没有依据就说资料不足。"),
    ("human", "原文：\n{context}\n问题：{question}"),
])

# G（生成）：让模型根据原文组织答案。
llm = ChatOllama(model="qwen3.5:4b", base_url=url, reasoning=False, temperature=0,
                 num_gpu=0, client_kwargs={"trust_env": False})
result = (prompt | llm).invoke({"context": context, "question": question})
print("模型回答：", result.content)
