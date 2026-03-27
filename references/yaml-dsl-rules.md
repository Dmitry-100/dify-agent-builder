# YAML DSL Rules — Генерация Dify Workflow

## Критические правила

### 1. yaml.dump() — осторожно, но работает (обновлено)

```python
# ⚠️ yaml.dump() МОЖЕТ работать для Dify v0.5.0+, но требует внимания:
# - Промпты должны быть строками с \n (не блочными литералами |)
# - Спецсимволы в значениях должны быть в кавычках
# - model config: completion_params.temperature ВНУТРИ model, не рядом

# ✅ Безопасный подход: yaml.dump() с post-validation
import yaml
output = yaml.dump(workflow_data, default_flow_style=False, allow_unicode=True)
# Проверить: импорт → publish → тест одной ветки

# ✅ Альтернатива: ручная генерация через string concatenation
# Более предсказуемый результат, но больше кода
```

### 2. Предпочтительные подходы

```
✅ Читать существующий рабочий YAML → модифицировать string replacement
✅ yaml.dump() с ручной валидацией формата промптов
✅ Строить YAML вручную через string concatenation (надёжнее)
```

### 3. НЕ использовать Variable Aggregator

```
❌ Variable Aggregator — баг в Dify v0.5.0, crash frontend
✅ Использовать прямой доступ к conversation variables в промптах
```

### 4. Answer Node: single-line string

```yaml
# ✅ ПРАВИЛЬНО
answer: '## Отчёт\n\n{{#conversation.var#}}\n\nКонец.'

# ❌ НЕПРАВИЛЬНО — backslash continuation
answer: '## Отчёт\n\n' \
  '{{#conversation.var#}}'
```

### 5. Variable Assigner: version '2'

```yaml
data:
  version: '2'  # Строка, не число!
```

## Минимальный рабочий YAML

```yaml
app:
  mode: advanced-chat
  name: My Agent

conversation_variables: []

graph:
  nodes:
  - id: '1'
    type: start
  - id: '2'
    type: answer
    data:
      answer: 'Hello!'
  - id: '3'
    type: end
  edges:
  - source: '1'
    target: '2'
  - source: '2'
    target: '3'
```

## Incremental Testing (обязательно!)

```
STEP 1: Minimal (START → ANSWER → END) → импорт → тест
STEP 2: + Conversation Variables → импорт → тест
STEP 3: + LLM + Code Parser → импорт → тест
STEP 4: + Variable Assigner → импорт → тест
STEP 5: + следующий блок → импорт → тест
```

**На каждом шаге:**
- Импортировать в Dify
- Если провалилось → откатить, изолировать проблему
- Если успешно → продолжить

## Структура LLM Node в YAML

```yaml
- id: llm_node_id
  type: llm
  data:
    model:
      provider: google
      name: gemini-2.5-flash-lite
      mode: chat
    completion_params:
      temperature: 0.3
    prompt_template:
    - role: system
      text: |
        Полный промпт здесь...
        Переменные: {{#conversation.var#}}
    memory:
      role_prefix:
        assistant: "model"
        user: "user"
      window:
        enabled: true
        size: 10
```

## Структура Code Node в YAML

```yaml
- id: code_node_id
  type: code
  data:
    code_language: python3
    code: |
      import json
      def main(llm_output):
          # defensive parsing...
          return {"field": "value"}
    outputs:
      field:
        type: string
    variables:
    - variable: llm_output
      value_selector:
      - llm_node_id
      - text
```

## Структура model config (КРИТИЧНО!)

```yaml
# ✅ ПРАВИЛЬНО: temperature ВНУТРИ completion_params, всё ВНУТРИ model
model:
  completion_params:
    temperature: 0.4       # Внутри completion_params!
  mode: chat
  name: gemini-2.5-flash-lite
  provider: langgenius/gemini/google

# ❌ НЕПРАВИЛЬНО: temperature на одном уровне с completion_params
model:
  completion_params: {}    # Пустой dict → Dify ошибка "Input should be valid dictionary"
  temperature: 0.4         # Это сиблинг, не child
  mode: chat
```

## Провайдер модели — формат

```yaml
# Формат для self-hosted Dify с Gemini:
provider: langgenius/gemini/google
name: gemini-2.5-flash          # или gemini-2.5-flash-lite
mode: chat

# Проверить доступные модели:
# GET /console/api/workspaces/current/models/model-types/llm
```

## Частые ошибки импорта

| Симптом | Причина | Решение |
|---------|---------|---------|
| "Invalid YAML" | Спецсимволы без кавычек | Кавычить значения с `:`, `#`, `{` |
| Frontend crash "provider null" | model config = None | Проверить indentation model/completion_params |
| "completion_params should be dict" | temperature не внутри completion_params | Nested indentation |
| Frontend crash | Variable Aggregator | Удалить, использовать прямой доступ |
| Пустые edges | Нет связей между узлами | Проверить edges секцию |
| Массивы = код | Loop syntax в Answer | Скалярный syntax `{{#var#}}` |
| "Workflow not published" | Не вызван publish | POST .../workflows/publish |

## IF-ELSE каскад (3+ маршрутов)

Dify IF-ELSE поддерживает только бинарные условия (TRUE/FALSE). Для 3+ вариантов — каскад:

```yaml
# IF-ELSE каскад: 3 KB по уровню сотрудника
- id: if_empty
  type: if-else
  data:
    title: IF_EMPTY
    conditions:
    - comparison_operator: is   # оператор: is, is not, contains, etc.
      value: ''                 # пустая строка = не задан
      variable_selector:
      - conversation
      - user_level
    logical_operator: and

# Edge: TRUE → спросить уровень, FALSE → следующий IF-ELSE
- source: if_empty
  sourceHandle: 'true'          # строка 'true'/'false'!
  target: ask_level_llm
- source: if_empty
  sourceHandle: 'false'
  target: if_specialist
```

**Операторы сравнения IF-ELSE:**
| Оператор | Описание |
|----------|----------|
| `is` | Точное совпадение |
| `is not` | Не совпадает |
| `contains` | Содержит подстроку |
| `starts with` | Начинается с |
| `ends with` | Заканчивается на |
| `is empty` | Пустое значение |
| `is not empty` | Непустое значение |

## Answer Node: конкатенация из нескольких веток

Когда несколько LLM нод выполняются условно (только одна из веток), используй конкатенацию в Answer:

```yaml
# Только один LLM из 3 выполнится, остальные дадут пустую строку
answer: '{{#course_list_spec_llm.text#}}{{#course_list_mid_llm.text#}}{{#course_list_top_llm.text#}}'
```

**Важно:** Неисполненные ноды возвращают пустую строку — конкатенация безопасна.

## Notes (документация на канвасе)

```yaml
- id: note_routing
  type: custom-note
  data:
    type: note
    title: ''
    desc: ''
    author: ''
    theme: yellow          # yellow, green, blue, pink, purple
    text: 'IF-ELSE каскад:\nuser_level='' → спросить\nспециалист → KB_Spec\nтоп → KB_Top\nиначе → KB_Mid'
    showAuthor: false
  height: 340
  width: 340
  position:
    x: 800
    y: 200
```

**Цвета Notes:** `yellow` (логика), `green` (ветки), `blue` (RAG/KB), `pink` (предупреждения), `purple` (общее)

## Suggested Questions (стартовые подсказки)

```yaml
app:
  chat_prompt_config:
    suggested_questions:
    - Расскажи, что ты умеешь?
    - Что такое методология 70-20-10?
    - Помоги составить план развития
  suggested_questions_after_answer:
    enabled: false
```

**Совет:** Избегать ролевых подсказок (вроде «Я руководитель IT-отдела»), предпочитать универсальные.

## Console API Pipeline (обязательно!)

```
Импорт DSL → Publish Workflow → Создать API-key → Тест
```

**Без publish workflow не работает через API!**
См. [dify-console-api.md](dify-console-api.md) для полного справочника.
