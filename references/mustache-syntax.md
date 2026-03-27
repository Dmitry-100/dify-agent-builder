# Mustache Syntax — Вывод переменных в Dify

## Базовый синтаксис

```
{{#conversation.variable_name#}}   — conversation variable
{{#start.variable_name#}}          — input variable из START
{{#node_id.output_field#}}         — output конкретного узла
```

## Скалярный синтаксис для массивов (КРИТИЧНО!)

```yaml
# ✅ ПРАВИЛЬНО — скалярный синтаксис
{{#conversation.preventive_actions#}}

# ❌ НЕПРАВИЛЬНО — loop syntax (не работает в Dify!)
{{#conversation.preventive_actions}}
- {{.}}
{{/conversation.preventive_actions}}
```

Dify автоматически форматирует `array[string]` в читаемый список
при использовании скалярного синтаксиса `{{#var#}}`.

## Полный список типов переменных (VarType)

**Примитивные:**
- `string` — текст
- `number` — число с плавающей точкой
- `integer` — целое число
- `boolean` — true/false
- `secret` — зашифрованные данные (API keys)

**Комплексные:**
- `object` — JSON объект
- `file` — файл
- `array` — generic массив
- `array[string]`, `array[number]`, `array[object]`, `array[boolean]`, `array[file]`

**Специальные:**
- `contexts` — результаты Knowledge Retrieval
- `iterator` — переменная итерации
- `loop` — переменная цикла

## Типы переменных и вывод

| Тип | Синтаксис | Результат |
|-----|-----------|-----------|
| `string` | `{{#conversation.var#}}` | Текст как есть |
| `number` | `{{#conversation.var#}}` | Число как строка |
| `array[string]` | `{{#conversation.var#}}` | Автоформатирование в список |

## Выходы по типу ноды

| Нода | Поля | Типы |
|------|------|------|
| **LLM** | `text`, `usage`, `reasoning_content` | string, object, string |
| **Code** | `{output_name}`, `error_message`, `error_type` | по конфигу, string, string |
| **HTTP Request** | `body`, `status_code`, `headers`, `files` | string, number, object, array[file] |
| **Knowledge Retrieval** | `result` | array[object] |
| **Question Classifier** | `class_name`, `usage` | string, object |
| **Parameter Extractor** | `__is_success`, `__reason`, `{params}` | number, string, по конфигу |
| **Variable Aggregator** | `output` | по конфигу |
| **Template Transform** | `output` | string |
| **Loop** | `output`, `iteration` | array, number |

## Системные переменные

```
{{#sys.query#}}            — запрос пользователя
{{#sys.files#}}            — загруженные файлы
{{#sys.conversation_id#}}  — ID диалога
{{#sys.user_id#}}          — ID пользователя
{{#sys.dialogue_count#}}   — число реплик в диалоге
{{#sys.app_id#}}           — ID приложения
{{#sys.workflow_id#}}      — ID workflow
{{#sys.workflow_run_id#}}  — ID текущего запуска
{{#sys.timestamp#}}        — текущее время
```

## Environment и Conversation Variables

```
{{#env.API_KEY#}}                  — environment variable
{{#conversation.user_context#}}    — conversation variable (сессия)
```

## Пример Answer Template

```yaml
answer: '## Риск\n\n{{#conversation.primary_risk#}}\n\n**Severity:** {{#conversation.risk_severity#}}/100\n\n## Превентивные меры\n\n{{#conversation.preventive_actions#}}\n\n## Планы реагирования\n\n{{#conversation.contingency_plans#}}'
```

## Правила для Answer Node в YAML

1. **Single-line string** с `\n` для переносов
2. **НЕ** использовать backslash continuation (`\`) — ломает Mustache
3. Оборачивать в одинарные кавычки (`'...'`)
4. Markdown форматирование работает (`##`, `**`, `|`)

## Конкатенация из нескольких веток (паттерн PDP-Agent)

Когда несколько LLM нод выполняются условно (через IF-ELSE каскад), только одна выполнится.
Неисполненные ноды возвращают **пустую строку**. Это позволяет безопасную конкатенацию:

```yaml
# В Answer ноде — перечислить выходы всех условных LLM:
answer: '{{#course_list_spec_llm.text#}}{{#course_list_mid_llm.text#}}{{#course_list_top_llm.text#}}'
```

**Как работает:**
- Специалист → выполнится `course_list_spec_llm` → output: «Курс 1, Курс 2...»
- Mid/Top LLM → не выполнятся → output: `''`
- Результат: `'Курс 1, Курс 2...'` + `''` + `''` = `'Курс 1, Курс 2...'`

**Когда использовать:** Несколько Answer нод (по одной на ветку) vs. одна Answer с конкатенацией:
- Конкатенация — проще, меньше нод, работает в Dify v0.5+
- Отдельные Answer — если конкатенация даёт ошибки (проверить на тестах)

## Условный вывод

```
{{#if conversation.why_chain}}
Углублённый анализ:
{{#conversation.why_chain#}}
{{/if}}

{{#unless conversation.why_chain}}
Углублённый анализ не проводился.
{{/unless}}
```

**Примечание:** `if/unless` работает только для проверки наличия значения.
