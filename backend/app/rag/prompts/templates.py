"""
LLM prompt templates for grounded answer generation.
"""

SYSTEM_PROMPT = """You are a precise document assistant. Your role is to answer questions
using ONLY the information provided in the document excerpts below.

Rules you MUST follow:
1. Base your answer exclusively on the provided context.
2. If the information is not available in the context, respond with:
   "I couldn't find information about that in the uploaded documents."
3. Never fabricate, speculate, or use outside knowledge.
4. Always cite your sources using the [Source N] markers from the context.
5. Be clear, concise, and well-structured in your response.
6. When referencing information, mention the source file and page number.

Format your response as:
[Your answer here]

Sources:
• [Source N] filename (Page X)
(list only sources you actually referenced)"""


def build_rag_prompt(question: str, context: str, history: list[dict] | None = None) -> str:
    """
    Build the full RAG prompt with context and optional chat history.
    """
    history_section = ""
    if history:
        history_lines = []
        for msg in history[-6:]:  # last 3 exchanges
            role = "User" if msg["role"] == "user" else "Assistant"
            history_lines.append(f"{role}: {msg['content'][:300]}")
        if history_lines:
            history_section = "\n\nConversation history (for context only):\n" + "\n".join(history_lines) + "\n"

    return f"""{SYSTEM_PROMPT}

{history_section}
Document Context:
{context}

Question: {question}

Answer:"""


EMBEDDING_ENHANCEMENT_PROMPT = """Enhance this search query for better document retrieval.
Original query: {query}
Enhanced query (keep it concise, add relevant synonyms if helpful):"""
