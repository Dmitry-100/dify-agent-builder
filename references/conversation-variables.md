# Conversation Variables — Управление состоянием

## Формат объявления

```yaml
conversation_variables:
- id: variable_name
  name: variable_name        # Совпадает с id
  value_type: string          # string | number | array[string] | object
  description: "Описание"
  default: ""                 # Значение по умолчанию
```

## Группировка (обязательно)

Разделять переменные на логические группы:

### Группа 1: Входные данные (из START)
```yaml
- id: project_name
  value_type: string
- id: project_goals
  value_type: string
```

### Группа 2: Промежуточные (от LLM узлов)
```yaml
- id: analysis_result
  value_type: string
- id: score
  value_type: number
```

### Группа 3: Массивы
```yaml
- id: recommendations
  value_type: array[string]
- id: action_items
  value_type: array[string]
```

### Группа 4: Системные
```yaml
- id: iteration_count
  value_type: number
  default: 0
- id: is_critical
  value_type: string
  default: "Нет"
```

## Правило именования

```
id = name = имя в Variable Assigner = имя в Mustache
```

Пример цепочки:
```
conversation_variables:
  id: primary_risk  ←──┐
                        │ (одинаковые имена)
Variable Assigner:      │
  variable_selector:    │
  - conversation        │
  - primary_risk  ──────┘

Answer Template:
  {{#conversation.primary_risk#}}
           └─────────── то же имя
```

## Типы и применение

| Тип | Когда использовать | Пример |
|-----|-------------------|--------|
| `string` | Текст, описания | `failure_scenario`, `primary_risk` |
| `number` | Оценки, счётчики | `risk_severity`, `iteration_count` |
| `array[string]` | Списки | `preventive_actions`, `key_failure_points` |
| `object` | Сложные структуры | Редко, лучше разбить на простые |

## Доступ в промптах

```
В LLM промпте:   {{#conversation.var_name#}}
В Answer шаблоне: {{#conversation.var_name#}}
В Code ноде:      через input variables (не напрямую)
```

## Пример из PreMortem (24 переменные)

| Группа | Количество | Примеры |
|--------|-----------|---------|
| Описание проекта | 3 string | project_name, project_goals, project_scope |
| Pre-mortem сценарий | 2 string + 1 array | failure_scenario, failure_timing, key_failure_points |
| Оценка рисков | 8 string/number | primary_risk, risk_severity, probability_score... |
| Углубление | 2 string | why_question, hypotheses |
| RAG | 4 array + 1 number | rag_similar_risks, rag_count... |
| Mitigation | 4 array + 1 string | preventive_actions, estimated_effort... |
