"""用小型替身检查检索与出处对应关系。运行时不下载、不调用模型。"""

import unittest
from unittest.mock import Mock, patch

from kb.rag import NO_ANSWER, Question, Reply, Turn, ask
from kb.sample import sample_docs


class AnswerTest(unittest.TestCase):
    def setUp(self):
        self.library = Mock()
        self.docs = sample_docs()[:2]
        self.library.search.return_value = self.docs
        self.question = Question(question="年假要提前几天申请？", k=2)

    @patch("kb.rag.generate")
    def test_sources_are_taken_from_documents(self, generate):
        generate.return_value = Reply(answer="提前 3 个工作日。", sources=[2])
        result = ask(self.library, self.question)
        self.assertEqual([p["cited"] for p in result["passages"]], [False, True])
        self.assertEqual(result["passages"][1]["location"], "第 2 条")
        self.assertEqual(result["passages"][1]["text"], self.docs[1].page_content)
        self.library.search.assert_called_once_with("demo", self.question.question, 2)

    @patch("kb.rag.generate")
    def test_no_documents_does_not_generate(self, generate):
        self.library.search.return_value = []
        result = ask(self.library, self.question)
        self.assertEqual(result["answer"], NO_ANSWER)
        generate.assert_not_called()

    @patch("kb.rag.generate")
    def test_invalid_or_missing_citation(self, generate):
        for ids in ([], [0], [1, 7]):
            generate.return_value = Reply(answer="猜测", sources=ids)
            result = ask(self.library, self.question)
            self.assertEqual(result["answer"], NO_ANSWER)
            self.assertFalse(any(p["cited"] for p in result["passages"]))

    @patch("kb.rag.generate")
    @patch("kb.rag.standalone_question", return_value="年假要提前几天申请？")
    def test_follow_up_searches_rewritten_query(self, rewrite, generate):
        generate.return_value = Reply(answer="提前 3 个工作日。", sources=[2])
        req = Question(space="mine", question="那怎么申请？",
                       history=[Turn(question="年假几天？", answer="7 天")])
        result = ask(self.library, req)
        self.library.search.assert_called_once_with("mine", rewrite.return_value, 3)
        self.assertEqual(result["query"], rewrite.return_value)

    def test_no_blank_question(self):
        with self.assertRaises(ValueError):
            ask(self.library, Question(question="   "))
