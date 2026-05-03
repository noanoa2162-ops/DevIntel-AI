import gradio as gr

from workflow import RAGWorkflow


# ============================================================
# CREATE WORKFLOW
# ============================================================
# כאן אנחנו יוצרות מופע אחד של ה-Workflow.
#
# RAGWorkflow כבר יודע:
# - להתחיל מ-StartEvent
# - לעבור בין @step
# - להשתמש ב-Context בתור State
# - להחזיר StopEvent בסוף
# ============================================================

workflow = RAGWorkflow()


# ============================================================
# GRADIO FUNCTION
# ============================================================
# זו הפונקציה ש-Gradio מפעיל בכל פעם שהמשתמשת שולחת שאלה.
#
# בגלל ש-LlamaIndex Workflow עובד בצורה async,
# גם הפונקציה הזו מוגדרת עם async.
#
# message = השאלה שהמשתמשת כתבה
# history = היסטוריית הצ'אט, כרגע לא חייבים להשתמש בה
# ============================================================

async def answer_question(message, history):
    try:
        # כאן אנחנו מפעילות את ה-Workflow.
        #
        # question=message נכנס ל-StartEvent.
        # כלומר בתוך ה-Workflow יהיה אפשר לקרוא:
        # ev.question
        #
        # בסוף ה-Workflow מחזיר StopEvent,
        # ו-LlamaIndex מחזיר לנו את result שלו.
        result = await workflow.run(question=message)

        return result

    except Exception as error:
        error_text = str(error)

        if (
            "429" in error_text
            or "RESOURCE_EXHAUSTED" in error_text
            or "quota" in error_text.lower()
        ):
            return (
                "המערכת עובדת, אבל כרגע נגמרה מכסת הבקשות הזמנית של Gemini.\n\n"
                "נסי שוב בעוד דקה, או החליפי למפתח API אחר."
            )

        if "503" in error_text or "UNAVAILABLE" in error_text:
            return (
                "המודל של Gemini עמוס כרגע.\n\n"
                "נסי שוב בעוד כמה רגעים."
            )

        return (
            "אירעה שגיאה בזמן הרצת ה-Workflow.\n\n"
            f"פרטי השגיאה:\n{error}"
        )


# ============================================================
# GRADIO UI
# ============================================================
# כאן אנחנו בונות את ממשק הצ'אט.
#
# שימי לב:
# כל הלוגיקה האמיתית כבר לא נמצאת כאן.
# main.py אחראי רק על UI.
# ה-Workflow אחראי על הזרימה.
# rag_engine אחראי על RAG טכני.
# ============================================================

demo = gr.ChatInterface(
    fn=answer_question,
    title="Agentic Docs RAG",
    description=(
        "שאלי שאלות על מסמכי Markdown של כלי Agentic Coding. "
        "המערכת תריץ Workflow מבוסס Events: "
        "Validation → Retrieval → Confidence → Synthesis → Response."
    ),
    examples=[
        "מה הצבע העיקרי שנבחר לדיזיין של המערכת?",
        "האם קיימת הנחיה לגבי RTL בממשק?",
        "אילו מגבלות טכניות קיימות בפרויקט?",
        "אילו סטטוסים קיימים למועמד?",
        "איזה מידע נשמר ב-localStorage?"
    ],
)


# ============================================================
# RUN APP
# ============================================================
# הרצת האפליקציה.
# ============================================================

if __name__ == "__main__":
    demo.launch()