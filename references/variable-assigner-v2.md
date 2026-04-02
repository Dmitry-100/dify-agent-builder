# Variable Assigner — Формат для Dify 1.13.x

## Зачем нужен

Assigner сохраняет output Code Parser'а в conversation variables.
Без этого данные теряются между узлами.

## ⚠️ КРИТИЧНО: Dify 1.13.x vs старые версии

| Аспект | Dify ≤1.12 | Dify 1.13.x+ |
|--------|-----------|-------------|
| Тип ноды | `variable-assigner` | **`assigner`** |
| Формат данных | `variables` с `variable_selector/value_selector` | **`items`** с `operation/input_type` |
| Conv var ID | Строковое имя | **UUID** |

## Формат Dify 1.13.x (текущий, рекомендуемый)

```yaml
- id: save_classification
  type: custom
  data:
    type: assigner          # НЕ variable-assigner!
    title: Save Classification
    version: '2'            # Строка, не число!
    items:
    - variable_selector:
      - conversation
      - incident_category
      value:
      - code_parser_node_id
      - incident_category
      input_type: variable
      operation: over-write
      write_mode: over-write
    - variable_selector:
      - conversation
      - risk_level
      value:
      - code_parser_node_id
      - risk_level
      input_type: variable
      operation: over-write
      write_mode: over-write
```

## Edge type

В edges используйте `assigner` (не `variable-assigner`):
```yaml
- source: code_node
  sourceHandle: source
  target: assigner_node
  data:
    sourceType: code
    targetType: assigner    # НЕ variable-assigner!
```

## Формат Dify ≤1.12 (устаревший)

```yaml
- id: assigner_xyz
  type: custom
  data:
    type: variable-assigner
    version: '2'
    output_type: string
    variables:
    - variable_selector:
      - conversation
      - target_variable_name
      value_selector:
      - code_parser_node_id
      - output_field_name
```

## Частые ошибки

| Ошибка | Результат |
|--------|-----------|
| Тип `variable-assigner` в Dify 1.13.x | Frontend crash `e.slice is not a function` |
| Нет `version: '2'` | Frontend crash при импорте |
| `version: 2` (число) | Может не распознаться |
| Неправильный `value` selector | Пустые переменные |
| Строка → array[string] через over-write | `Invalid input value` → использовать строковый тип |
| **KB variable как string** | "Invalid input value []" — KR возвращает array! |
| Conv var ID = строка (не UUID) | `invalid input syntax for type uuid` при запуске |

## КРИТИЧНО: Conversation Variable ID

**Dify 1.13.x требует UUID для conversation variable `id`!**

```python
import uuid
# Генерация детерминистического UUID из имени
var_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f'agent-name.{var_name}'))
```

```yaml
conversation_variables:
- id: 'a5ac6ca4-a47f-5ff6-b2d5-8c565acbf0e1'  # UUID!
  name: incident_date                            # Строковое имя
  value_type: string
  value: ''
```

## КРИТИЧНО: START variables в Chatflow

**В chatflow (advanced-chat) START input variables НЕ доступны через `{{#start.xxx#}}`!**

Решение: добавить Assigner-ноду после START, которая копирует input → conversation:

```yaml
# Нода Save Inputs
type: assigner
items:
- variable_selector: [conversation, incident_description]
  value: [START_NODE_ID, incident_description]
  input_type: variable
  operation: over-write
  write_mode: over-write
```

Затем в промптах использовать `{{#conversation.incident_description#}}` вместо `{{#start.incident_description#}}`.

## КРИТИЧНО: Массивы и Gemini plugin

**Gemini plugin крашится на пустых массивах `[]` в Mustache-шаблонах!**

Ошибка: `'NoneType' object is not iterable`

Решение: переменные, которые могут быть пустыми (hypotheses, why_chain), делать строками:
```python
# В парсере: join массив в строку
hypotheses_str = "\n".join(f"- {h}" for h in hyp_list) if hyp_list else "Нет данных"
```

## Правило именования

```
Code Parser output field name == Assigner value[-1]
                              == Conversation variable name
```

Имена должны совпадать на всех трёх уровнях. `id` — UUID, но `name` — строковое имя.
