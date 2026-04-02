# Conversation Variables — Управление состоянием

## ⚠️ КРИТИЧНО: ID = UUID в Dify 1.13.x

В Dify 1.13.x `id` должен быть UUID, а не строковое имя!

```python
import uuid
var_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f'agent.{var_name}'))
```

## Формат объявления

```yaml
# Dify 1.13.x (текущий):
conversation_variables:
- id: 'a5ac6ca4-a47f-5ff6-b2d5-8c565acbf0e1'  # UUID!
  name: variable_name                            # Строковое имя
  value_type: string          # string | number | array[string] | object
  description: "Описание"
  value: ""                   # Значение по умолчанию (не default!)

# Dify ≤1.12 (устаревший):
conversation_variables:
- id: variable_name           # id = name
  name: variable_name
  value_type: string
  description: "Описание"
  default: ""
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
# Dify 1.13.x:
id = UUID (для БД)
name = строковое имя = имя в Assigner = имя в Mustache

# Dify ≤1.12:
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
