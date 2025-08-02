from typing import Annotated, TypedDict

from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import InjectedState

from agents.self_rag.answer_grader import answer_grader
from agents.self_rag.generator import generator
from agents.self_rag.hallucination_grader import hallucination_grader
from agents.self_rag.question_rewriter import question_rewriter
from agents.self_rag.retrieval_grader import retrieval_grader
from agents.self_rag.retriver import retriver
from models.base import ChatbotState
from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService


class SelfRagState(TypedDict):
    thesis: PydanticThesis
    question: str
    generation: str
    retrieval: str = None
    attempts_count: int


class SelfRag(BaseService):
    MAX_ATTEMPTS = 2

    def __init__(self):
        super().__init__()

        self._workflow = self._create_workflow()

    def _create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(SelfRagState)

        workflow_builder.add_node("retrieve", self.retrieve)
        workflow_builder.add_node("rewrite_question", self.rewrite_question)
        workflow_builder.add_node("grade_retrival", self.grade_retrival)
        workflow_builder.add_node("generate", self.generate)

        workflow_builder.add_edge(START, "retrieve")
        workflow_builder.add_edge("retrieve", "grade_retrival")
        workflow_builder.add_conditional_edges(
            "grade_retrival",
            self.decide_to_generate,
            {
                "generate": "generate",
                "rewrite_question": "rewrite_question",
            },
        )
        workflow_builder.add_edge("rewrite_question", "retrieve")
        workflow_builder.add_conditional_edges(
            "generate",
            self.grade_generation,
            {
                "generate": "generate",
                "rewrite_question": "rewrite_question",
                END: END,
            },
        )

        return workflow_builder.compile()

    def run(
        self,
        query: str,
        thesis: PydanticThesis,
    ) -> str:
        print("---RUN---")

        initial_state: SelfRagState = {
            "question": query,
            "thesis": thesis,
            "attempts_count": 0,
        }

        final_state = self._workflow.invoke(input=initial_state)

        return final_state.get("generation", "No generation produced")

    def retrieve(self, state: SelfRagState):
        print("---RETRIEVE---")

        result = retriver.retrieve(query=state["question"], thesis=state["thesis"])

        state["retrieval"] = result
        state["attempts_count"] = state.get("attempts_count", 0) + 1

        return state

    def rewrite_question(self, state: SelfRagState):
        print("---REWRITE QUESTION---")

        rewritten_question = question_rewriter.rewrite(
            question=state["question"], thesis=state["thesis"]
        )

        state["question"] = rewritten_question
        return state

    def grade_retrival(self, state: SelfRagState):
        print("---GRADE RETRIEVAL---")

        result = retrieval_grader.grade(
            query=state["question"], retrieval=state["retrieval"]
        ).is_relevant

        if state["attempts_count"] < self.MAX_ATTEMPTS:
            state["retrieval"] = state["retrieval"] if result else None

        return state

    def generate(self, state: SelfRagState):
        print("---GENERATE---")

        result = generator.generate(
            question=state["question"], context=state["retrieval"]
        )

        state["generation"] = result
        return state

    def decide_to_generate(self, state: SelfRagState):
        print("---DECIDE TO GENERATE---")

        if state["retrieval"] is None:
            return "rewrite_question"

        return "generate"

    def grade_generation(self, state: SelfRagState):
        print("---GRADE GENERATION---")
        if state["attempts_count"] >= self.MAX_ATTEMPTS:
            print("Max attempts reached, ending workflow.")
            return END

        print("---CHECK HALLUCINATION---")
        result = hallucination_grader.grade(
            generation=state["generation"], retrieval=state["retrieval"]
        ).is_grounded

        if result is False:
            return "generate"

        print("---CHECK ANSWER USEFULNESS---")
        result = answer_grader.grade(
            question=state["question"], generation=state["generation"]
        ).is_useful

        if result is False:

            return "rewrite_question"

        return END


self_rag_instance = SelfRag()

TOOL_PROMPT = """論文內容的智能問答工具

## 調用時機
- 用戶詢問與論文相關的具體問題
- 需要查找論文中的特定內容、概念或數據
- 要求基於論文內容的詳細說明或解釋
- 需要論文內容摘要或分析時

## 輸入參數
- query: 用戶關於論文的問題（支援中英文）

## 輸出特點
- 基於論文實際內容的準確回答
- 經過相關性與真實性驗證
- 學術規範的專業表達
- 適當標註不確定性或限制
"""


@tool(
    description=TOOL_PROMPT,
)
def self_rag_tool(query: str, state: Annotated[ChatbotState, InjectedState]) -> str:
    thesis = state.get("thesis")
    if not thesis:
        return "Error: No thesis available for self-RAG"
    return self_rag_instance.run(query, thesis)
