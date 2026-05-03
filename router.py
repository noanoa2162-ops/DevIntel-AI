from dataclasses import dataclass


@dataclass
class RouteDecision:
    route: str
    item_type: str | None = None
    keyword: str | None = None
    reason: str = ""


class QuestionRouter:
    def __init__(self):
        self.structured_type_keywords = {
            "decision": [
                "decision",
                "decisions",
                "החלטה",
                "החלטות",
                "בחירה",
                "בחירות",
                "מה הוחלט",
                "מה נבחר"
            ],
            "rule": [
                "rule",
                "rules",
                "כלל",
                "כללים",
                "הנחיה",
                "הנחיות",
                "חובה",
                "צריך",
                "אסור",
                "מותר"
            ],
            "warning": [
                "warning",
                "warnings",
                "אזהרה",
                "אזהרות",
                "סיכון",
                "סיכונים",
                "רגיש",
                "רגישים",
                "להיזהר",
                "לא לגעת"
            ],
            "limitation": [
                "limitation",
                "limitations",
                "מגבלה",
                "מגבלות",
                "חיסרון",
                "חסרונות",
                "לא תומך",
                "אין תמיכה",
                "constraint",
                "constraints"
            ]
        }

        self.list_keywords = [
            "כל",
            "רשימה",
            "תני לי",
            "הצג",
            "הציגי",
            "איזה",
            "אילו",
            "מה כל",
            "list",
            "show",
            "all"
        ]

    def normalize_question(self, question):
        return question.strip().lower()

    def contains_any(self, text, keywords):
        for keyword in keywords:
            if keyword.lower() in text:
                return True

        return False

    def detect_item_type(self, question):
        for item_type, keywords in self.structured_type_keywords.items():
            if self.contains_any(question, keywords):
                return item_type

        return None

    def is_list_like_question(self, question):
        return self.contains_any(question, self.list_keywords)

    def extract_keyword_candidate(self, question):
        cleaned_question = question.strip()

        words_to_remove = [
            "מה",
            "כתוב",
            "על",
            "לגבי",
            "בנוגע",
            "האם",
            "יש",
            "קיים",
            "קיימת",
            "קיימים",
            "תני",
            "לי",
            "את",
            "כל",
            "אילו",
            "איזה",
            "רשימה",
            "של",
            "?"
        ]

        words = cleaned_question.replace("?", "").split()
        filtered_words = []

        for word in words:
            if word not in words_to_remove:
                filtered_words.append(word)

        if not filtered_words:
            return None

        if len(filtered_words) == 1:
            return filtered_words[0]

        return " ".join(filtered_words)

    def route(self, question):
        normalized_question = self.normalize_question(question)

        item_type = self.detect_item_type(normalized_question)
        is_list_question = self.is_list_like_question(normalized_question)

        if item_type and is_list_question:
            return RouteDecision(
                route="structured_search",
                item_type=item_type,
                keyword=None,
                reason="The question asks for a structured list by item type."
            )

        if item_type:
            return RouteDecision(
                route="structured_search",
                item_type=item_type,
                keyword=None,
                reason="The question mentions a structured item type."
            )

        keyword = self.extract_keyword_candidate(question)

        if keyword and is_list_question:
            return RouteDecision(
                route="structured_search",
                item_type=None,
                keyword=keyword,
                reason="The question asks for a list/search over structured project data."
            )

        return RouteDecision(
            route="semantic_search",
            item_type=None,
            keyword=None,
            reason="The question is better answered using semantic retrieval."
        )