"""
Multi-query generator.

Uses the Gemini LLM to expand a single user question into N diverse sub-queries.
Each sub-query explores a different angle / phrasing, maximising recall across
the hybrid retrieval pipeline.

Falls back to [original_question] on any failure so the pipeline always continues.
"""
from __future__ import annotations
import json
import asyncio
import re
import google.generativeai as genai
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()

_PROMPT_TEMPLATE = """\
You are an expert at query reformulation for a document retrieval system.

Given the user question below, generate exactly {count} distinct search queries \
that together maximise the chance of retrieving all relevant information.

Guidelines:
- Each query must target a different aspect or phrasing of the same information need
- Queries must be concise (under 20 words each)
- Do NOT repeat the original question verbatim
- Return ONLY a valid JSON array of strings — no markdown, no extra text

User question: {question}

Return format: ["query one", "query two", "query three"]"""


def _parse_queries(raw: str) -> list[str]:
    """
    Robustly extract a list of query strings from LLM output.

    Tries three strategies in order:
      1. Direct json.loads() — works when the model returns valid JSON.
      2. Extract the first [...] block and json.loads() it — handles leading/
         trailing prose the model sometimes adds.
      3. Regex extraction of all double-quoted strings — last resort for
         truncated/malformed JSON (e.g. "Unterminated string" errors).
    """
    # Strip markdown code fences
    cleaned = re.sub(r"```(?:json)?", "", raw).strip().rstrip("```").strip()

    # Strategy 1: direct parse
    try:
        result = json.loads(cleaned)
        if isinstance(result, list):
            return [q.strip() for q in result if isinstance(q, str) and q.strip()]
    except json.JSONDecodeError:
        pass

    # Strategy 2: extract first [...] block
    bracket_match = re.search(r"\[.*?\]", cleaned, re.DOTALL)
    if bracket_match:
        try:
            result = json.loads(bracket_match.group())
            if isinstance(result, list):
                return [q.strip() for q in result if isinstance(q, str) and q.strip()]
        except json.JSONDecodeError:
            pass

    # Strategy 3: pull out every double-quoted string (handles truncated JSON)
    quoted = re.findall(r'"([^"]{3,})"', cleaned)
    queries = [q.strip() for q in quoted if q.strip()]
    return queries


async def generate_queries(
    question: str,
    count: int | None = None,
) -> list[str]:
    """
    Generate multiple search queries from the original user question.

    Args:
        question: The original user question.
        count:    Number of sub-queries to generate (defaults to settings.multiquery_count).

    Returns:
        List of query strings. Always includes at least the original question
        as a safe fallback.
    """
    n = count or settings.multiquery_count

    try:
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel(
            model_name=settings.llm_model,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,        # Higher temp → more query diversity
                max_output_tokens=256,  # Short JSON array needs far less than 512
            ),
        )

        prompt = _PROMPT_TEMPLATE.format(count=n, question=question)
        response = await asyncio.to_thread(model.generate_content, prompt)
        raw = response.text.strip()

        queries = _parse_queries(raw)

        if not queries:
            raise ValueError(f"Could not extract any queries from LLM output: {raw[:200]!r}")

        logger.info(
            "multi_queries_generated",
            original=question,
            sub_queries=queries,
            count=len(queries),
        )
        return queries[:n]

    except Exception as exc:
        logger.warning(
            "multi_query_generation_failed",
            error=str(exc),
            fallback="original_question",
        )
        return [question]
