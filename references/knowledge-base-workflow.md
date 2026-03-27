# Knowledge Base (RAG) — Полный Workflow

## Обзор процесса

```
1. Подготовка данных (ETL: xlsx/csv → txt/md)
2. Создание Dataset (POST /console/api/datasets)
3. Загрузка файла (POST .../file-upload)
4. Создание документа с правилами чанкинга (POST .../documents/create-by-file)
5. Ожидание индексации (GET .../documents)
6. Retry при ошибках (POST .../retry)
7. Добавление Knowledge Retrieval нод в DSL
```

## Шаг 1: ETL — Подготовка данных

### Формат для курсов/ресурсов (txt)

```
Название: Управление проектами
Тип: Курс (Виртуальный кампус)
Компетенция: Нацеленность на результат
Уровень: линейный_менеджмент
Ссылка: https://example.com/course/123
---
Название: Лидер без титула
Тип: Книга (Альпина)
Автор: Робин Шарма
Компетенция: Лидерство
Уровень: специалист
Ссылка: https://example.com/book/456
---
```

**Разделитель `---`** — позволяет Dify правильно разбить на chunks.

### Формат для справочных данных (md)

```markdown
# Компетенция: Нацеленность на результат

## Определение
Стремление к достижению...

## Индикаторы
- Ставит амбициозные цели
- Измеряет прогресс
```

### Маппинг уровней (для НЛМК)

| Код | Уровень |
|-----|---------|
| 8 | специалист |
| 6-7 | линейный_менеджмент |
| 4-5 | средний_менеджмент |
| 2-3 | топ_менеджмент |

### Multi-KB архитектура (разделение по категориям)

Когда данные имеют чёткую категоризацию — разделять на отдельные KB:

| Стратегия | Когда использовать | Пример |
|-----------|-------------------|--------|
| Одна KB | <200 записей, однородные данные | Справочник компетенций |
| Multi-KB по категории | Разные аудитории, >200 записей | KB_Specialist, KB_Middle, KB_Top |
| KB + модель компетенций | RAG с двумя контекстами | KB ресурсов + KB компетенций |

**Преимущество multi-KB:** точнее retrieval, меньше шума, можно настроить top_k/score_threshold под объём каждой KB.

## Рекомендуемые параметры индексации

| Параметр | Рекомендация | Комментарий |
|----------|-------------|-------------|
| `indexing_technique` | `high_quality` | Всегда; `economy` только для экспериментов |
| `doc_form` | `text_model` | Для текстовых данных |
| `doc_language` | `Russian` | Для русскоязычного контента |
| `separator` | `---` | Для структурированных записей (курсы, книги) |
| `max_tokens` | 500 | Для коротких записей; 1000 для длинных текстов |
| `chunk_overlap` | 50 | Стандарт; 0 если записи полностью самостоятельны |
| `remove_extra_spaces` | `true` | Всегда |
| `remove_urls_emails` | `false` | **false** если контент содержит ссылки на ресурсы! |

## Выбор Embedding модели

**Критично!** Выбор embedding модели — главный фактор качества RAG.

| Модель | Размерность | Контекст | Языки | Размер | Score* |
|--------|-------------|----------|-------|--------|--------|
| **qwen3-embedding** | 4096 | 40960 | Multi (RU+) | 4.7 GB | 100% |
| text-embedding-3-large | 3072 | 8191 | EN > RU | API | — |
| nomic-embed-text | 768 | 8192 | EN > RU | 274 MB | 80% |
| multilingual-e5-large | 1024 | 512 | Multi | 2.2 GB | — |
| text-embedding-004 | 768 | 2048 | Multi | API | — |

*Score на тестовом сете из 10 вопросов по русскоязычному документу.

**Рекомендации:**
- **Русскоязычные документы:** qwen3-embedding (Ollama)
- **Англоязычные:** text-embedding-3-large (OpenAI) или bge-large-en-v1.5
- **Мультиязычные:** multilingual-e5-large или qwen3-embedding

**Добавление qwen3-embedding в Dify (Ollama):**
```
Model Name: qwen3-embedding
Model Type: Text Embedding
Context Size: 40960
Base URL: http://host.docker.internal:11434
```

**Retrieval параметры (в KR ноде):**

| Параметр | Значение | Комментарий |
|----------|----------|-------------|
| `retrieval_mode` | `multiple` | Всегда для production |
| `top_k` | 5-10 | 5 для маленьких KB (<100), 10 для больших |
| `score_threshold` | 0.3 | Начальное; увеличить до 0.5 если много шума |
| `reranking_enable` | `false` | true только если настроен reranking model |

## Шаг 2: Создание Dataset

```bash
curl -s -X POST -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "KB1 - Курсы и литература",
    "description": "Каталог курсов и книг для ИПР",
    "permission": "all_team_members",
    "indexing_technique": "high_quality"
  }' \
  'http://localhost/console/api/datasets'
```

**Ответ:** `{"id": "dataset-uuid", ...}`

## Шаг 3: Загрузка файла

```bash
curl -s -X POST -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -F "file=@/tmp/kb_data.txt" \
  'http://localhost/console/api/files/upload'
```

**Ответ:** `{"id": "file-uuid", "name": "kb_data.txt", ...}`

## Шаг 4: Создание документа

```bash
curl -s -X POST -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -F "data={
    \"indexing_technique\": \"high_quality\",
    \"doc_form\": \"text_model\",
    \"doc_language\": \"Russian\",
    \"process_rule\": {
      \"mode\": \"custom\",
      \"rules\": {
        \"pre_processing_rules\": [
          {\"id\": \"remove_extra_spaces\", \"enabled\": true},
          {\"id\": \"remove_urls_emails\", \"enabled\": false}
        ],
        \"segmentation\": {
          \"separator\": \"---\",
          \"max_tokens\": 1000,
          \"chunk_overlap\": 50
        }
      }
    },
    \"original_document_id\": null,
    \"duplicate\": true
  };type=text/plain" \
  -F "file=@/tmp/kb_data.txt" \
  "http://localhost/console/api/datasets/{dataset_id}/documents/create-by-file"
```

## Шаг 5: Проверка индексации

```bash
curl -s -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  "http://localhost/console/api/datasets/{dataset_id}/documents?page=1&limit=20" \
  | python3 -c "
import json, sys
for doc in json.load(sys.stdin)['data']:
    print(f\"{doc['name']}: {doc['indexing_status']}  tokens={doc.get('tokens')}\")
"
```

**Статусы:** `waiting` → `indexing` → `completed` или `error`

## Шаг 6: Retry при ошибках

```bash
curl -s -X POST -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -H 'Content-Type: application/json' \
  -d '{"document_ids": ["doc-uuid-1", "doc-uuid-2"]}' \
  "http://localhost/console/api/datasets/{dataset_id}/retry"
```

**Ответ:** `204 No Content` при успехе.

### Типичные ошибки индексации

| Ошибка | Причина | Решение |
|--------|---------|---------|
| `RESOURCE_EXHAUSTED` (429) | Rate limit embedding API | Подождать 1-2 минуты, retry |
| `DNS resolution failure` | Docker networking | Проверить DNS в Docker |
| `Connection timeout` | Embedding API недоступен | Проверить API ключ и сеть |

**Rate limits:**
- Google text-embedding-004: ~200 req/min
- При >150 записей на файл — разбить на части
- Между загрузкой файлов — пауза 60-90 сек
- Между созданием KB — пауза 30 сек
- При ошибке `RESOURCE_EXHAUSTED` — подождать 2 мин и retry

## Шаг 7: Knowledge Retrieval в DSL

### Формат ноды

```yaml
- id: kr_resources
  data:
    type: knowledge-retrieval
    title: "KB: Курсы и литература"
    desc: RAG поиск курсов и книг
    query_variable_selector:
    - sys
    - query
    dataset_ids:
    - <dataset-uuid>
    retrieval_mode: multiple
    multiple_retrieval_config:
      top_k: 10
      score_threshold: 0.3
      reranking_enable: false
    metadata_filtering_mode: disabled
    vision:
      enabled: false
  height: 120
  position:
    x: 720
    y: 650
  positionAbsolute:
    x: 720
    y: 650
  selected: false
  sourcePosition: right
  targetPosition: left
  type: custom
  width: 242
```

### Подключение в graph

```yaml
edges:
  # Классификатор → KR → LLM
  - source: question_classifier
    sourceHandle: course_query
    target: kr_resources
  - source: kr_resources
    sourceHandle: source
    target: course_list_llm
```

### Использование результатов KR в LLM промпте

В контексте LLM ноды результаты KR доступны через `{{#kr_node_id.result#}}`:

```
ДОСТУПНЫЕ РЕСУРСЫ (из базы знаний):
{{#kr_resources.result#}}

На основе этих данных подбери подходящие курсы...
```

**Важно:** Включите `context.enabled: true` в LLM ноде, если хотите передавать KR результаты через контекст, или используйте их через `{{#kr_node_id.result#}}` в промпте.

## Multi-KB маршрутизация

При нескольких KB — отдельная KR нода для каждой, с IF-ELSE каскадом перед ними:

```
QC ─[course_query]─→ IF_EMPTY → ask_level
                     └─ IF_SPEC → kr_specialist (KB_Specialist) → llm_spec ─→ answer_courses
                        └─ IF_TOP → kr_top (KB_Top) → llm_top ─────────────→ answer_courses
                           └─ ELSE → kr_mid (KB_Middle) → llm_mid ─────────→ answer_courses
```

**Answer конкатенация:** В Answer ноде перечислить выходы всех LLM:
```yaml
answer: '{{#llm_spec.text#}}{{#llm_mid.text#}}{{#llm_top.text#}}'
```
Неисполненные ноды возвращают пустую строку — безопасная конкатенация.

См. [examples/pdp-agent-ifelse-routing.md](../examples/pdp-agent-ifelse-routing.md) и [examples/pdp-agent-answer-concatenation.md](../examples/pdp-agent-answer-concatenation.md).

## RAG Evaluation и Оптимизация

### Создание тестового сета

```json
{
  "test_cases": [
    {
      "id": 1,
      "question": "Вопрос по документу",
      "expected_keywords": ["ключевое слово", "число"],
      "category": "simple_fact"
    }
  ]
}
```

**Категории:**
- `simple_fact` — факт из документа (50% теста)
- `relations` — связи между сущностями
- `extraction` — списки, перечисления
- `analysis` — аналитика (max/min/sum)
- `metadata` — метаданные документа

### Автоматическое тестирование

```bash
# Запуск evaluator
python3 rag_evaluator.py --api-key "app-XXX" --config-name "Baseline"
```

См. полный гайд: [rag-optimization-guide.md](rag-optimization-guide.md)

### Retrieval Optimization

| Техника | Когда использовать | Настройка в Dify |
|---------|-------------------|------------------|
| **Hybrid Search** | Точные термины + семантика | `reranking_mode: weighted_score` |
| **Top K tuning** | Недостаточно контекста | `top_k: 5-15` |
| **Score Threshold** | Много шума | `score_threshold: 0.3-0.7` |
| **Reranking** | Низкая точность | `reranking_enable: true` |

**Hybrid Search weights (в DSL):**
```yaml
multiple_retrieval_config:
  reranking_mode: weighted_score
  weights:
    vector_setting:
      vector_weight: 0.7
    keyword_setting:
      keyword_weight: 0.3
```

### Диагностика проблем

| Симптом | Причина | Решение |
|---------|---------|---------|
| Retrieved chunks: 0 | Документ не проиндексирован | Проверить `indexing_status` |
| Низкий score | Плохой embedding | Сменить модель на qwen3-embedding |
| LLM галлюцинирует | Мало контекста | Увеличить top_k |
| Много нерелевантного | Большие chunks | Уменьшить max_tokens |

### Workflow оптимизации

```
1. Baseline: создать KB, запустить тест → зафиксировать score
2. Проверить retrieved chunks > 0
3. Если score < 80%:
   a) Сменить embedding модель (главный фактор!)
   b) Настроить chunk_size
   c) Включить hybrid search
   d) Настроить top_k
4. Изменять ОДИН параметр за раз
5. Фиксировать результат каждого изменения
```
