"""只评测能否检索到正确原文，无需调用聊天模型。"""

from collections.abc import Callable

from langchain_core.documents import Document

from .sample import CASES


def evaluate(search: Callable[[str, int], list[Document]], k: int = 3) -> dict:
    """每题有一个目标片段。只看前 k 条，排名从 1 开始。"""
    if k < 1:
        raise ValueError("k 至少为 1")

    rows = []
    hits = 0
    reciprocal_sum = 0.0
    for question, source, chunk in CASES:
        rank = None
        results = search(question, k)
        for position, doc in enumerate(results[:k], start=1):
            if doc.metadata["source"] == source and doc.metadata["chunk"] == chunk:
                rank = position
                hits += 1
                # 第 1 名得 1 分，第 2 名得 1/2 分，没找到得 0 分。
                reciprocal_sum += 1 / rank
                break
        rows.append({"question": question, "source": source, "chunk": chunk, "rank": rank})

    total = len(rows)
    return {
        "k": k,
        "total": total,
        "hits": hits,
        "hit_rate": hits / total,
        "mrr": reciprocal_sum / total,
        "rows": rows,
    }
