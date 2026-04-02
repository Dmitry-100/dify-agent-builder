# Миграция DSL на Dify 1.13.x

> Источник: опыт Incident Investigation Agent v1.0 (апрель 2026)

## Обзор изменений

Dify 1.13.x (DSL 0.6.0) внёс breaking changes относительно DSL 0.1.4-0.5.0.
При импорте старых DSL статус будет `completed-with-warnings` — но workflow может НЕ работать без доработок.

## Чек-лист миграции

### 1. Assigner: `variable-assigner` → `assigner`

```yaml
# Старый формат (Dify ≤1.12):
type: variable-assigner
data:
  version: '2'
  output_type: string
  variables:
  - variable_selector: [conversation, var_name]
    value_selector: [code_node, field]

# Новый формат (Dify 1.13.x):
type: assigner
data:
  version: '2'
  items:
  - variable_selector: [conversation, var_name]
    value: [code_node, field]
    input_type: variable
    operation: over-write
    write_mode: over-write
```

### 2. IF-ELSE: `conditions` → `cases`

```yaml
# Старый формат:
type: if-else
data:
  logical_operator: and
  conditions:
  - variable_selector: [sys, dialogue_count]
    comparison_operator: is
    value: '1'

# Новый формат:
type: if-else
data:
  cases:
  - case_id: 'true'
    id: 'true'
    logical_operator: and
    conditions:
    - id: 'cond-unique-id'
      variable_selector: [sys, dialogue_count]
      comparison_operator: '='        # числовой оператор!
      value: '1'
      varType: number                 # тип переменной
```

**Операторы сравнения по типу:**
- Строки: `is`, `is not`, `contains`, `empty`, `not empty`
- Числа: `=`, `≠`, `>`, `<`, `≥`, `≤`, `null`, `not null`

### 3. Conversation Variable ID → UUID

```python
import uuid
# id должен быть UUID, name — строковое имя
conv_var = {
    'id': str(uuid.uuid5(uuid.NAMESPACE_DNS, f'agent.{name}')),
    'name': name,
    'value_type': 'string',
    'value': ''     # не 'default'!
}
```

### 4. Code Node outputs: добавить `children: null`

```yaml
# Старый:
outputs:
  field_name:
    type: string

# Новый:
outputs:
  field_name:
    type: string
    children: null
```

### 5. Code Node inputs: добавить `value_type`

```yaml
variables:
- variable: llm_output
  value_selector: [llm_node_id, text]
  value_type: string        # обязательно!
```

### 6. START variables в Chatflow

**`{{#start.xxx#}}` НЕ РАБОТАЕТ в chatflow prompts!**

Решение: Assigner-нода копирует START → conversation:
```
START → Save Inputs (assigner) → LLM (uses {{#conversation.xxx#}})
```

### 7. LLM model config: добавить `enable_thinking`

```yaml
model:
  completion_params:
    temperature: 0.3
    enable_thinking: false    # обязательно для Gemini
```

### 8. LLM memory: обновить формат

```yaml
memory:
  query_prompt_template: '{{#sys.query#}}'
  role_prefix:
    assistant: ''           # пустые строки, не 'model'/'user'
    user: ''
  window:
    enabled: true
    size: 10
```

### 9. Edge types: обновить sourceType/targetType

```yaml
# Старый: targetType: 'variable-assigner'
# Новый:  targetType: 'assigner'
```

## Обновление Dify

```bash
# В docker-compose.yaml:
sed -i 's|dify-api:1.12.0|dify-api:1.13.3|g' docker-compose.yaml
sed -i 's|dify-web:1.12.0|dify-web:1.13.3|g' docker-compose.yaml

docker compose pull api worker worker_beat web
docker compose down && docker compose up -d
```

## После обновления: фикс БД

```sql
-- Документы с пустым doc_type не пройдут валидацию 1.13.x
UPDATE documents SET doc_type = 'others'
WHERE doc_type IS NULL OR doc_type = '';
```

## Python-генератор DSL (рекомендация)

Для сложных workflow (20+ нод) рекомендуется Python-генератор вместо ручного YAML.
Пример: `01_Projects/Incident-Investigation-Agent/build_dsl.py`

Преимущества:
- Промпты и парсеры в отдельных файлах
- Автогенерация UUID для conv vars
- Валидация edges (все source/target существуют)
- Единое место для изменения форматов при миграции
