import os
import time
from dataclasses import dataclass
from typing import TypedDict, List, Dict, Any, Sequence

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langchain_community.graphs import Neo4jGraph
from langchain_groq import ChatGroq

@dataclass(slots=True)
class GroqResult:
    text: str
    tokens_in: int
    tokens_out: int
    latency_ms: int
    model_used: str
    content_filtered: bool = False

class GroqError(Exception):
    pass

class GroqTimeoutError(GroqError):
    pass

def generate_response(system_prompt: str, user_message: str, history: list[dict] | None = None) -> GroqResult:
    """Standard standalone function to hook seamlessly into views.py's expectation."""
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        raise GroqError("GROQ_API_KEY is not configured")

    # Use a fast Groq model
    model_name = os.environ.get("GROQ_MODEL_NAME", "llama3-70b-8192")
    
    try:
        chat = ChatGroq(
            temperature=0.3,
            model_name=model_name,
            groq_api_key=api_key,
        )
    except Exception as e:
        raise GroqError(str(e))

    messages = [SystemMessage(content=system_prompt)]
    for item in history or []:
        if item.get("role") == "user":
            messages.append(HumanMessage(content=item.get("content", "")))
        else:
            messages.append(AIMessage(content=item.get("content", "")))
    messages.append(HumanMessage(content=user_message))

    started = time.perf_counter()
    try:
        response = chat.invoke(messages)
    except TimeoutError as exc:
        raise GroqTimeoutError(str(exc)) from exc
    except Exception as exc:
        raise GroqError(str(exc)) from exc

    latency_ms = int((time.perf_counter() - started) * 1000)
    
    # Try to extract token counts if available
    tokens_in = response.response_metadata.get('token_usage', {}).get('prompt_tokens', 0) if hasattr(response, 'response_metadata') else 0
    tokens_out = response.response_metadata.get('token_usage', {}).get('completion_tokens', 0) if hasattr(response, 'response_metadata') else 0
    
    return GroqResult(
        text=response.content.strip() if hasattr(response, 'content') else "",
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        latency_ms=latency_ms,
        model_used=model_name,
        content_filtered=False,
    )
