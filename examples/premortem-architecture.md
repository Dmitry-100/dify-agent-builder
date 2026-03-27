# Пример архитектуры: PreMortem.Risk.Agent v3.0

Реальный production агент для Pre-mortem анализа рисков проектов.

## Характеристики

- **Платформа:** Dify DSL 0.5.0, advanced-chat mode
- **LLM:** Gemini 2.5 Flash Lite + Gemini 2.0 Flash Exp
- **Узлов:** 22 функциональных
- **Переменных:** 24 conversation variables

## Граф выполнения

```
START (input: Project_Name, Project_Goals, Project_Scope)
  ↓
IF-ELSE: FIRST ITERATION CHECK (dialogue_count == 1?)
  ├─[TRUE]→ PRE-MORTEM SCENARIO GENERATOR (LLM, temp 0.6)
  │          → SCENARIO Parser (Code)
  │          → Save Scenario (Assigner)
  │          → RISK ASSESSOR (LLM, temp 0.3)
  └─[FALSE]→ RISK ASSESSOR (LLM) — на последующих итерациях
  ↓
RISK Parser (Code, 14 полей)
  → Save Risk (Assigner, 8 переменных)
  ↓
IF-ELSE: SHOULD CONTINUE? (severity >= 75 AND count < 5?)
  ├─[TRUE]→ 5 WHY RISK ANALYSIS (LLM, temp 0.4)
  │          → DEEPENING Parser (Code)
  │          → Save Deepening (Assigner)
  │          → ANSWER: RISK DEEPENING (пауза, user input)
  │          → [USER INPUT] → возврат к RISK ASSESSOR (loop)
  └─[FALSE]→ Knowledge Retrieval (RAG)
  ↓
SIMILAR RISKS SYNTHESIS (LLM + RAG context)
  → RAG Parser (Code)
  → Save RAG (Assigner, 5 переменных)
  ↓
MITIGATION PLANNING (LLM, temp 0.5)
  → MITIGATION Parser (Code)
  → Save Mitigation (Assigner, 5 переменных)
  ↓
SUMMARY (LLM, temp 0.4)
  ↓
ANSWER: FINAL REPORT → END
```

## Conversation Variables (24 шт.)

| Группа | Кол-во | Типы | Примеры |
|--------|--------|------|---------|
| Описание проекта | 3 | string | project_name, project_goals, project_scope |
| Pre-mortem сценарий | 3 | 2 string + 1 array | failure_scenario, failure_timing, key_failure_points |
| Оценка рисков | 8 | string + number | primary_risk, risk_severity, probability_score... |
| Углубление | 2 | string | why_question, hypotheses |
| RAG | 5 | 4 array + 1 number | rag_similar_risks, rag_count... |
| Mitigation | 5 | 4 array + 1 string | preventive_actions, estimated_effort... |

## Золотое правило (видно в графе)

```
LLM → Code Parser → Variable Assigner → [следующий этап]
```

Каждый LLM-узел ВСЕГДА сопровождается парсером и ассайнером.

## Ключевые решения

1. **Temperature по задаче:**
   - 0.3: Оценка рисков (точность)
   - 0.4: Вопросы "Почему" + Summary
   - 0.5: Mitigation Planning
   - 0.6: Генерация сценария (креативность)

2. **Итеративный процесс:**
   - If-Else на `dialogue_count` для первой/последующих итераций
   - If-Else на `severity >= 75` для решения о углублении
   - Максимум 5 итераций (защита от бесконечного цикла)

3. **RAG интеграция:**
   - Knowledge Retrieval → LLM Synthesis (не напрямую в Answer)
   - `retrieval_mode: multiple`, `top_k: 5`, `score_threshold: 0.3`
