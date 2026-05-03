import asyncio

from llama_index.core.workflow import (
    Workflow,
    Event,
    StartEvent,
    StopEvent,
    Context,
    step,
)

from rag_engine import RAGEngine
from router import QuestionRouter
from structured_search import StructuredSearch


# ============================================================
# INTERNAL EVENTS
# ============================================================

class ValidationEvent(Event):
    status: str
    message: str = ""


class SemanticRouteEvent(Event):
    status: str
    message: str = ""


class StructuredRouteEvent(Event):
    status: str
    item_type: str | None = None
    keyword: str | None = None
    message: str = ""


class RetrievalEvent(Event):
    status: str
    message: str = ""


class ConfidenceEvent(Event):
    status: str
    message: str = ""


class StructuredSearchEvent(Event):
    status: str
    context_text: str = ""
    message: str = ""


class SynthesisEvent(Event):
    status: str
    answer_text: str = ""
    message: str = ""


# ============================================================
# PROMPT FOR STRUCTURED ANSWERS
# ============================================================

STRUCTURED_ANSWER_PROMPT_TEMPLATE = """
You are an assistant for a RAG system that answers questions about structured project knowledge.

Use only the structured context below to answer the user's question.

Important rules:
- Answer in Hebrew.
- Do not invent information.
- If the structured context does not contain enough information, say in Hebrew:
  "לא מצאתי מספיק מידע מובנה במסד הנתונים כדי לענות בביטחון."
- Keep technical terms in English when they appear in the source.
- Prefer concise bullet points.
- Mention source files when useful.
- Do not expose internal implementation details unless the user asks for them.

Structured context:
---------------------
{context}
---------------------

Question:
{question}

Answer:
"""


# ============================================================
# RAG WORKFLOW
# ============================================================

class RAGWorkflow(Workflow):
    def __init__(self):
        super().__init__(timeout=120)

        self.rag_engine = RAGEngine()
        self.router = QuestionRouter()
        self.structured_search = StructuredSearch()

    # ============================================================
    # STEP 1: VALIDATION
    # ============================================================

    @step
    async def validate_question(
        self,
        ctx: Context,
        ev: StartEvent
    ) -> ValidationEvent | StopEvent:
        question = ev.question
        cleaned_question = question.strip()

        await ctx.store.set("original_question", question)
        await ctx.store.set("cleaned_question", cleaned_question)

        if not cleaned_question:
            return StopEvent(result="נא להקליד שאלה.")

        if len(cleaned_question) < 4:
            return StopEvent(result="השאלה קצרה מדי. נסחי שאלה ברורה יותר.")

        return ValidationEvent(
            status="passed",
            message="Question is valid"
        )

    # ============================================================
    # STEP 2: ROUTER
    # ============================================================

    @step
    async def route_question(
        self,
        ctx: Context,
        ev: ValidationEvent
    ) -> SemanticRouteEvent | StructuredRouteEvent:
        cleaned_question = await ctx.store.get("cleaned_question")

        route_decision = self.router.route(cleaned_question)

        await ctx.store.set("route", route_decision.route)
        await ctx.store.set("route_reason", route_decision.reason)
        await ctx.store.set("structured_item_type", route_decision.item_type)
        await ctx.store.set("structured_keyword", route_decision.keyword)

        if route_decision.route == "structured_search":
            return StructuredRouteEvent(
                status="passed",
                item_type=route_decision.item_type,
                keyword=route_decision.keyword,
                message=route_decision.reason
            )

        return SemanticRouteEvent(
            status="passed",
            message=route_decision.reason
        )

    # ============================================================
    # SEMANTIC PATH: PINECONE RETRIEVAL
    # ============================================================

    @step
    async def retrieve_context(
        self,
        ctx: Context,
        ev: SemanticRouteEvent
    ) -> RetrievalEvent | StopEvent:
        cleaned_question = await ctx.store.get("cleaned_question")

        source_nodes = await asyncio.to_thread(
            self.rag_engine.retrieve,
            cleaned_question
        )

        if not source_nodes:
            return StopEvent(
                result="לא מצאתי מידע רלוונטי במסמכי הפרויקט כדי לענות על השאלה."
            )

        best_score = source_nodes[0].score
        if best_score is None:
            best_score = 0.0

        await ctx.store.set("source_nodes", source_nodes)
        await ctx.store.set("best_score", best_score)

        return RetrievalEvent(
            status="passed",
            message="Context retrieved successfully"
        )

    @step
    async def check_confidence(
        self,
        ctx: Context,
        ev: RetrievalEvent
    ) -> ConfidenceEvent | StopEvent:
        min_score = 0.40
        best_score = await ctx.store.get("best_score")

        if best_score < min_score:
            return StopEvent(
                result=(
                    "לא מצאתי מספיק מידע במסמכי הפרויקט כדי לענות בביטחון.\n\n"
                    "נסי לנסח את השאלה בצורה יותר ספציפית."
                )
            )

        return ConfidenceEvent(
            status="passed",
            message=f"Best score is high enough: {best_score:.4f}"
        )

    @step
    async def synthesize_answer(
        self,
        ctx: Context,
        ev: ConfidenceEvent
    ) -> SynthesisEvent | StopEvent:
        try:
            cleaned_question = await ctx.store.get("cleaned_question")
            source_nodes = await ctx.store.get("source_nodes")

            answer_text = await asyncio.to_thread(
                self.rag_engine.synthesize,
                cleaned_question,
                source_nodes
            )

            return SynthesisEvent(
                status="passed",
                answer_text=answer_text,
                message="Semantic answer synthesized successfully"
            )

        except Exception as error:
            return self.handle_llm_error(error)

    # ============================================================
    # STRUCTURED PATH: SQLITE SEARCH
    # ============================================================

    @step
    async def search_structured_data(
        self,
        ctx: Context,
        ev: StructuredRouteEvent
    ) -> StructuredSearchEvent | StopEvent:
        context_text = await asyncio.to_thread(
            self.structured_search.search_as_context,
            ev.item_type,
            ev.keyword,
            80
        )

        if not context_text or context_text == "No structured items found.":
            return StopEvent(
                result="לא מצאתי מידע מובנה מתאים במסד הנתונים."
            )

        await ctx.store.set("structured_context_text", context_text)

        return StructuredSearchEvent(
            status="passed",
            context_text=context_text,
            message="Structured data retrieved successfully"
        )

    @step
    async def synthesize_structured_answer(
        self,
        ctx: Context,
        ev: StructuredSearchEvent
    ) -> SynthesisEvent | StopEvent:
        try:
            cleaned_question = await ctx.store.get("cleaned_question")

            prompt = STRUCTURED_ANSWER_PROMPT_TEMPLATE.format(
                context=ev.context_text,
                question=cleaned_question
            )

            response = await asyncio.to_thread(
                self.rag_engine.llm.complete,
                prompt
            )

            answer_text = str(response).strip()

            return SynthesisEvent(
                status="passed",
                answer_text=answer_text,
                message="Structured answer synthesized successfully"
            )

        except Exception as error:
            return self.handle_llm_error(error)

    # ============================================================
    # FINAL FORMAT
    # ============================================================

    def format_sources(self, source_nodes):
        if not source_nodes:
            return "לא נמצאו מקורות."

        formatted_sources = []
        seen_sources = set()

        for source_node in source_nodes:
            node = source_node.node

            tool = node.metadata.get("tool", "unknown")
            file_name = node.metadata.get("file_name", "unknown")
            score = source_node.score

            source_key = (tool, file_name)

            if source_key in seen_sources:
                continue

            seen_sources.add(source_key)

            if score is None:
                formatted_sources.append(
                    f"{len(formatted_sources) + 1}. tool={tool} | file={file_name}"
                )
            else:
                formatted_sources.append(
                    f"{len(formatted_sources) + 1}. tool={tool} | file={file_name} | score={score:.4f}"
                )

        return "\n".join(formatted_sources)

    def format_structured_sources(self, context_text):
        source_lines = []

        for line in context_text.splitlines():
            if line.startswith("Source:"):
                source = line.replace("Source:", "").strip()

                if source not in source_lines:
                    source_lines.append(source)

        if not source_lines:
            return "לא נמצאו מקורות מובנים."

        formatted_sources = []

        for index, source in enumerate(source_lines, start=1):
            formatted_sources.append(f"{index}. {source}")

        return "\n".join(formatted_sources)

    @step
    async def format_response(
        self,
        ctx: Context,
        ev: SynthesisEvent
    ) -> StopEvent:
        route = await ctx.store.get("route")

        if route == "structured_search":
            structured_context_text = await ctx.store.get("structured_context_text")
            formatted_sources = self.format_structured_sources(structured_context_text)

            final_response = (
                f"{ev.answer_text}\n\n"
                f"---\n"
                f"### מקורות מובנים\n"
                f"{formatted_sources}"
            )

            return StopEvent(result=final_response)

        source_nodes = await ctx.store.get("source_nodes")
        formatted_sources = self.format_sources(source_nodes)

        final_response = (
            f"{ev.answer_text}\n\n"
            f"---\n"
            f"### מקורות\n"
            f"{formatted_sources}"
        )

        return StopEvent(result=final_response)

    # ============================================================
    # ERROR HANDLING
    # ============================================================

    def handle_llm_error(self, error):
        error_text = str(error)

        if (
            "429" in error_text
            or "RESOURCE_EXHAUSTED" in error_text
            or "quota" in error_text.lower()
        ):
            return StopEvent(
                result=(
                    "המערכת עובדת, אבל כרגע נגמרה מכסת הבקשות הזמנית של Gemini.\n\n"
                    "נסי שוב בעוד דקה, או החליפי למפתח API אחר."
                )
            )

        if "503" in error_text or "UNAVAILABLE" in error_text:
            return StopEvent(
                result=(
                    "המודל של Gemini עמוס כרגע.\n\n"
                    "נסי שוב בעוד כמה רגעים."
                )
            )

        return StopEvent(
            result=(
                "אירעה שגיאה בזמן יצירת התשובה.\n\n"
                f"פרטי השגיאה:\n{error}"
            )
        )