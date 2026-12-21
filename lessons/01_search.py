"""第一关：只用 Python 找原文。在项目目录运行 python lessons/01_search.py。"""

# 每一条都是（来源，原文）。先用三段虚构制度代替上传的文件。
passages = [
    ("员工手册 第 1 段", "星桥公司员工工作满一年，年假为 7 天。"),
    ("员工手册 第 2 段", "申请年假需提前 3 个工作日在员工平台提交。"),
    ("财务制度 第 1 段", "差旅报销须在返程后 15 个自然日内提交。"),
]

# 为了看清检索过程，先手动给每个问题挑一个关键词。
examples = [
    ("差旅报销最晚什么时候提交？", "差旅报销"),
    ("出差回来多久内可以报销？", "出差"),
]

for question, keyword in examples:
    print(f"\n问题：{question}  关键词：{keyword}")
    found = False
    for source, text in passages:
        if keyword in text:  # 要求这几个字连续出现在原文中
            print(f"找到原文：{text}  来源：{source}")
            found = True
    if not found:
        print("没有匹配的原文。")

print("\n观察：制度里写的是“差旅”。用“出差”搜索会漏掉这条制度。")
print("练习：只把第二个关键词从“出差”改成“报销”，保存后重新运行。")
