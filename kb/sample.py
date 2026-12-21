"""星桥公司是虚构的。每条制度各自作为一个可检索的片段。"""

from langchain_core.documents import Document


POLICIES = {
    "员工休假制度.txt": [
        "员工在星桥公司工作满一年后，每年可享受 7 天带薪年假。",
        "申请年假需提前 3 个工作日在员工平台提交申请，由直属主管审批。",
        "请病假需在当天上班前通知主管，连续请假超过 2 天需提供医院证明。",
    ],
    "差旅报销指南.txt": [
        "差旅报销须在返程后 15 个自然日内提交，逾期需附书面说明。",
        "差旅报销需要提交出差审批单、交通票据和住宿发票。",
        "出差期间，住宿费每人每晚最多报销 450 元，超出部分由个人承担。",
    ],
    "办公服务手册.txt": [
        "办公电脑发生故障时，请联系信息技术部报修，内线电话为 8001。",
        "预约会议室请使用办公日历，单次预约时长不超过 2 小时。",
        "门禁卡遗失后，请立即联系行政部挂失，并携带工牌到前台补办。",
    ],
}


def sample_docs() -> list[Document]:
    """把每条原文和出处放在一起，便于检索后查看来源。"""
    docs = []
    for source, clauses in POLICIES.items():
        for number, text in enumerate(clauses, start=1):
            docs.append(Document(
                page_content=text,
                metadata={"source": source, "location": f"第 {number} 条", "chunk": number},
            ))
    return docs


# 每题都事先标注正确出处。文件名和片段编号必须同时匹配。
CASES: list[tuple[str, str, int]] = [
    ("入职满一年能休几天年假？", "员工休假制度.txt", 1),
    ("申请年假要提前多久，在哪里提交？", "员工休假制度.txt", 2),
    ("出差回来最迟什么时候要报销？", "差旅报销指南.txt", 1),
    ("差旅报销需要哪些材料？", "差旅报销指南.txt", 2),
    ("办公电脑坏了找谁修？", "办公服务手册.txt", 1),
    ("门禁卡弄丢了怎么办？", "办公服务手册.txt", 3),
]
