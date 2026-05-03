from database import StructuredDataDB


db = StructuredDataDB()

print("Sources:", db.count_sources())
print("Current items:", db.count_current_items())
print("All history items:", db.count_all_items())

print("\n=== Decisions ===")
decisions = db.get_current_items_by_type("decision")

for item in decisions[:10]:
    item_type, title, summary, tags, source_tool, source_file, version, valid_from, observed_at = item
    print(f"- [{source_tool}/{source_file}] {title}")
    print(f"  {summary}")
    print(f"  tags: {tags}")
    print()

print("\n=== Rules ===")
rules = db.get_current_items_by_type("rule")

for item in rules[:10]:
    item_type, title, summary, tags, source_tool, source_file, version, valid_from, observed_at = item
    print(f"- [{source_tool}/{source_file}] {title}")
    print(f"  {summary}")
    print(f"  tags: {tags}")
    print()

print("\n=== Warnings ===")
warnings = db.get_current_items_by_type("warning")

for item in warnings[:10]:
    item_type, title, summary, tags, source_tool, source_file, version, valid_from, observed_at = item
    print(f"- [{source_tool}/{source_file}] {title}")
    print(f"  {summary}")
    print(f"  tags: {tags}")
    print()

print("\n=== Limitations ===")
limitations = db.get_current_items_by_type("limitation")

for item in limitations[:10]:
    item_type, title, summary, tags, source_tool, source_file, version, valid_from, observed_at = item
    print(f"- [{source_tool}/{source_file}] {title}")
    print(f"  {summary}")
    print(f"  tags: {tags}")
    print()

print("\n=== Search: rtl ===")
rtl_items = db.search_current_items("rtl")

for item in rtl_items[:10]:
    item_type, title, summary, tags, source_tool, source_file, version, valid_from, observed_at = item
    print(f"- ({item_type}) [{source_tool}/{source_file}] {title}")
    print(f"  {summary}")
    print(f"  tags: {tags}")
    print()