# Пример: IF-ELSE каскад для multi-KB маршрутизации

Из PDP-Agent v1.4 — маршрутизация по уровню сотрудника к 3 разным Knowledge Bases.

## Проблема

Dify IF-ELSE поддерживает только **бинарные** условия (TRUE/FALSE).
Нужно маршрутизировать по 4 вариантам:
- `user_level = ''` → спросить уровень
- `user_level = 'специалист'` → KB_Specialist
- `user_level = 'топ_менеджмент'` → KB_Top
- Все остальные → KB_Middle (default)

## Решение: каскад IF-ELSE

```
IF_EMPTY_COURSES (user_level = '')
  ├─ TRUE  → ask_level_llm → answer_ask_level
  └─ FALSE → IF_SPEC_COURSES (user_level = 'специалист')
       ├─ TRUE  → kr_spec (KB_Specialist) → llm_spec → answer_courses
       └─ FALSE → IF_TOP_COURSES (user_level = 'топ_менеджмент')
            ├─ TRUE  → kr_top (KB_Top) → llm_top → answer_courses
            └─ FALSE → kr_mid (KB_Middle) → llm_mid → answer_courses
```

## DSL формат нод

### IF-ELSE нода: проверка пустого значения

```yaml
- id: if_empty_courses
  type: if-else
  data:
    title: IF_EMPTY_COURSES
    desc: Проверяем, задан ли уровень
    conditions:
    - comparison_operator: is
      value: ''
      variable_selector:
      - conversation
      - user_level
    logical_operator: and
  height: 126
  position:
    x: 1200
    y: 400
```

### IF-ELSE нода: проверка конкретного значения

```yaml
- id: if_spec_courses
  type: if-else
  data:
    title: IF_SPEC_COURSES
    desc: Специалист?
    conditions:
    - comparison_operator: is
      value: 'специалист'
      variable_selector:
      - conversation
      - user_level
    logical_operator: and
  height: 126
  position:
    x: 1500
    y: 500
```

### IF-ELSE нода: последняя проверка

```yaml
- id: if_top_courses
  type: if-else
  data:
    title: IF_TOP_COURSES
    desc: Топ-менеджмент?
    conditions:
    - comparison_operator: is
      value: 'топ_менеджмент'
      variable_selector:
      - conversation
      - user_level
    logical_operator: and
  height: 126
  position:
    x: 1800
    y: 600
```

## Edges (связи)

```yaml
edges:
  # От Question Classifier к первому IF-ELSE
  - source: question_classifier
    sourceHandle: course_query
    target: if_empty_courses

  # IF_EMPTY: TRUE → спросить, FALSE → следующая проверка
  - source: if_empty_courses
    sourceHandle: 'true'
    target: ask_level_llm
  - source: if_empty_courses
    sourceHandle: 'false'
    target: if_spec_courses

  # IF_SPEC: TRUE → KB_Specialist, FALSE → следующая проверка
  - source: if_spec_courses
    sourceHandle: 'true'
    target: kr_spec_courses
  - source: if_spec_courses
    sourceHandle: 'false'
    target: if_top_courses

  # IF_TOP: TRUE → KB_Top, FALSE → KB_Middle (default)
  - source: if_top_courses
    sourceHandle: 'true'
    target: kr_top_courses
  - source: if_top_courses
    sourceHandle: 'false'
    target: kr_mid_courses

  # KR → LLM → Answer
  - source: kr_spec_courses
    sourceHandle: source
    target: course_list_spec_llm
  - source: kr_mid_courses
    sourceHandle: source
    target: course_list_mid_llm
  - source: kr_top_courses
    sourceHandle: source
    target: course_list_top_llm

  # Все LLM → одна Answer
  - source: course_list_spec_llm
    sourceHandle: source
    target: answer_courses
  - source: course_list_mid_llm
    sourceHandle: source
    target: answer_courses
  - source: course_list_top_llm
    sourceHandle: source
    target: answer_courses
```

## Ключевые правила

1. **sourceHandle = `'true'` / `'false'`** — строки, не boolean!
2. **Порядок проверок:** сначала edge-cases (пустое значение), потом специфичные, последний — default
3. **Default = последний ELSE:** самый частый случай делать default, чтобы не добавлять лишний IF-ELSE
4. **Повторение паттерна:** один каскад для `course_query`, аналогичный для `plan_request` — 6 IF-ELSE нод всего
5. **Позиционирование:** каждый следующий IF-ELSE сдвигать вправо и вниз (x+300, y+100)

## Альтернативы

| Подход | Плюсы | Минусы |
|--------|-------|--------|
| IF-ELSE каскад | Чистый, предсказуемый | Много нод при 4+ вариантов |
| Question Classifier | Меньше нод | Менее точный для точных значений |
| Code + маршрутизация | Гибкий | Сложнее в DSL, не нативный |

**Рекомендация:** IF-ELSE каскад для точных значений (is/is not), Question Classifier для NLP-классификации.
