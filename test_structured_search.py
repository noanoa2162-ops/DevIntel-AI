from structured_search import StructuredSearch


search = StructuredSearch()

print("=== Search by type: warning ===")
warnings_context = search.search_as_context(
    item_type="warning",
    max_items=5
)

print(warnings_context)


print("\n\n=== Search by keyword: rtl ===")
rtl_context = search.search_as_context(
    keyword="rtl",
    max_items=5
)

print(rtl_context)


print("\n\n=== Search by type: decision ===")
decisions_context = search.search_as_context(
    item_type="decision",
    max_items=5
)

print(decisions_context)