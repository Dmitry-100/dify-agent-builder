# Пример архитектуры: PDP-Agent v1.4

Реальный production chatflow-агент для составления индивидуальных планов развития (ИПР) сотрудников.

## Характеристики

- **Платформа:** Dify DSL 0.5.0, advanced-chat mode
- **LLM:** Gemini 2.5 Flash (основные) + Gemini 2.5 Flash Lite (классификатор, info extractor)
- **Узлов:** 41 функциональных + 5 Notes = 46
- **Переменных:** 6 conversation variables
- **Knowledge Bases:** 4 (3 по уровням + 1 модель компетенций)
- **Question Classifier:** 9 классов

## Граф выполнения (упрощённый)

```
START
  |
QUESTION CLASSIFIER (9 классов, Gemini Flash Lite)
  |
  ├─[greeting]──────→ GREETING LLM → answer_greeting
  ├─[info_share]────→ INFO EXTRACTOR LLM → Parser → Assigner → answer_info
  ├─[course_query]──→ IF-ELSE каскад по user_level:
  |                    ├─ empty → ASK LEVEL LLM → answer_ask
  |                    ├─ специалист → KR(KB_Spec) → COURSE LIST LLM → answer_courses
  |                    ├─ топ_менеджмент → KR(KB_Top) → COURSE LIST LLM → answer_courses
  |                    └─ else → KR(KB_Mid) → COURSE LIST LLM → answer_courses
  ├─[plan_request]──→ KR(KB2_компетенции) → IF-ELSE каскад:
  |                    ├─ empty → ASK LEVEL LLM → answer_ask
  |                    ├─ специалист → KR(KB_Spec) → IDP GEN LLM → answer_idp
  |                    ├─ топ_менеджмент → KR(KB_Top) → IDP GEN LLM → answer_idp
  |                    └─ else → KR(KB_Mid) → IDP GEN LLM → answer_idp
  ├─[competency_question]→ KR(KB2) → COMPETENCY LLM → answer_comp
  ├─[methodology]───→ METHODOLOGY LLM → answer_method
  ├─[file_upload]───→ ... → IF-ELSE каскад → answer_file
  ├─[clarification]─→ CLARIFICATION LLM → answer_clarify
  └─[out_of_scope]──→ OUT OF SCOPE LLM → answer_oos
```

## Conversation Variables (6 шт.)

| Переменная | Тип | Назначение |
|-----------|-----|-----------|
| `user_name` | string | Имя сотрудника |
| `user_position` | string | Должность |
| `user_level` | string | Уровень управления (специалист/линейный/средний/топ) |
| `development_goal` | string | Цель развития |
| `development_competency` | string | Компетенция для развития |
| `user_context` | string | Накопленный контекст диалога |

## Knowledge Bases (4 шт.)

| KB | Содержимое | Записей |
|----|-----------|---------|
| KB_Specialist | Курсы + книги для специалистов + все_уровни | ~148 |
| KB_Middle | Курсы + книги для линейного и среднего менеджмента + все_уровни | ~356 |
| KB_Top | Курсы + книги для топ-менеджмента + все_уровни | ~172 |
| KB2_Competencies | Модель компетенций (определения, индикаторы) | ~40 |

## Ключевые паттерны

### 1. Question Classifier (9 классов)
- Gemini 2.5 Flash Lite (быстрый, дешёвый)
- Temperature 0.3 (точность классификации)
- Instruction содержит контекст из conversation variables
- Каждый class → отдельная ветка workflow

### 2. IF-ELSE каскад для multi-KB
- 3 уровня вложенности: empty → специалист → топ → default(mid)
- Повторяется в 2 ветках (course_query и plan_request)
- 6 IF-ELSE нод всего

### 3. INFO EXTRACTOR → Variable Assigner
- LLM извлекает структурированные данные из свободного текста
- Code Parser парсит JSON
- Variable Assigner сохраняет в conversation variables
- Следующий запрос классификатора видит обновлённые переменные

### 4. Answer конкатенация
- Одна Answer нода на несколько условных LLM
- `{{#llm_spec.text#}}{{#llm_mid.text#}}{{#llm_top.text#}}`
- Неисполненные LLM → пустая строка

### 5. Thinking mode protection
- Gemini 2.5 Flash включает `<think>...</think>` блоки
- Code Parser: `re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)`
- Без этого — JSON parsing fail

## Отличия от PreMortem

| Аспект | PreMortem | PDP-Agent |
|--------|-----------|-----------|
| Тип | Итеративный (циклы) | Мультиветочный (9 классов) |
| RAG | 1 KB, опционально | 4 KB, обязательно |
| Переменных | 24 | 6 |
| IF-ELSE | По severity/count | По user_level (каскад) |
| LLM нод | 6 | 15+ |
| Основной паттерн | LLM→Parser→Assigner→IF | QC→IF-ELSE→KR→LLM→Answer |
