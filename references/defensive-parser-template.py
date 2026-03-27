"""
Defensive Parser Template for Dify Code Nodes.

COPY THIS TEMPLATE and adapt for your agent.
Replace DEFAULT_VALUES and field extraction logic.

Pattern: Clean → Parse → Validate → Return (or Defaults)
"""

import json
import re
from typing import Dict, Any, Union


def _strip_thinking(s: str) -> str:
    """Remove <think>...</think> blocks from models with thinking mode (e.g. Gemini 2.5 Flash).

    CRITICAL: Without this, JSON parsing will fail on models that include reasoning traces.
    """
    return re.sub(r'<think>.*?</think>', '', s, flags=re.DOTALL).strip()


def _strip_code_fences(s: str) -> str:
    """Remove markdown ```json...``` wrappers from LLM output."""
    s = s.strip()
    if s.startswith('```'):
        lines = s.split('\n')
        if len(lines) > 2:
            return '\n'.join(lines[1:-1])
    return s


def _normalize_quotes(s: str) -> str:
    """Replace smart quotes with standard quotes."""
    s = s.replace('\u201c', '"').replace('\u201d', '"')  # " "
    s = s.replace('\u2018', "'").replace('\u2019', "'")  # ' '
    return s


def _clamp(value: Any, min_val: int, max_val: int, default: int) -> int:
    """Safely clamp a value to a range."""
    try:
        return max(min_val, min(max_val, int(value)))
    except (ValueError, TypeError):
        return default


def _safe_string(data: dict, key: str, default: str = "") -> str:
    """Safely extract a string field."""
    val = data.get(key, default)
    return str(val).strip() if val else default


def _safe_array(data: dict, key: str) -> list:
    """Safely extract an array field."""
    val = data.get(key, [])
    if isinstance(val, list):
        return [str(item).strip() for item in val if item]
    return []


# ============================================================
# ADAPT BELOW: Change DEFAULT_VALUES and field extraction
# ============================================================

DEFAULT_VALUES = {
    "result": "Ошибка парсинга LLM ответа",
    "score": 0,
    "items": [],
    "justification": "Недостаточно данных (ошибка парсинга)"
}


def main(llm_output: Union[str, Dict]) -> Dict[str, Any]:
    """
    Parse JSON from LLM node with defensive parsing.

    Args:
        llm_output: JSON string or dict from LLM

    Returns:
        Dict with parsed data or default values
    """
    # 1. Handle dict input (already parsed)
    if isinstance(llm_output, dict):
        data = llm_output
    elif not llm_output or not str(llm_output).strip():
        return DEFAULT_VALUES.copy()
    else:
        # 2. Clean: remove thinking, fences, normalize quotes
        cleaned = _strip_thinking(str(llm_output))
        cleaned = _normalize_quotes(_strip_code_fences(cleaned))

        # 3. Parse JSON
        try:
            data = json.loads(cleaned)
        except (json.JSONDecodeError, ValueError) as e:
            print(f"JSON parsing failed: {e}")
            return DEFAULT_VALUES.copy()

    # 4. Extract and validate fields
    # ADAPT: Change field names and validation for your agent
    result = {
        "result": _safe_string(data, "result", DEFAULT_VALUES["result"]),
        "score": _clamp(data.get("score", 0), 0, 100, 0),
        "items": _safe_array(data, "items"),
        "justification": _safe_string(data, "justification"),
    }

    return result
