from router import QuestionRouter


router = QuestionRouter()

questions = [
    "תני לי את כל ההחלטות בפרויקט",
    "אילו מגבלות קיימות בפרויקט?",
    "אילו אזהרות יש?",
    "מה הכללים לגבי UI?",
    "מה כתוב על RTL?",
    "מה הצבע העיקרי שנבחר לדיזיין?",
    "איזה מידע נשמר ב-localStorage?",
    "תני לי רשימה של דברים שקשורים ל-rtl"
]

for question in questions:
    decision = router.route(question)

    print("Question:", question)
    print("Route:", decision.route)
    print("Item type:", decision.item_type)
    print("Keyword:", decision.keyword)
    print("Reason:", decision.reason)
    print("---")