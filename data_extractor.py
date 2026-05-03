import os
import json
import hashlib
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from llama_index.llms.google_genai import GoogleGenAI

from database import StructuredDataDB
from config import GOOGLE_API_KEY, validate_environment


load_dotenv()


DOCS_PROJECT_PATH = Path(os.getenv("DOCS_PROJECT_PATH", "")).resolve()


AGENTIC_TOOL_FOLDERS = {
    "cursor": ".cursor",
    "kiro": ".kiro",
    "claude": ".claude",
}


EXTRACTION_PROMPT_TEMPLATE = """
You are a structured data extraction engine.

Your task is to read Markdown documentation created by Agentic Coding tools
and extract structured project knowledge.

Extract only information that is explicitly supported by the Markdown content.

Allowed item types:
- decision
- rule
- warning
- limitation

Definitions:
- decision: A technical, design, architecture, UX, or implementation decision.
- rule: A guideline, instruction, convention, or required behavior.
- warning: A risk, sensitive area, caution, "do not touch" note, or important concern.
- limitation: A technical constraint, missing capability, or known restriction.

Return JSON only.
Do not add markdown.
Do not add explanations.
Do not invent information.

Required JSON structure:
{{
  "items": [
    {{
      "item_type": "decision | rule | warning | limitation",
      "title": "short title",
      "summary": "short clear summary",
      "tags": ["tag1", "tag2"]
    }}
  ]
}}

Rules:
- If no relevant items are found, return {{"items": []}}.
- item_type must be one of: decision, rule, warning, limitation.
- title should be concise.
- summary should be clear and specific.
- tags should be short English technical tags.
- Do not include duplicate items.
- Do not include personal opinions.
- Do not include information that is not in the content.

Markdown metadata:
Tool: {tool}
File name: {file_name}

Markdown content:
---------------------
{content}
---------------------
"""


class DataExtractor:
    def __init__(self):
        validate_environment()

        if not DOCS_PROJECT_PATH.exists():
            raise ValueError(
                f"DOCS_PROJECT_PATH does not exist: {DOCS_PROJECT_PATH}"
            )

        self.db = StructuredDataDB()

        self.llm = GoogleGenAI(
            model="gemini-2.5-flash-lite",
            api_key=GOOGLE_API_KEY,
            temperature=0
        )

    # ============================================================
    # FILE HELPERS
    # ============================================================

    def calculate_file_hash(self, file_path):
        file_content = file_path.read_bytes()
        return hashlib.sha256(file_content).hexdigest()

    def get_last_modified(self, file_path):
        timestamp = file_path.stat().st_mtime
        return datetime.fromtimestamp(timestamp).isoformat()

    def read_markdown_file(self, file_path):
        return file_path.read_text(encoding="utf-8")

    def get_markdown_files(self):
        markdown_files = []

        for tool_name, folder_name in AGENTIC_TOOL_FOLDERS.items():
            folder_path = DOCS_PROJECT_PATH / folder_name

            if not folder_path.exists():
                continue

            for file_path in folder_path.glob("*.md"):
                markdown_files.append(
                    {
                        "tool": tool_name,
                        "file_path": file_path
                    }
                )

        return markdown_files

    # ============================================================
    # JSON CLEANING / VALIDATION
    # ============================================================

    def clean_json_response(self, response_text):
        cleaned_text = response_text.strip()

        if cleaned_text.startswith("```json"):
            cleaned_text = cleaned_text.replace("```json", "", 1).strip()

        if cleaned_text.startswith("```"):
            cleaned_text = cleaned_text.replace("```", "", 1).strip()

        if cleaned_text.endswith("```"):
            cleaned_text = cleaned_text[:-3].strip()

        return cleaned_text

    def validate_items(self, items):
        allowed_types = {
            "decision",
            "rule",
            "warning",
            "limitation"
        }

        valid_items = []

        for item in items:
            if not isinstance(item, dict):
                continue

            item_type = item.get("item_type", "").strip()

            if item_type not in allowed_types:
                continue

            title = item.get("title", "").strip()
            summary = item.get("summary", "").strip()
            tags = item.get("tags", [])

            if not title or not summary:
                continue

            if not isinstance(tags, list):
                tags = []

            valid_items.append(
                {
                    "item_type": item_type,
                    "title": title,
                    "summary": summary,
                    "tags": tags
                }
            )

        return valid_items

    # ============================================================
    # LLM EXTRACTION
    # ============================================================

    def extract_items_from_content(self, tool, file_name, content):
        prompt = EXTRACTION_PROMPT_TEMPLATE.format(
            tool=tool,
            file_name=file_name,
            content=content
        )

        response = self.llm.complete(prompt)
        response_text = str(response)

        cleaned_json = self.clean_json_response(response_text)

        try:
            parsed_data = json.loads(cleaned_json)
        except json.JSONDecodeError:
            print(f"Failed to parse JSON for file: {file_name}")
            print(cleaned_json)
            return []

        items = parsed_data.get("items", [])

        if not isinstance(items, list):
            return []

        return self.validate_items(items)

    # ============================================================
    # PROCESS SINGLE FILE
    # ============================================================

    def process_file(self, tool, file_path):
        file_path = file_path.resolve()
        file_name = file_path.name
        file_hash = self.calculate_file_hash(file_path)
        last_modified = self.get_last_modified(file_path)

        source_id, version, should_process = self.db.upsert_source(
            tool=tool,
            file_path=str(file_path),
            file_name=file_name,
            file_hash=file_hash,
            last_modified=last_modified
        )

        current_items_count = self.db.count_current_items_by_source(source_id)

        if not should_process and current_items_count > 0:
            print(f"Skipped unchanged file: {file_name}")
            return {
                "file_name": file_name,
                "status": "skipped",
                "items_count": 0
            }

        if not should_process and current_items_count == 0:
            print(f"Reprocessing incomplete file: {file_name}")
            should_process = True

        if should_process and current_items_count > 0:
            self.db.mark_current_items_as_old(source_id)

        content = self.read_markdown_file(file_path)

        try:
            extracted_items = self.extract_items_from_content(
                tool=tool,
                file_name=file_name,
                content=content
            )

        except Exception as error:
            error_text = str(error)

            if (
                "429" in error_text
                or "RESOURCE_EXHAUSTED" in error_text
                or "quota" in error_text.lower()
            ):
                print("\nGemini quota limit reached.")
                print("The extraction stopped safely.")
                print("Replace the API key or run the script again later.")
                raise

            raise

        self.db.insert_items_for_source(
            source_id=source_id,
            source_tool=tool,
            source_file=file_name,
            version=version,
            items=extracted_items
        )

        print(
            f"Processed file: {file_name} | "
            f"tool={tool} | "
            f"version={version} | "
            f"items={len(extracted_items)}"
        )

        return {
            "file_name": file_name,
            "status": "processed",
            "items_count": len(extracted_items)
        }

    # ============================================================
    # RUN FULL EXTRACTION
    # ============================================================

    def run(self):
        markdown_files = self.get_markdown_files()

        print(f"Found {len(markdown_files)} markdown files")

        results = []

        for file_data in markdown_files:
            result = self.process_file(
                tool=file_data["tool"],
                file_path=file_data["file_path"]
            )

            results.append(result)

        print("\nExtraction finished")
        print(f"Sources in DB: {self.db.count_sources()}")
        print(f"Current items in DB: {self.db.count_current_items()}")
        print(f"All history items in DB: {self.db.count_all_items()}")

        return results


if __name__ == "__main__":
    extractor = DataExtractor()
    extractor.run()