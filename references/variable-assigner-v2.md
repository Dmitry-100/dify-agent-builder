# Variable Assigner v2 — Критический формат

## Зачем нужен

Variable Assigner сохраняет output Code Parser'а в conversation variables.
Без этого данные теряются между узлами.

## Формат v2 (обязательный)

```yaml
- id: assigner_xyz
  type: variable-assigner
  data:
    version: '2'  # КРИТИЧНО! Без этого — crash
    title: Save Risk Assessment
    output_type: string  # или number, array[string], object
    variables:
    - variable_selector:
      - conversation
      - target_variable_name
      value_selector:
      - code_parser_node_id
      - output_field_name
```

## Типы output_type

| Тип | Пример |
|-----|--------|
| `string` | `primary_risk`, `failure_scenario` |
| `number` | `risk_severity`, `probability_score` |
| `array[string]` | `key_failure_points`, `preventive_actions` |
| `object` | Сложные структуры (редко) |

## Пример: несколько переменных в одном Assigner

```yaml
- id: save_risk_vars
  type: variable-assigner
  data:
    version: '2'
    title: Save Risk Variables
    output_type: string
    variables:
    - variable_selector:
      - conversation
      - primary_risk
      value_selector:
      - risk_parser_node
      - primary_risk
    - variable_selector:
      - conversation
      - risk_category
      value_selector:
      - risk_parser_node
      - risk_category
    - variable_selector:
      - conversation
      - risk_severity
      value_selector:
      - risk_parser_node
      - risk_severity
```

## Частые ошибки

| Ошибка | Результат |
|--------|-----------|
| Нет `version: '2'` | Frontend crash при импорте |
| `version: 2` (число) | Может не распознаться |
| Неправильный `value_selector` | Пустые переменные |
| Несоответствие `output_type` | Ошибка типов в Dify |
| **KB variable как string** | "Invalid input value []" — KR возвращает array! |

## КРИТИЧНО: Knowledge Retrieval output

**Knowledge Retrieval возвращает `result` как `array[object]`** (массив chunks), НЕ string!

При сохранении KR result в conversation variable:
```yaml
# ПРАВИЛЬНО:
- name: retrieved_data
  value_type: array[object]  # НЕ string!
  value: []                   # НЕ ''!

# НЕПРАВИЛЬНО (вызовет "Invalid input value []"):
- name: retrieved_data
  value_type: string
  value: ''
```

## Правило

```
Code Parser output field name == Variable Assigner value_selector[-1]
                              == Conversation variable id
```

Имена должны совпадать на всех трёх уровнях.
