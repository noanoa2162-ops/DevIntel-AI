import unittest

from router import QuestionRouter


class QuestionRouterTests(unittest.TestCase):
    def setUp(self):
        self.router = QuestionRouter()

    def test_routes_structured_category_question(self):
        decision = self.router.route("תני לי את כל ההחלטות בפרויקט")

        self.assertEqual("structured_search", decision.route)
        self.assertEqual("decision", decision.item_type)
        self.assertIsNone(decision.keyword)

    def test_routes_semantic_question(self):
        decision = self.router.route("מה הצבע העיקרי שנבחר לדיזיין?")

        self.assertEqual("semantic_search", decision.route)
        self.assertIsNone(decision.item_type)
        self.assertIsNone(decision.keyword)

    def test_routes_list_keyword_search(self):
        decision = self.router.route("תני לי רשימה של דברים שקשורים ל-rtl")

        self.assertEqual("structured_search", decision.route)
        self.assertIsNone(decision.item_type)
        self.assertEqual("דברים שקשורים ל-rtl", decision.keyword)

    def test_normalizes_surrounding_whitespace_and_case(self):
        decision = self.router.route("  SHOW ALL WARNINGS  ")

        self.assertEqual("structured_search", decision.route)
        self.assertEqual("warning", decision.item_type)


if __name__ == "__main__":
    unittest.main()
