"""
RISK VAR Parser — Реальный пример из PreMortem.Risk.Agent v3.0.

Парсит output от RISK ASSESSOR LLM: 14 полей с оценками рисков.
КРИТИЧНО: Вычисляет risk_severity с ИНВЕРСИЕЙ detectability.

Паттерны для изучения:
1. Defensive parsing (try/except + defaults)
2. _clamp_score() для валидации диапазона
3. Инверсия detectability в формуле severity
4. _get_default_values() — средние значения при ошибке
5. Тест-кейсы в __main__
"""

import json
from typing import Dict, Any, Union


def main(risk_assessment_json: Union[str, Dict]) -> Dict[str, Any]:
    """
    Parse risk assessment JSON from LLM output.

    Returns: Dict with 14 fields (scores, justifications, severity).
    """
    # 1. Handle dict input (already parsed)
    if isinstance(risk_assessment_json, dict):
        data = risk_assessment_json
    elif not risk_assessment_json or not str(risk_assessment_json).strip():
        return _get_default_values()
    else:
        # 2. Clean and parse JSON
        cleaned = _normalize_quotes(
            _strip_code_fences(str(risk_assessment_json))
        )
        try:
            data = json.loads(cleaned)
        except (json.JSONDecodeError, ValueError) as e:
            print(f"JSON parsing error: {e}")
            return _get_default_values()

    # 3. Extract and validate scores (0-20 range)
    probability_score = _clamp_score(data.get("probability_score", 10))
    impact_score = _clamp_score(data.get("impact_score", 10))
    detectability_score = _clamp_score(data.get("detectability_score", 10))
    controllability_score = _clamp_score(data.get("controllability_score", 10))
    clarity_score = _clamp_score(data.get("clarity_score", 10))

    # 4. Calculate risk_severity with detectability INVERSION
    # Formula: probability + impact + (20 - detectability) + controllability + clarity
    # Low detectability (0-5) = DANGEROUS → (20-5=15) high severity
    # High detectability (15-20) = SAFE → (20-20=0) low severity
    risk_severity = (
        probability_score
        + impact_score
        + (20 - detectability_score)  # INVERSION!
        + controllability_score
        + clarity_score
    )
    risk_severity = max(0, min(100, risk_severity))

    # 5. Determine criticality
    risk_is_critical = "Да" if risk_severity >= 75 else "Нет"

    return {
        "primary_risk": str(data.get("primary_risk", "")).strip(),
        "risk_category": str(data.get("risk_category", "Неопределенный")).strip(),
        "probability_score": probability_score,
        "probability_justification": str(data.get("probability_justification", "")).strip(),
        "impact_score": impact_score,
        "impact_justification": str(data.get("impact_justification", "")).strip(),
        "detectability_score": detectability_score,
        "detectability_justification": str(data.get("detectability_justification", "")).strip(),
        "controllability_score": controllability_score,
        "controllability_justification": str(data.get("controllability_justification", "")).strip(),
        "clarity_score": clarity_score,
        "clarity_justification": str(data.get("clarity_justification", "")).strip(),
        "risk_severity": risk_severity,
        "risk_is_critical": risk_is_critical,
    }


def _clamp_score(value: Any) -> int:
    """Clamp score to 0-20 range."""
    try:
        score = int(value)
    except (ValueError, TypeError):
        score = 10  # Default middle value
    return max(0, min(20, score))


def _strip_code_fences(s: str) -> str:
    """Remove markdown ```json...``` wrappers."""
    s = s.strip()
    if s.startswith("```"):
        lines = s.split("\n")
        if len(lines) > 2:
            return "\n".join(lines[1:-1])
    return s


def _normalize_quotes(s: str) -> str:
    """Replace smart quotes with standard quotes."""
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2018", "'").replace("\u2019", "'")
    return s


def _get_default_values() -> Dict[str, Any]:
    """Return safe defaults when parsing fails (middle values)."""
    return {
        "primary_risk": "Неопределенный риск (ошибка парсинга LLM ответа)",
        "risk_category": "Неопределенный",
        "probability_score": 10,
        "probability_justification": "Недостаточно данных (ошибка парсинга)",
        "impact_score": 10,
        "impact_justification": "Недостаточно данных (ошибка парсинга)",
        "detectability_score": 10,
        "detectability_justification": "Недостаточно данных (ошибка парсинга)",
        "controllability_score": 10,
        "controllability_justification": "Недостаточно данных (ошибка парсинга)",
        "clarity_score": 10,
        "clarity_justification": "Недостаточно данных (ошибка парсинга)",
        "risk_severity": 50,  # 10+10+(20-10)+10+10 = 50
        "risk_is_critical": "Нет",
    }


# Test cases
if __name__ == "__main__":
    # Test 1: Valid JSON → severity 81 (critical)
    test_1 = '{"primary_risk":"Test","risk_category":"Технический","probability_score":18,"impact_score":17,"detectability_score":7,"controllability_score":14,"clarity_score":19}'
    r1 = main(test_1)
    print(f"Test 1: severity={r1['risk_severity']} (expected 81), critical={r1['risk_is_critical']}")

    # Test 2: With code fences → severity 78
    test_2 = '```json\n{"probability_score":17,"impact_score":20,"detectability_score":9,"controllability_score":11,"clarity_score":19}\n```'
    r2 = main(test_2)
    print(f"Test 2: severity={r2['risk_severity']} (expected 78)")

    # Test 3: Invalid → defaults, severity 50
    r3 = main("invalid json")
    print(f"Test 3: severity={r3['risk_severity']} (expected 50)")
