from typing import List, TypedDict

from langchain_core.documents import Document
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agents.self_rag.answer_grader import SelfRagAnswerGrader
from agents.self_rag.generator import SelfRagGenerator
from agents.self_rag.hallucination_grader import SelfRagHallucinationGrader
from agents.self_rag.question_rewriter import SelfRagQuestionRewriter
from agents.self_rag.retrieval_grader import SelfRagRetrievalGrader
from agents.self_rag.retriver import SelfRagRetriever
from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService


class SelfRagState(TypedDict):
    thesis: PydanticThesis
    question: str
    generation: str
    retrieval: List[Document] = None
    attempts_count: int


class SelfRag(BaseService):
    MAX_ATTEMPTS = 2

    def __init__(
        self,
        self_rag_retriever: SelfRagRetriever,
        self_rag_retrieval_grader: SelfRagRetrievalGrader,
        self_rag_question_rewriter: SelfRagQuestionRewriter,
        self_rag_hallucination_grader: SelfRagHallucinationGrader,
        self_rag_generator: SelfRagGenerator,
        self_rag_answer_grader: SelfRagAnswerGrader,
    ):
        super().__init__()
        self.__retriever = self_rag_retriever
        self.__retrieval_grader = self_rag_retrieval_grader
        self.__question_rewriter = self_rag_question_rewriter
        self.__hallucination_grader = self_rag_hallucination_grader
        self.__generator = self_rag_generator
        self.__answer_grader = self_rag_answer_grader

        self._workflow = self._create_workflow()

    def _create_workflow(self) -> CompiledStateGraph:
        workflow_builder = StateGraph(SelfRagState)

        workflow_builder.add_node("retrieve", self.retrieve)
        workflow_builder.add_node("rewrite_question", self.rewrite_question)
        workflow_builder.add_node("grade_retrival", self.grade_retrival)
        workflow_builder.add_node("generate", self.generate)

        workflow_builder.add_edge(START, "rewrite_question")
        workflow_builder.add_edge("rewrite_question", "retrieve")
        workflow_builder.add_edge("retrieve", "grade_retrival")
        workflow_builder.add_conditional_edges(
            "grade_retrival",
            self.decide_to_generate,
            {
                "generate": "generate",
                "rewrite_question": "rewrite_question",
            },
        )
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

    async def run(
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

        final_state = await self._workflow.ainvoke(input=initial_state)

        return final_state.get("generation", "No generation produced")

    async def retrieve(self, state: SelfRagState):
        print("---RETRIEVE---")

        if state["attempts_count"] > self.MAX_ATTEMPTS:
            return state

        result = await self.__retriever.retrieve(
            query=state["question"], thesis=state["thesis"]
        )

        state["retrieval"] = result
        state["attempts_count"] = state.get("attempts_count", 0) + 1

        return state

    def rewrite_question(self, state: SelfRagState):
        print("---REWRITE QUESTION---")

        rewritten_question = self.__question_rewriter.rewrite(
            question=state["question"], thesis=state["thesis"]
        )

        state["question"] = rewritten_question
        return state

    def grade_retrival(self, state: SelfRagState):
        print("---GRADE RETRIEVAL---")

        if state["attempts_count"] > self.MAX_ATTEMPTS:
            return state

        result = []
        for doc in state["retrieval"]:
            print(f"Grading document: {doc.page_content[:100]}...")
            if self.__retrieval_grader.grade(
                query=state["question"], retrieval=doc.page_content
            ):
                print("Document is relevant.")
                result.append(doc)
            else:
                print("Document is not relevant.")

        state["retrieval"] = result
        return state

    def generate(self, state: SelfRagState):
        print("---GENERATE---")

        state["generation"] = self.__generator.generate(
            question=state["question"],
            context=self.__documents_to_string(state.get("retrieval", [])),
        )

        return state

    def decide_to_generate(self, state: SelfRagState):
        print("---DECIDE TO GENERATE---")

        if not any(state["retrieval"]):
            return "rewrite_question"

        return "generate"

    def grade_generation(self, state: SelfRagState):
        print("---GRADE GENERATION---")
        if state["attempts_count"] >= self.MAX_ATTEMPTS:
            print("Max attempts reached, ending workflow.")
            return END

        print("---CHECK HALLUCINATION---")
        result = self.__hallucination_grader.grade(
            generation=state["generation"],
            retrieval=self.__documents_to_string(state.get("retrieval", [])),
        ).is_grounded

        if result is False:
            return "generate"

        print("---CHECK ANSWER USEFULNESS---")
        result = self.__answer_grader.grade(
            question=state["question"], generation=state["generation"]
        ).is_useful

        if result is False:
            return "rewrite_question"

        return END

    def __documents_to_string(self, docs: List[Document]) -> str:
        return "\n\n".join(doc.page_content for doc in docs)
