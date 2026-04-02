---
name: dify-agent-builder
description: Create production-ready Dify workflow agents using battle-tested patterns. Use when user needs to: (1) Build a new Dify agent from scratch, (2) Generate DSL YAML for Dify import, (3) Design multi-step workflows with LLM/Code/IF-ELSE nodes, (4) Integrate Knowledge Base (RAG) with multi-KB routing, (5) Debug Dify workflow issues or import errors, (6) Create Question Classifier or IF-ELSE cascade routing, (7) Work with Dify Console API (import, publish, test).
---

# Dify Agent Builder

Создание production-ready Dify workflow агентов с проверенными паттернами из реальных проектов (PreMortem Risk Agent v3.6, PDP-Agent v3.10, Incident Investigation Agent v1.0).

**Протестировано на:** Dify 1.13.3 (DSL 0.6.0). Если используется Dify 1.12.x и ниже — см. секцию "Миграция DSL".

## Dify Architecture Overview

Dify workflows используют **queue-based, event-driven архитектуру**:

**Backend (Python):**
- **GraphEngine** — центральный оркестратор выполнения workflow
- **WorkerPool** — thread pool для параллельного выполнения нод
- **VariablePool** — централизованное управление переменными
- **Graph Validator** — проверка целостности перед выполнением

**Типы нод по поведению:**
- **EXECUTABLE** — логические ноды (llm, code, http-request, knowledge-retrieval)
- **BRANCH** — условная маршрутизация (if-else, question-classifier)
- **CONTAINER** — управление подграфами (iteration, loop)
- **RESPONSE** — вывод (answer, end)
- **ROOT** — точки входа (start, trigger-webhook, trigger-schedule)

**Статусы выполнения:** SCHEDULED → RUNNING → SUCCEEDED/FAILED/PARTIAL_SUCCEEDED

Подробнее: [references/node_types.md](references/node_types.md), [references/workflow_structure.md](references/workflow_structure.md)

## Process (6 шагов)

### ШАГ 1: Сбор требований

Задай пользователю:
1. Какую задачу решает агент?
2. Какие входные данные?
3. Какой ожидаемый output?
4. Нужен ли итеративный процесс (циклы, углубление)?
5. Нужна ли RAG интеграция (база знаний)? Если да — сколько KB и по какому принципу разделение?
6. Нужна ли маршрутизация по категориям/уровням (IF-ELSE каскад)?
7. Целевая аудитория и домен?

Задокументируй в `[agent-name]_REQUIREMENTS.md`.

### ШАГ 2: Проектирование архитектуры

1. **Conversation Variables** — разделить на группы:
   - Входные (из START node)
   - Промежуточные (от LLM узлов)
   - Итоговые (для финального отчета)
   - Системные (счетчики, флаги)

2. **Workflow Graph:**
   ```
   START → [LLM 1] → [Parser 1] → [Assigner 1] →
   IF-ELSE → [branch A / B] →
   [LLM 2] → ... → ANSWER → END
   ```

3. **IF-ELSE каскад (3+ вариантов):**
   Dify IF-ELSE поддерживает только бинарные условия (TRUE/FALSE).
   Для 3+ маршрутов — каскад IF-ELSE нод:
   ```
   IF_EMPTY (var='') → спросить
   └─ ELSE → IF_SPEC (var='специалист') → KB_Specialist
              └─ ELSE → IF_TOP (var='топ') → KB_Top
                         └─ ELSE → KB_Middle (default)
   ```
   См. [examples/pdp-agent-ifelse-routing.md](examples/pdp-agent-ifelse-routing.md).

4. **Temperature по задаче:**
   - 0.3: Точная оценка, парсинг
   - 0.4: Генерация вопросов
   - 0.5-0.6: Креативная генерация

Создай `ARCHITECTURE.md`. См. [references/node-patterns.md](references/node-patterns.md).

### ШАГ 3: Создание компонентов

**LLM промпты** — 8-секционная структура.
См. [references/prompt-8-sections.md](references/prompt-8-sections.md).
Реальный пример: [examples/premortem-prompt-example.md](examples/premortem-prompt-example.md).

**Code парсеры** — defensive parsing.
См. [references/defensive-parser-template.py](references/defensive-parser-template.py).
Реальный пример: [examples/premortem-parser-example.py](examples/premortem-parser-example.py).

**Answer шаблоны** — Mustache syntax.
См. [references/mustache-syntax.md](references/mustache-syntax.md).
Реальный пример: [examples/premortem-template-example.md](examples/premortem-template-example.md).

### ШАГ 4: Генерация DSL YAML

**КРИТИЧЕСКИЕ ПРАВИЛА** — см. [references/yaml-dsl-rules.md](references/yaml-dsl-rules.md).

**Генерация Node IDs:**
```bash
python3 scripts/generate_id.py 5  # Сгенерировать 5 уникальных ID
```
Или в Python: `str(int(time.time() * 1000))`

**Шаблоны для старта:**
- [assets/simple_llm_workflow.yml](assets/simple_llm_workflow.yml) — базовый Start → LLM → End
- [assets/conditional_workflow.yml](assets/conditional_workflow.yml) — с IF-ELSE ветвлением
- [assets/error_handling_workflow.yml](assets/error_handling_workflow.yml) — с fail-branch

**Позиционирование нод:**
- Стандартный отступ: 300px по X (NODE_WIDTH 240 + X_OFFSET 60)
- Начальная позиция: `{ x: 80, y: 282 }`
- Ветвление: ±150px по Y от основной линии
- Подробнее: [references/node_positioning.md](references/node_positioning.md)

Ключевые ограничения:
- `yaml.dump()` — работает с осторожностью (проверять формат промптов и model config)
- **НЕ** использовать Variable Aggregator — баг в Dify
- **Assigner нода** — тип `assigner` (НЕ `variable-assigner`), формат `items` с `operation: "over-write"` — см. [references/variable-assigner-v2.md](references/variable-assigner-v2.md)
- Answer template — single-line string с `\n`
- **model config**: `completion_params.temperature` ВНУТРИ `model`, не рядом!
- **Conversation Variable ID** — должен быть UUID, не строковое имя! Генерировать: `uuid.uuid5(uuid.NAMESPACE_DNS, name)`
- **IF-ELSE формат** — Dify 1.13.x: `cases` с вложенными `conditions` (не top-level `conditions`)
- **Числовое сравнение** — оператор `=` (не `is`, который для строк)
- **START vars в chatflow** — НЕ доступны через `{{#start.xxx#}}`! Копировать в conversation через Assigner
- **Пустые массивы в промптах** — Gemini plugin крашится на `[]`. Использовать строки вместо массивов для переменных, которые могут быть пустыми
- **Code node outputs** — обязательно `children: null` в каждом output
- **Console API**: см. [references/dify-console-api.md](references/dify-console-api.md)
- **Knowledge Base (RAG)**: см. [references/knowledge-base-workflow.md](references/knowledge-base-workflow.md)

**Валидация DSL:**
```bash
python3 scripts/validate_workflow.py agent.yml
```

**Incremental Testing:**
```
Minimal → +Variables → +LLM → +Code → +Assigner → Full
```
На каждом шаге: импорт → тест → OK → продолжить.

### ШАГ 5: Тестирование

Минимум 3 тест-кейса:
1. Простой (минимальный путь)
2. Средний (одно ветвление)
3. Сложный (итерации, максимальный путь)

**Multi-turn тестирование** (для chatflow с conversation variables):
- Передавать `conversation_id` из предыдущего ответа для продолжения диалога
- Тестировать все ветки IF-ELSE каскада разными значениями переменных
- Проверить сценарий «пустая переменная → запрос у пользователя → повтор»

Debug Mode: проверить output каждого узла.

### ШАГ 6: Документация

Создать 4 файла: README.md, ARCHITECTURE.md, QUICKSTART.md, CHANGELOG.md.

**Notes в DSL** — добавлять `note` ноды для документации прямо на канвасе:
- Зелёные: описание веток workflow
- Жёлтые: предупреждения и логика маршрутизации
- Синие: информация о KB и RAG

**Suggested Questions** — настраивать стартовые подсказки для пользователей:
```yaml
app:
  chat_prompt_config:
    suggested_questions:
    - Расскажи, что ты умеешь?
    - Помоги составить план
```

## Output Structure

```
[agent-name]/
├── [agent-name]_v1.0.yml           # DSL файл
├── README.md
├── ARCHITECTURE.md
├── QUICKSTART.md
├── CHANGELOG.md
├── [agent-name]_LLM_Prompts/       # System prompts
├── [agent-name]_Code_Parsers/      # Python парсеры
├── [agent-name]_Answer_Templates/  # Markdown шаблоны
└── [agent-name]_Dataset_Examples/  # RAG примеры (опционально)
```

## Success Criteria

- ✅ Импортируется в Dify без ошибок
- ✅ Проходит все тест-кейсы
- ✅ Массивы выводятся корректно (scalar syntax)
- ✅ Code parsers не используют defaults
- ✅ Итеративные процессы завершаются
- ✅ Полная документация (4 файла)
- ✅ Debug Mode без ошибок

## Troubleshooting

| Проблема | Решение |
|----------|---------|
| YAML не импортируется | Кавычки для значений с `:`, `#`. Incremental testing |
| Frontend crash "provider null" | model config indentation — всё внутри `model:` |
| "completion_params should be dict" | temperature внутри completion_params, не рядом |
| Массивы показывают код | Scalar syntax: `{{#conversation.var#}}` |
| LLM невалидный JSON | Секция 6 промпта + temperature 0.3 |
| Workflow падает | Debug Mode → Variable Assigner v2? |
| "Workflow not published" | POST .../workflows/publish перед API-тестом |
| KB indexing "RESOURCE_EXHAUSTED" | Rate limit embedding API → подождать 1-2 мин, retry |
| Retrieved chunks: 0 | Документ status=waiting → POST .../datasets/{id}/retry |
| RAG низкое качество (<80%) | Сменить embedding на qwen3-embedding (4096 dim) |
| `<think>` теги в LLM output | Модели с thinking mode (Gemini 2.5 Flash) — добавить `_strip_thinking()` в parser |
| 3+ маршрута в IF-ELSE | Каскад IF-ELSE (бинарные условия) — см. pdp-agent-ifelse-routing |
| Answer пуст при ветвлении | Конкатенация `{{#llm1.text#}}{{#llm2.text#}}` — неисполненные ноды = пустая строка |
| curl с кириллицей = `%` | Записать JSON в temp-файл, передать через `--data-binary @file` |
| **Dify 1.13.x: `e.slice is not a function`** | IF-ELSE формат `cases` вместо top-level `conditions` |
| **Dify 1.13.x: `invalid input syntax for type uuid`** | Conv var `id` должен быть UUID, не строковое имя |
| **Dify 1.13.x: `Variable #start.xxx# not found`** | В chatflow START vars не доступны в промптах → копировать через Assigner в conversation |
| **Dify 1.13.x: `Invalid actual value type: string or boolean`** | Числовое сравнение: оператор `=` вместо `is` |
| **Dify 1.13.x: `Invalid input value` в Assigner** | Нельзя записать строку в array[string] → использовать строковый тип или `append` |
| **Dify 1.13.x: `NoneType is not iterable`** | Gemini plugin крашится на пустых массивах `[]` в промптах → использовать строки |
| **Dify 1.13.x: `DocumentDocType` validation** | После обновления: `UPDATE documents SET doc_type='others' WHERE doc_type IS NULL OR doc_type=''` |
| **Dify 1.12.x: `/tags` endpoint 500** | Баг fastopenapi + flask_orjson → обновить до 1.13.x |

## Reference Files

Все паттерны и примеры в папках `references/`, `examples/`, `scripts/`, `assets/` этого skill:

**DSL Specification (из исходного кода Dify):**
- [references/node_types.md](references/node_types.md) — Полный справочник 26+ типов нод с полями и примерами
- [references/edge_types.md](references/edge_types.md) — Типы связей, handles, паттерны подключения
- [references/workflow_structure.md](references/workflow_structure.md) — Структура DSL файла (kind, app, workflow, graph)
- [references/node_positioning.md](references/node_positioning.md) — Позиционирование с константами из кода

**Практические паттерны (из боевых проектов):**
- [references/yaml-dsl-rules.md](references/yaml-dsl-rules.md) — YAML формат, частые ошибки, IF-ELSE каскад
- [references/node-patterns.md](references/node-patterns.md) — Паттерны узлов (Question Classifier, multi-KB)
- [references/prompt-8-sections.md](references/prompt-8-sections.md) — 8-секционные промпты
- [references/mustache-syntax.md](references/mustache-syntax.md) — Mustache синтаксис, конкатенация веток
- [references/conversation-variables.md](references/conversation-variables.md) — Conversation Variables
- [references/variable-assigner-v2.md](references/variable-assigner-v2.md) — Variable Assigner v2
- [references/notes-and-suggested-questions.md](references/notes-and-suggested-questions.md) — Notes и Suggested Questions

**Миграция и совместимость:**
- [references/dify-1.13-migration.md](references/dify-1.13-migration.md) — **Чек-лист миграции DSL на Dify 1.13.x** (9 breaking changes, SQL фиксы, генератор)

**API и Knowledge Base:**
- [references/dify-console-api.md](references/dify-console-api.md) — Console API: auth, import, publish, multi-turn test
- [references/knowledge-base-workflow.md](references/knowledge-base-workflow.md) — KB: ETL, индексация, multi-KB архитектура
- [references/rag-optimization-guide.md](references/rag-optimization-guide.md) — RAG evaluation, оптимизация, выбор embedding модели
- [references/chunking-strategies.md](references/chunking-strategies.md) — Стратегии chunking, max_tokens, overlap

**Code:**
- [references/defensive-parser-template.py](references/defensive-parser-template.py) — Шаблон парсера с защитой от thinking mode

**Scripts:**
- [scripts/generate_id.py](scripts/generate_id.py) — Генерация уникальных node ID
- [scripts/validate_workflow.py](scripts/validate_workflow.py) — Валидация DSL структуры

**Assets (workflow templates):**
- [assets/simple_llm_workflow.yml](assets/simple_llm_workflow.yml) — Базовый Start → LLM → End
- [assets/conditional_workflow.yml](assets/conditional_workflow.yml) — С IF-ELSE ветвлением
- [assets/error_handling_workflow.yml](assets/error_handling_workflow.yml) — С fail-branch error handling

**Примеры из реальных проектов:**
- PreMortem v3.6 в `01_Projects/PreMortem/`
- PDP-Agent v3.10 (chatflow, 11 веток QC, IF-ELSE каскад, 7 KB) в `04_Archive/PDP-Agent-Dify/`
- **Incident Investigation Agent v1.0** (chatflow, итеративный «5 Почему», Bow-Tie, Dify 1.13.x) в `01_Projects/Incident-Investigation-Agent/`
- [examples/premortem-architecture.md](examples/premortem-architecture.md) — Архитектура PreMortem (итеративный)
- [examples/premortem-prompt-example.md](examples/premortem-prompt-example.md) — 8-секционный промпт
- [examples/premortem-parser-example.py](examples/premortem-parser-example.py) — Defensive parser
- [examples/premortem-template-example.md](examples/premortem-template-example.md) — Answer template
- [examples/pdp-agent-architecture.md](examples/pdp-agent-architecture.md) — Архитектура PDP-Agent (мультиветочный)
- [examples/pdp-agent-ifelse-routing.md](examples/pdp-agent-ifelse-routing.md) — IF-ELSE каскад для multi-KB
- [examples/pdp-agent-answer-concatenation.md](examples/pdp-agent-answer-concatenation.md) — Answer конкатенация
