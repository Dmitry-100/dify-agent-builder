# RAG Optimization Guide

Практический гайд по улучшению качества RAG в Dify, основанный на реальных экспериментах.

## Методология оценки

### 1. Создание тестового сета

```json
{
  "test_cases": [
    {
      "id": 1,
      "question": "Вопрос на русском",
      "expected_keywords": ["ключевое слово 1", "ключевое слово 2"],
      "category": "simple_fact"
    }
  ]
}
```

**Категории вопросов:**
- `simple_fact` — простой факт из документа
- `relations` — связи между сущностями (предшественник/последователь)
- `extraction` — извлечение списков (все X в документе)
- `analysis` — аналитические вопросы (самый длинный/короткий)
- `metadata` — вопросы о метаданных документа

**Рекомендации:**
- Минимум 10 вопросов
- Распределение по категориям: 50% simple_fact, остальные равномерно
- Ключевые слова должны быть уникальными для правильного ответа

### 2. Автоматизация тестирования

```python
# rag_evaluator.py - основная структура
def evaluate(api_key, test_cases):
    results = []
    for test in test_cases:
        answer = query_rag(api_key, test['question'])
        passed = check_keywords(answer, test['expected_keywords'])
        results.append({
            'question': test['question'],
            'passed': passed,
            'category': test['category']
        })
    return calculate_score(results)
```

### 3. A/B тестирование конфигураций

```
Baseline (nomic-embed-text, chunk=500, top_k=4) → 80%
Config A (qwen3-embedding, chunk=500, top_k=4) → 100%
```

## Факторы влияющие на качество RAG

### Embedding Model (КРИТИЧНО)

| Модель | Размерность | Контекст | Языки | Размер |
|--------|-------------|----------|-------|--------|
| nomic-embed-text | 768 | 8192 | EN > RU | 274 MB |
| qwen3-embedding | 4096 | 40960 | Multi (RU+) | 4.7 GB |
| mxbai-embed-large | 1024 | 512 | EN | 670 MB |

**Выводы из экспериментов:**
- **qwen3-embedding** — лучший выбор для русскоязычных документов
- Размерность 4096 vs 768 даёт существенный прирост качества (80% → 100%)
- Большой контекст (40960) помогает с длинными документами

**Добавление qwen3-embedding в Dify:**
```
Model Name: qwen3-embedding
Model Type: Text Embedding
Context Size: 40960
Base URL: http://host.docker.internal:11434
```

### Chunk Size

| Размер | Плюсы | Минусы |
|--------|-------|--------|
| 300 | Точный retrieval | Теряется контекст |
| 500 | Баланс | Стандарт |
| 1000 | Больше контекста | Шум в retrieval |

**Рекомендация:** Начинать с 500, уменьшать если много нерелевантного контекста.

### Top K (количество chunks)

| Top K | Когда использовать |
|-------|-------------------|
| 3-4 | Простые факты |
| 6-8 | Связи между сущностями |
| 10-15 | Аналитические запросы |

### Retrieval Mode

| Режим | Описание | Когда |
|-------|----------|-------|
| Vector | Только эмбеддинги | Семантический поиск |
| Keyword | BM25 | Точные термины |
| Hybrid | Vector + Keyword | Рекомендуется |

**Hybrid weights:**
```yaml
weights:
  vector_setting:
    vector_weight: 0.7
  keyword_setting:
    keyword_weight: 0.3
```

## Чеклист оптимизации

### Перед запуском
- [ ] Выбрана правильная embedding модель для языка документов
- [ ] Создан тестовый сет с ≥10 вопросами
- [ ] Настроен evaluator скрипт

### Baseline тестирование
- [ ] Запущен тест с дефолтными настройками
- [ ] Зафиксирован baseline score
- [ ] Проанализированы failed cases

### Итеративное улучшение
- [ ] Изменять ОДИН параметр за раз
- [ ] Фиксировать результат каждого изменения
- [ ] Проверять retrieved chunks (не 0!)

### Диагностика проблем

| Симптом | Причина | Решение |
|---------|---------|---------|
| Retrieved chunks: 0 | KB не проиндексирована | Проверить indexing_status |
| Низкий score | Плохой embedding | Сменить модель |
| LLM "галлюцинирует" | Мало контекста | Увеличить top_k |
| Много нерелевантного | Большие chunks | Уменьшить chunk_size |

## API для тестирования

### Проверка статуса индексации
```bash
curl -s -b cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  "http://localhost/console/api/datasets/{dataset_id}/documents" \
  | jq '.data[0].indexing_status'
```

### Retry индексации
```bash
curl -s -X POST -b cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -H 'Content-Type: application/json' \
  -d '{"document_ids": ["doc-id"]}' \
  "http://localhost/console/api/datasets/{dataset_id}/retry"
```

### Тест retrieval
```bash
curl -s -X POST 'http://localhost/v1/chat-messages' \
  -H 'Authorization: Bearer app-XXX' \
  -H 'Content-Type: application/json' \
  -d '{"inputs":{},"query":"test","response_mode":"blocking","user":"test"}' \
  | jq '.metadata.retriever_resources | length'
```

## Пример workflow оптимизации

```
1. Baseline: nomic-embed-text, chunk=500, top_k=4 → 80%
2. Попытка 1: top_k=8 → 80% (без изменений)
3. Попытка 2: top_k=15 → 80% (без изменений)
4. Попытка 3: hybrid search → 80% (без изменений)
5. Попытка 4: qwen3-embedding → 100% (УСПЕХ!)

Вывод: Проблема была в embedding модели, не в параметрах retrieval.
```

## Результаты экспериментов

| Конфигурация | Embedding | Chunk | Top K | Score |
|--------------|-----------|-------|-------|-------|
| Baseline | nomic-embed-text | 500 | 4 | 80% |
| + Top K 8 | nomic-embed-text | 500 | 8 | 80% |
| + Hybrid | nomic-embed-text | 500 | 8 | 80% |
| qwen3-embedding | qwen3-embedding | 500 | 4 | 100% |
