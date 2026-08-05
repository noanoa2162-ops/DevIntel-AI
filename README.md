# DevIntel AI

An event-driven RAG system for querying project documentation created by AI coding tools.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LlamaIndex](https://img.shields.io/badge/LlamaIndex-Workflow-6B46C1)](https://www.llamaindex.ai/)
[![Tests](https://github.com/noanoa2162-ops/DevIntel-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/noanoa2162-ops/DevIntel-AI/actions/workflows/tests.yml)

## Overview

AI-assisted development tools often spread important context across Markdown files: architecture decisions, implementation rules, warnings, and known limitations. DevIntel AI turns that documentation into a searchable knowledge layer with two complementary retrieval paths:

- **Semantic retrieval** for open-ended questions, backed by Cohere embeddings and Pinecone.
- **Structured retrieval** for decisions, rules, warnings, and limitations, backed by a versioned SQLite store.

A rule-based router selects the appropriate path, and a LlamaIndex event workflow handles validation, retrieval, confidence checks, answer synthesis, and source formatting.

## Architecture

```text
User question
      |
      v
Validation -> Route selection
                 |
        +--------+---------+
        |                  |
        v                  v
Semantic route       Structured route
Pinecone retrieval   SQLite query
Confidence check     Filter by type/keyword
        |                  |
        +--------+---------+
                 v
        Gemini synthesis
                 |
                 v
       Answer with sources
```

## Core Capabilities

- Discovers Markdown files under `.cursor`, `.kiro`, and `.claude`.
- Extracts supported facts into four explicit categories: decision, rule, warning, and limitation.
- Uses file hashes to skip unchanged documents and preserve extraction history.
- Retrieves semantically related documentation from Pinecone.
- Rejects low-confidence semantic matches instead of generating unsupported answers.
- Returns source tool, file name, and similarity score where available.
- Exposes the workflow through a Gradio chat interface.

## Technology

| Area | Tools |
| --- | --- |
| Workflow | LlamaIndex Workflow |
| Language model | Google Gemini |
| Embeddings | Cohere |
| Vector search | Pinecone |
| Structured storage | SQLite |
| Interface | Gradio |
| Runtime | Python 3.12, uv |

## Project Structure

```text
DevIntel-AI/
├── main.py                 # Gradio entry point
├── workflow.py             # Event-driven orchestration
├── rag_engine.py           # Semantic retrieval and synthesis
├── router.py               # Semantic/structured route selection
├── data_extractor.py       # Markdown knowledge extraction
├── database.py             # Versioned SQLite storage
├── structured_search.py    # Structured query layer
├── notebooks/              # Semantic ingestion experiments
├── tests/                  # Deterministic unit tests
├── draw_workflow.py        # Workflow diagram generator
└── rag_workflow_all_paths.html
```

## Getting Started

### Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Gemini, Cohere, and Pinecone credentials
- A Pinecone index populated with the project documentation

### Installation

```bash
git clone https://github.com/noanoa2162-ops/DevIntel-AI.git
cd DevIntel-AI
uv sync
```

Copy `.env.example` to `.env` and replace the placeholder values:

```env
COHERE_API_KEY=your_cohere_api_key
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=agentic-docs-rag
GOOGLE_API_KEY=your_google_api_key
DOCS_PROJECT_PATH=C:/path/to/your/markdown-project
```

The semantic ingestion stages are demonstrated in the numbered notebooks. The structured route can be prepared with:

```bash
uv run python data_extractor.py
```

Start the chat interface:

```bash
uv run python main.py
```

Gradio prints the local application URL in the terminal.

## Tests

The router and SQLite layers have deterministic tests that run without API credentials:

```bash
python -m unittest discover -s tests -v
```

The same command runs in GitHub Actions on pushes and pull requests.

## Design Decisions

- **Dual retrieval:** category/list questions do not need vector similarity, while open-ended questions benefit from semantic search.
- **Grounded answers:** prompts explicitly restrict synthesis to retrieved context.
- **Confidence gate:** weak semantic matches stop before synthesis.
- **Versioned extraction:** changed documents create a new structured-data version while historical records remain queryable.
- **Local structured store:** generated SQLite data stays outside Git and can be rebuilt from source Markdown.

## Current Scope

- Routing is rule-based and may need refinement for ambiguous mixed-intent questions.
- Structured discovery currently scans top-level Markdown files in supported agent folders.
- The semantic route depends on a prepared Pinecone index and external API availability.
- This repository is a focused portfolio project, not a hosted multi-tenant service.

## Security

API keys are loaded from environment variables. The real `.env`, generated SQLite database, virtual environment, caches, and notebook checkpoints are excluded from version control.
