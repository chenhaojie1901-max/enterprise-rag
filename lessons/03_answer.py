"""第三关：把检索到的原文交给大模型。这里用两段已经找到的文字。"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

question = "出差回来多久内可以报销？"
context = """[1] 财务制度 第 1 段：差旅报销须在返程后 15 个自然日内提交。
[2] 员工手册 第 1 段：星桥公司员工工作满一年，年假为 7 天。"""

# 1. 给模型规定答题方式，花括号里的内容稍后填入。
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是制度助手。只能依据原文回答，写出引用编号。找不到就说资料不足。"),
    ("human", "原文：\n{context}\n\n问题：{question}"),
])
# 2. 选择本机的聊天模型。上一关的向量模型负责检索。
model = ChatOllama(model="qwen3.5:4b", reasoning=False, temperature=0, num_gpu=0,
                   base_url="http://127.0.0.1:11434", client_kwargs={"trust_env": False})
# 3. | 把提示词和模型接起来。invoke 会把输入送进这条链。
chain = prompt | model
print("交给模型的原文：", context, sep="\n")
print("问题：", question)
result = chain.invoke({"context": context, "question": question})
print("回答：", result.content)
print("练习：把原文的 15 改成 8，重新运行。再删掉第 1 条，看看会怎样。")
