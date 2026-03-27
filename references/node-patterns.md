# Node Patterns — Паттерны узлов Dify

## Золотое правило

```
LLM → Code Parser → Variable Assigner → [следующий узел]
```

**НИКОГДА:** `LLM → Answer` (сырой JSON в ответе!)
**ВСЕГДА:** парсить → сохранить в переменные → использовать в шаблоне

## Типы узлов

### START Node
- Входные переменные пользователя
- `{{#start.variable_name#}}` в промптах

### LLM Node
- System prompt (8 секций)
- Model: gemini-2.5-flash-lite (по умолчанию)
- Temperature по задаче (0.3-0.6)
- Output: JSON string

### Code Parser Node
- Python с defensive parsing
- Input: `llm_output` от предыдущего LLM
- Output: parsed dict
- **Обязательно:** try/except + defaults

### Variable Assigner Node
- **Version: '2'** (критично!)
- Сохраняет parsed данные в conversation variables
- `variable_selector: [conversation, var_name]`
- `value_selector: [code_node_id, output_field]`

### If-Else Node
- Условная маршрутизация
- Для итеративных процессов: `variable_selector: [sys, dialogue_count]`
- Для маршрутизации по данным: `variable_selector: [conversation, user_level]`

**IF-ELSE каскад (3+ вариантов):**
Dify поддерживает только TRUE/FALSE. Для 3+ маршрутов — каскад:
```
IF_EMPTY (var='') → ask_user
└─ FALSE → IF_SPEC (var='специалист') → KB_Specialist
            └─ FALSE → IF_TOP (var='топ_менеджмент') → KB_Top
                        └─ FALSE → KB_Middle (default)
```

```yaml
# Формат условия:
conditions:
- comparison_operator: is     # is, is not, contains, starts with, ends with, is empty, is not empty
  value: 'специалист'
  variable_selector:
  - conversation
  - user_level
logical_operator: and

# Edges: sourceHandle = 'true' или 'false' (строки!)
- source: if_specialist
  sourceHandle: 'true'
  target: kr_specialist
- source: if_specialist
  sourceHandle: 'false'
  target: if_top
```

**Правило:** Самый частый случай делать default (последний ELSE), редкие — проверять первыми.

### Answer Node
- Markdown шаблон с Mustache
- Single-line string с `\n` (в YAML)
- Scalar syntax для массивов

### Question Classifier Node
- Маршрутизация по намерениям пользователя
- Каждый class имеет id и name (описание)
- sourceHandle в edge = class id
- **Формат в DSL:**

```yaml
- id: question_classifier
  data:
    type: question-classifier
    title: QUESTION CLASSIFIER
    query_variable_selector:
    - sys
    - query
    model:
      completion_params:
        temperature: 0.3
      mode: chat
      name: gemini-2.5-flash-lite
      provider: langgenius/gemini/google
    classes:
    - id: greeting
      name: "Приветствие, первое обращение"
    - id: info_share
      name: "Пользователь сообщает свою роль, должность"
    - id: out_of_scope
      name: "Вопросы не по теме"
    instruction: |
      Определи намерение пользователя...
      Контекст: {{#conversation.var1#}}
    memory:
      window:
        enabled: true
        size: 10
```

**Edge от классификатора:**
```yaml
- source: question_classifier
  sourceHandle: greeting       # = class id!
  target: greeting_llm
```

### Knowledge Retrieval Node
- RAG из базы знаний
- `retrieval_mode: multiple`
- `top_k: 5-10`, `score_threshold: 0.3`
- Подробнее: [knowledge-base-workflow.md](knowledge-base-workflow.md)

**Multi-KB маршрутизация:**
При нескольких KB по категориям — отдельная KR нода для каждой KB + IF-ELSE каскад:
```
IF_SPEC → kr_specialist (KB_Specialist) → llm_spec → answer
IF_TOP  → kr_top (KB_Top)               → llm_top  → answer
ELSE    → kr_mid (KB_Middle)             → llm_mid  → answer
```

### Note Node (документация на канвасе)
- Тип: `custom-note`
- Цвета (theme): `yellow`, `green`, `blue`, `pink`, `purple`
- Не влияет на workflow, только для разработчика
- Размещать рядом с группами нод, которые описывает
- См. [yaml-dsl-rules.md](yaml-dsl-rules.md) для формата DSL

## Conversation Variables — группировка

```yaml
conversation_variables:
  # Группа 1: Входные данные
  - id: project_name
    value_type: string

  # Группа 2: Промежуточные (от LLM)
  - id: analysis_result
    value_type: string
  - id: score
    value_type: number

  # Группа 3: Массивы
  - id: recommendations
    value_type: array[string]

  # Группа 4: Системные
  - id: iteration_count
    value_type: number
```
