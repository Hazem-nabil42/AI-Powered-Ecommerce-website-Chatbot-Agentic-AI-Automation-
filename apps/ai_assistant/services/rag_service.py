import os
import logging
from typing import TypedDict, List, Dict, Any, Sequence

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END

logger = logging.getLogger(__name__)

class AgentState(TypedDict):
    messages: Sequence[BaseMessage]
    products: List[Dict[str, Any]]
    final_answer: str

class Neo4jGraphRAGService:
    """Simplified RAG service for product search and AI response generation."""
    
    def __init__(self):
        # Build LangGraph for structured retrieval + generation
        workflow = StateGraph(AgentState)
        workflow.add_node("retrieve", self.retrieve_node)
        workflow.add_node("generate", self.generate_node)
        
        workflow.set_entry_point("retrieve")
        workflow.add_edge("retrieve", "generate")
        workflow.add_edge("generate", END)
        
        self.app = workflow.compile()
        logger.info("Neo4j Graph RAG Service initialized")
        
    def retrieve_node(self, state: AgentState):
        """Retrieve relevant products - returns empty list, real retrieval done in views."""
        # Note: Actual product search is handled by search_products() in views
        # This node returns empty products (they're populated in the prompt building)
        return {"products": state.get("products", [])}

    def generate_node(self, state: AgentState):
        """Generate response summary from products and user query."""
        products = state.get("products", [])
        last_message = state["messages"][-1].content if state["messages"] else ""
        
        if not products:
            response = "لم أجد منتجات مطابقة لبحثك. جرب وصفاً مختلفاً."
        else:
            response = f"وجدت {len(products)} منتجات مطابقة:\n"
            for i, p in enumerate(products[:5], 1):
                title = p.get('title', 'منتج بدون اسم')
                price = p.get('price', 0)
                response += f"{i}. {title} - السعر: {price}\n"
        
        return {"final_answer": response}

    def process_query(self, query: str, products: List[Dict[str, Any]] = None) -> str:
        """Entry point for querying the Graph RAG."""
        if products is None:
            products = []
        
        initial_state = {
            "messages": [HumanMessage(content=query)],
            "products": products,
            "final_answer": ""
        }
        
        try:
            final_state = self.app.invoke(initial_state)
            return final_state.get("final_answer", "")
        except Exception as e:
            logger.error(f"RAG process query failed: {e}")
            return f"حدث خطأ أثناء معالجة الطلب: {str(e)}"

rag_service = Neo4jGraphRAGService()

