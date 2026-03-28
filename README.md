# Dify Agent Builder

Claude Code skill для создания production-ready Dify workflow агентов с проверенными паттернами из реальных проектов.

## Что это?

Скилл для [Claude Code](https://docs.anthropic.com/en/docs/claude-code) (CLI от Anthropic), который помогает проектировать, генерировать и тестировать Dify workflow агентов. Включает:

- **SKILL.md** — основной файл скилла с 6-шаговым процессом создания агента
- **references/** — справочники по всем типам нод, YAML DSL, RAG, API
- **examples/** — реальные примеры из боевых проектов (PreMortem, PDP-Agent)
- **scripts/** — генерация ID, валидация DSL
- **assets/** — готовые шаблоны workflow для старта

## Возможности

- Проектирование архитектуры workflow (conversation variables, граф нод)
- Генерация DSL YAML для импорта в Dify
- LLM промпты по 8-секционной структуре
- Defensive code parsers (защита от невалидного JSON)
- IF-ELSE каскады для многовариантной маршрутизации
- RAG интеграция (Knowledge Base, chunking, embedding)
- Работа с Dify Console API (импорт, публикация, тестирование)
- Валидация и incremental testing

## Быстрый старт

- Установка Dify, Claude Code и скилла: **[INSTALL.md](INSTALL.md)**
- Подключение моделей (Gemini / Ollama) и миграция в корп. контур: **[MODELS.md](MODELS.md)**

### Если Dify уже установлен

1. Склонируй репозиторий:
   ```bash
   git clone https://github.com/Dmitry-100/dify-agent-builder.git
   ```

2. Скопируй в Claude Code skills:
   ```bash
   cp -r dify-agent-builder ~/.claude/skills/dify-agent-builder
   ```

3. Создай команду:
   ```bash
   cat > ~/.claude/commands/dify-agent-builder.md << 'EOF'
   ---
   allowed-tools: [Read, Write, Edit, Bash, Task, Glob, AskUserQuestion]
   description: Create production-ready Dify workflow agents using battle-tested patterns
   argument-hint: [agent-name] [brief-description]
   ---

   $INCLUDE ./SKILL.md
   EOF
   ```

4. Используй в Claude Code:
   ```bash
   claude
   > /dify-agent-builder my-agent "Описание агента"
   ```

## Структура

```
dify-agent-builder/
├── SKILL.md                        # Основной файл скилла
├── README.md                       # Этот файл
├── INSTALL.md                      # Установка Dify + Claude Code + скилла
├── MODELS.md                       # Подключение моделей и миграция в корп. контур
│
├── references/                     # Справочная документация
│   ├── node_types.md              # 26+ типов нод с полями и примерами
│   ├── edge_types.md              # Связи, handles, паттерны
│   ├── workflow_structure.md      # Структура DSL (kind, app, workflow, graph)
│   ├── node_positioning.md        # Позиционирование на канвасе
│   ├── yaml-dsl-rules.md          # YAML формат, частые ошибки
│   ├── node-patterns.md           # Паттерны (Question Classifier, multi-KB)
│   ├── prompt-8-sections.md       # 8-секционные LLM промпты
│   ├── mustache-syntax.md         # Mustache синтаксис в Answer нодах
│   ├── conversation-variables.md  # Conversation Variables
│   ├── variable-assigner-v2.md    # Variable Assigner v2 формат
│   ├── notes-and-suggested-questions.md
│   ├── dify-console-api.md        # Console API: auth, import, publish
│   ├── knowledge-base-workflow.md # Knowledge Base, ETL, индексация
│   ├── rag-optimization-guide.md  # RAG evaluation, оптимизация
│   ├── chunking-strategies.md     # Стратегии chunking
│   └── defensive-parser-template.py # Шаблон defensive parser
│
├── examples/                       # Примеры из реальных проектов
│   ├── premortem-architecture.md  # PreMortem Risk Agent (итеративный)
│   ├── premortem-prompt-example.md
│   ├── premortem-parser-example.py
│   ├── premortem-template-example.md
│   ├── pdp-agent-architecture.md  # PDP-Agent (мультиветочный chatflow)
│   ├── pdp-agent-ifelse-routing.md
│   └── pdp-agent-answer-concatenation.md
│
├── scripts/                        # Утилиты
│   ├── generate_id.py             # Генерация уникальных node ID
│   └── validate_workflow.py       # Валидация DSL структуры
│
└── assets/                         # Шаблоны workflow
    ├── simple_llm_workflow.yml    # Start → LLM → End
    ├── conditional_workflow.yml   # С IF-ELSE ветвлением
    └── error_handling_workflow.yml # С fail-branch
```

## Примеры использования

```bash
# Создать агент для анализа рисков
> /dify-agent-builder risk-analyzer "Pre-mortem risk analysis for projects"

# Создать агент для root cause analysis
> /dify-agent-builder rca-agent "5 Why root cause analysis for incidents"

# Создать FAQ-бота с базой знаний
> /dify-agent-builder faq-bot "FAQ bot with RAG knowledge base"
```

## Troubleshooting

| Проблема | Решение |
|----------|---------|
| YAML не импортируется | Кавычки для значений с `:`, `#`. Incremental testing |
| Frontend crash "provider null" | model config indentation — все внутри `model:` |
| Массивы показывают код | Scalar syntax: `{{#conversation.var#}}` |
| LLM невалидный JSON | Секция 6 промпта + temperature 0.3 |
| Variable Assigner не работает | Проверить `version: '2'` (строка, не число) |

## Лицензия

MIT
