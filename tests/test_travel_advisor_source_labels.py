import unittest
import ast
from pathlib import Path


FRONTEND_SOURCE = Path(__file__).resolve().parents[1] / "travel_frontend.py"


class TravelAdvisorSourceLabelTests(unittest.TestCase):
    def _frontend_source(self):
        return FRONTEND_SOURCE.read_text(encoding="utf-8")

    def _travel_advisor_source(self):
        source = self._frontend_source()
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "travel_advisor":
                return ast.get_source_segment(source, node)
        self.fail("travel_advisor function not found")

    def test_empty_sources_are_not_labeled_as_guide_library(self):
        source = self._frontend_source()

        self.assertIn("模型通用知识", source)
        self.assertNotIn('else "攻略库"', source)

    def test_chat_request_timeout_allows_slow_model_response(self):
        source = self._frontend_source()
        tree = ast.parse(source)
        timeout_value = None
        for node in tree.body:
            if (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "REQUEST_TIMEOUT"
                and isinstance(node.value, ast.Constant)
            ):
                timeout_value = node.value.value

        self.assertIsNotNone(timeout_value)
        self.assertGreaterEqual(timeout_value, 120)

    def test_travel_advisor_exception_does_not_return_demo_answer(self):
        source = self._travel_advisor_source()

        self.assertNotIn("fake_answer", source)
        self.assertNotIn("推荐您前往京都", source)
        self.assertNotIn("演示模式：未连接后端", source)
        self.assertIn("请求超时", source)


if __name__ == "__main__":
    unittest.main()
