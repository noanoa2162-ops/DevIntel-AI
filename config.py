import os
from dotenv import load_dotenv


load_dotenv()


COHERE_API_KEY = os.getenv("COHERE_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "agentic-docs-rag")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")


def validate_environment():
    missing_keys = []

    if not COHERE_API_KEY:
        missing_keys.append("COHERE_API_KEY")

    if not PINECONE_API_KEY:
        missing_keys.append("PINECONE_API_KEY")

    if not GOOGLE_API_KEY:
        missing_keys.append("GOOGLE_API_KEY")

    if missing_keys:
        raise ValueError(
            "Missing environment variables: " + ", ".join(missing_keys)
        )