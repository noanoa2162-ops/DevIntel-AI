from dataclasses import dataclass

from pinecone import Pinecone

from llama_index.core import VectorStoreIndex
from llama_index.vector_stores.pinecone import PineconeVectorStore
from llama_index.embeddings.cohere import CohereEmbedding
from llama_index.llms.google_genai import GoogleGenAI

from config import (
    COHERE_API_KEY,
    PINECONE_API_KEY,
    PINECONE_INDEX_NAME,
    GOOGLE_API_KEY,
    validate_environment,
)


ANSWER_PROMPT_TEMPLATE = """
You are an assistant for a RAG system that answers questions about Markdown documentation files
created by Agentic Coding tools such as Cursor, Claude Code, and Kiro.

Use only the context below to answer the user's question.

Important rules:
- Answer in Hebrew.
- Do not invent information.
- If the context does not contain enough information, say in Hebrew:
  "לא מצאתי מספיק מידע במסמכי הפרויקט כדי לענות בביטחון."
- Keep technical terms in English when they appear in the source.
- If a source contains an exact phrase such as "soft navy blue", keep it and optionally explain it in Hebrew.
- Prefer 3-6 concise bullet points when the answer contains multiple details.
- Be clear, direct, and concise.

Context:
---------------------
{context}
---------------------

Question:
{question}

Answer:
"""


@dataclass
class SimpleRAGResponse:
    answer_text: str
    source_nodes: list

    def __str__(self):
        return self.answer_text


class RAGEngine:
    def __init__(self):
        validate_environment()

        self.retriever = None
        self.llm = None

        self._setup_engine()

    def _setup_engine(self):
        pc = Pinecone(api_key=PINECONE_API_KEY)
        pinecone_index = pc.Index(PINECONE_INDEX_NAME)

        vector_store = PineconeVectorStore(
            pinecone_index=pinecone_index
        )

        embed_model = CohereEmbedding(
            api_key=COHERE_API_KEY,
            model_name="embed-multilingual-v3.0",
            input_type="search_query"
        )

        self.llm = GoogleGenAI(
            model="gemini-2.5-flash-lite",
            api_key=GOOGLE_API_KEY,
            temperature=0
        )

        index = VectorStoreIndex.from_vector_store(
            vector_store=vector_store,
            embed_model=embed_model
        )

        self.retriever = index.as_retriever(
            similarity_top_k=5
        )

    def retrieve(self, question):
        source_nodes = self.retriever.retrieve(question)
        return source_nodes

    def synthesize(self, question, source_nodes):
        context_parts = []

        for index, source_node in enumerate(source_nodes, start=1):
            node = source_node.node

            tool = node.metadata.get("tool", "unknown")
            file_name = node.metadata.get("file_name", "unknown")

            context_parts.append(
                f"Source {index}\n"
                f"Tool: {tool}\n"
                f"File: {file_name}\n"
                f"Content:\n{node.text}"
            )

        context = "\n\n---\n\n".join(context_parts)

        prompt = ANSWER_PROMPT_TEMPLATE.format(
            context=context,
            question=question
        )

        response = self.llm.complete(prompt)

        return str(response).strip()

    def answer(self, question):
        source_nodes = self.retrieve(question)
        answer_text = self.synthesize(question, source_nodes)

        return SimpleRAGResponse(
            answer_text=answer_text,
            source_nodes=source_nodes
        )