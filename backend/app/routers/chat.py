"""
Chat router with Server-Sent Events streaming.
"""
from __future__ import annotations
import json
import uuid
import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.models.schemas import ChatRequest, ChatResponse, SourceChunk
from app.services.chat_history import add_message, get_history
from app.rag.embeddings.gemini_embedder import embed_query
from app.rag.retrieval.pinecone_store import mmr_retrieval
from app.rag.retrieval.context_builder import build_context
from app.rag.prompts.templates import build_rag_prompt
from app.utils.logger import get_logger
from config import get_settings
import google.generativeai as genai

logger = get_logger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api", tags=["chat"])


def _get_llm():
    genai.configure(api_key=settings.gemini_api_key)
    return genai.GenerativeModel(
        model_name=settings.llm_model,
        generation_config=genai.types.GenerationConfig(
            temperature=settings.llm_temperature,
            max_output_tokens=settings.llm_max_tokens,
        ),
    )


@router.post("/chat")
async def chat(request: ChatRequest):
    """
    Ask a question about uploaded documents.
    Returns a Server-Sent Events stream with tokens + sources.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    session_id = request.session_id or str(uuid.uuid4())

    return StreamingResponse(
        _stream_answer(request.question, session_id, request.namespace),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Session-Id": session_id,
        },
    )


async def _stream_answer(question: str, session_id: str, namespace: str | None):
    """Generator that yields SSE events."""

    async def _send(event_type: str, data) -> str:
        payload = json.dumps({"type": event_type, "data": data})
        return f"data: {payload}\n\n"

    try:
        # 1. Embed query
        logger.info("query_embedding", session_id=session_id)
        query_embedding = await embed_query(question)

        # 2. MMR Retrieval
        logger.info("retrieval_start", session_id=session_id)
        docs = await mmr_retrieval(
            query_embedding=query_embedding,
            namespace=namespace,
        )

        if not docs:
            no_docs_msg = "I couldn't find information about that in the uploaded documents."
            yield await _send("token", no_docs_msg)
            yield await _send("sources", [])
            yield await _send("done", {"session_id": session_id})
            return

        # 3. Build context
        context, sources = build_context(docs)

        # 4. Get chat history
        history = get_history(session_id)

        # 5. Build prompt
        prompt = build_rag_prompt(question, context, history)

        # 6. Stream Gemini response
        logger.info("llm_stream_start", session_id=session_id, context_chunks=len(docs))
        llm = _get_llm()

        full_answer = ""
        stream = await asyncio.to_thread(
            llm.generate_content, prompt, stream=True
        )

        for chunk in stream:
            if chunk.text:
                full_answer += chunk.text
                yield await _send("token", chunk.text)

        # 7. Send sources
        source_dicts = [s.model_dump() for s in sources]
        yield await _send("sources", source_dicts)

        # 8. Save history
        add_message(session_id, "user", question)
        add_message(session_id, "assistant", full_answer)

        yield await _send("done", {"session_id": session_id})

        logger.info(
            "chat_complete",
            session_id=session_id,
            answer_length=len(full_answer),
            sources=len(sources),
        )

    except Exception as exc:
        logger.error("chat_error", session_id=session_id, error=str(exc), exc_info=True)
        yield await _send("error", str(exc))
        yield await _send("done", {"session_id": session_id})


@router.post("/chat/sync", response_model=ChatResponse)
async def chat_sync(request: ChatRequest):
    """
    Non-streaming fallback for clients that don't support SSE.
    """
    session_id = request.session_id or str(uuid.uuid4())

    try:
        query_embedding = await embed_query(request.question)
        docs = await mmr_retrieval(query_embedding=query_embedding, namespace=request.namespace)

        if not docs:
            return ChatResponse(
                answer="I couldn't find information about that in the uploaded documents.",
                sources=[],
                session_id=session_id,
                question=request.question,
            )

        context, sources = build_context(docs)
        history = get_history(session_id)
        prompt = build_rag_prompt(request.question, context, history)

        llm = _get_llm()
        response = await asyncio.to_thread(llm.generate_content, prompt)
        answer = response.text

        add_message(session_id, "user", request.question)
        add_message(session_id, "assistant", answer)

        return ChatResponse(
            answer=answer,
            sources=sources,
            session_id=session_id,
            question=request.question,
        )

    except Exception as exc:
        logger.error("chat_sync_error", error=str(exc), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(exc)}")
