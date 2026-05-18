import ast
import unittest
from pathlib import Path


FRONTEND_SOURCE = Path(__file__).resolve().parents[1] / "travel_frontend.py"


class TravelGuidesPageTests(unittest.TestCase):
    def _travel_guides_source(self):
        source = FRONTEND_SOURCE.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "travel_guides":
                return ast.get_source_segment(source, node)
        self.fail("travel_guides function not found")

    def test_latest_upload_section_is_not_rendered_on_guides_page(self):
        source = self._travel_guides_source()

        self.assertNotIn("最新上传", source)
        self.assertNotIn("fetch_uploaded_guides", source)
        self.assertNotIn("最新上传到知识库", source)


if __name__ == "__main__":
    unittest.main()
