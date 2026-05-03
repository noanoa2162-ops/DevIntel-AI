from database import StructuredDataDB


class StructuredSearch:
    def __init__(self):
        self.db = StructuredDataDB()

    # ============================================================
    # FORMAT HELPERS
    # ============================================================

    def format_item(self, item):
        (
            item_type,
            title,
            summary,
            tags,
            source_tool,
            source_file,
            version,
            valid_from,
            observed_at
        ) = item

        return {
            "item_type": item_type,
            "title": title,
            "summary": summary,
            "tags": tags,
            "source_tool": source_tool,
            "source_file": source_file,
            "version": version,
            "valid_from": valid_from,
            "observed_at": observed_at
        }

    def format_items(self, items):
        formatted_items = []

        for item in items:
            formatted_items.append(self.format_item(item))

        return formatted_items

    # ============================================================
    # SEARCH METHODS
    # ============================================================

    def search_by_type(self, item_type):
        items = self.db.get_current_items_by_type(item_type)
        return self.format_items(items)

    def search_by_keyword(self, keyword):
        items = self.db.search_current_items(keyword)
        return self.format_items(items)

    def get_all_current_items(self):
        items = self.db.get_all_current_items()
        return self.format_items(items)

    # ============================================================
    # TEXT FOR LLM / USER
    # ============================================================

    def items_to_context_text(self, items, max_items=20):
        if not items:
            return "No structured items found."

        context_lines = []

        for index, item in enumerate(items[:max_items], start=1):
            context_lines.append(
                f"Item {index}\n"
                f"Type: {item['item_type']}\n"
                f"Title: {item['title']}\n"
                f"Summary: {item['summary']}\n"
                f"Tags: {item['tags']}\n"
                f"Source: {item['source_tool']}/{item['source_file']}\n"
                f"Version: {item['version']}"
            )

        return "\n\n---\n\n".join(context_lines)

    def search_as_context(self, item_type=None, keyword=None, max_items=20):
        if item_type:
            items = self.search_by_type(item_type)
        elif keyword:
            items = self.search_by_keyword(keyword)
        else:
            items = self.get_all_current_items()

        return self.items_to_context_text(
            items=items,
            max_items=max_items
        )