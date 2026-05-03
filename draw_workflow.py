from llama_index.utils.workflow import draw_all_possible_flows

from workflow import RAGWorkflow


draw_all_possible_flows(
    RAGWorkflow,
    filename="rag_workflow_all_paths.html"
)

print("Workflow diagram created: rag_workflow_all_paths.html")