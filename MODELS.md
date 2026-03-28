# Подключение моделей и миграция в корпоративный контур

Три сценария: бесплатная разработка через Gemini API, полностью локальная работа через Ollama, перенос в корпоративную среду с Qwen.

---

## Сценарий 1: Google Gemini API (почти бесплатно)

Лучший вариант для разработки и тестирования. Бесплатный tier покрывает большинство задач.

### Шаг 1: Получение API-ключа

1. Зайди на https://aistudio.google.com/apikey
2. Нажми **Create API Key**
3. Выбери проект (или создай новый)
4. Скопируй ключ (формат: `AIzaSy...`)

### Шаг 2: Бесплатные лимиты

| Модель | Бесплатный tier | Платный (за 1M токенов) |
|--------|-----------------|------------------------|
| **gemini-2.5-flash-lite** | 30 RPM, 1500 req/day | $0.10 input / $0.40 output |
| gemini-2.5-flash | 10 RPM, 500 req/day | $0.15 input / $0.60 output |
| gemini-2.5-pro | 5 RPM, 25 req/day | $1.25 input / $10.00 output |

**gemini-2.5-flash-lite** — оптимальный выбор для workflow:
- 1500 запросов/день бесплатно — хватает для разработки и тестирования
- Быстрый отклик (~1-2 сек)
- Context window 1M токенов
- Поддержка thinking mode

### Шаг 3: Подключение в Dify

1. **Settings → Model Providers → Google**
2. Нажми **Setup**
3. Введи API Key
4. Сохрани

После этого в LLM нодах будут доступны все модели Gemini.

### Шаг 4: Рекомендуемые настройки модели

```yaml
# В DSL файле:
model:
  name: gemini-2.5-flash-lite
  provider: langgenius/gemini/google
  mode: chat
  completion_params:
    temperature: 0.3    # Для парсинга и анализа
    # temperature: 0.5  # Для генерации текста
```

### Шаг 5: Embedding для RAG (бесплатно)

Google предоставляет бесплатную embedding модель:

1. В Dify: **Settings → Model Providers → Google** (уже подключен)
2. Модель `text-embedding-004` доступна автоматически
3. Лимит: ~200 req/min

Использование в Knowledge Base:
- При создании Dataset → выбери **Google text-embedding-004**
- Размерность: 768, контекст: 2048 токенов

**Важно:** Для русскоязычных документов качество text-embedding-004 ниже, чем у qwen3-embedding (80% vs 100% в тестах). Для прототипа — достаточно, для production — лучше qwen3-embedding через Ollama.

### Советы по экономии

- Используй `gemini-2.5-flash-lite` для всех LLM нод (не pro)
- Temperature 0.3 для парсинга — меньше токенов на выходе
- Ограничь max_tokens в completion_params если нужен короткий ответ
- Question Classifier + IF-ELSE лучше, чем один большой промпт (меньше токенов)
- 1500 бесплатных запросов/день — если кончились, подожди до полуночи по UTC

---

## Сценарий 2: Ollama (полностью локально)

Все данные остаются на твоём компьютере. Нужна видеокарта с VRAM.

### Шаг 1: Установка Ollama

**macOS:**
```bash
brew install ollama
# Или скачай: https://ollama.com/download
```

**Linux:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

**Windows:**
Скачай установщик: https://ollama.com/download

### Шаг 2: Запуск и загрузка моделей

```bash
# Запуск (macOS — стартует автоматически после установки)
ollama serve

# Загрузка LLM модели (выбери одну)
ollama pull qwen3:8b        # 5 GB, нужно 8 GB VRAM — минимум для workflow
ollama pull qwen3:14b       # 9 GB, нужно 12 GB VRAM — хороший баланс
ollama pull qwen3:32b       # 20 GB, нужно 24 GB VRAM — максимальное качество

# Загрузка embedding модели (для RAG)
ollama pull qwen3-embedding  # 4.7 GB — лучшая для русского языка
ollama pull nomic-embed-text # 274 MB — легковесная альтернатива
```

### Какую модель выбрать?

| Модель | VRAM | Качество | Скорость | Рекомендация |
|--------|------|----------|----------|--------------|
| qwen3:8b | 8 GB | Хорошее | Быстрая | MacBook Pro 16GB, GTX 3070+ |
| qwen3:14b | 12 GB | Очень хорошее | Средняя | Mac Studio 32GB, RTX 4080+ |
| qwen3:32b | 24 GB | Отличное | Медленная | RTX 4090, A100 |
| gemma3:12b | 10 GB | Хорошее | Быстрая | Альтернатива Qwen |

**Для разработки workflow:** qwen3:8b хватает. Для production — qwen3:14b и выше.

### Шаг 3: Проверка

```bash
# Проверить что Ollama работает
curl http://localhost:11434/api/tags

# Тестовый запрос
ollama run qwen3:8b "Привет, скажи что-нибудь по-русски"
```

### Шаг 4: Подключение в Dify

#### LLM модель

1. **Settings → Model Providers → Ollama**
2. Нажми **Add Model**
3. Заполни:

| Поле | Значение |
|------|----------|
| Model Name | `qwen3:8b` (или какую скачал) |
| Model Type | **LLM** |
| Base URL | `http://host.docker.internal:11434` (macOS/Windows) |
| | `http://172.17.0.1:11434` (Linux) |
| Context Size | `32768` |
| Max Tokens | `8192` |
| Supports Vision | No |
| Supports Function Call | No |
| Supports Stream | Yes |

**Почему `host.docker.internal`?** Dify работает в Docker, а Ollama — на хосте. `host.docker.internal` — DNS-имя для доступа из контейнера к хосту.

**Linux:** `host.docker.internal` не работает по умолчанию. Используй IP Docker bridge: `172.17.0.1`, или добавь в `docker-compose.yml`:
```yaml
services:
  api:
    extra_hosts:
      - "host.docker.internal:host-gateway"
```

#### Embedding модель

1. В том же разделе Ollama → **Add Model**
2. Заполни:

| Поле | Значение |
|------|----------|
| Model Name | `qwen3-embedding` |
| Model Type | **Text Embedding** |
| Base URL | `http://host.docker.internal:11434` |
| Context Size | `40960` |

### Шаг 5: Настройки в DSL

```yaml
model:
  name: qwen3:8b
  provider: langgenius/ollama/ollama
  mode: chat
  completion_params:
    temperature: 0.3
```

### Шаг 6: Thinking Mode (важно!)

Qwen3 поддерживает thinking mode, но в некоторых сценариях он добавляет `<think>...</think>` теги в output. Если используешь Code Parser после LLM, добавь в парсер функцию очистки:

```python
import re

def _strip_thinking(s: str) -> str:
    """Удаление тегов <think>...</think> из ответа модели."""
    return re.sub(r'<think>.*?</think>', '', s, flags=re.DOTALL).strip()

# Использование:
cleaned = _strip_thinking(llm_output)
data = json.loads(_strip_code_fences(cleaned))
```

Или отключи thinking mode в completion_params:
```yaml
completion_params:
  temperature: 0.3
  enable_thinking: false
  thinking: false
```

---

## Сценарий 3: Миграция в корпоративный контур

Когда агент отлажен локально и его нужно развернуть на корпоративном Dify с моделями Qwen.

### Что меняется при миграции

| Компонент | Локальная (разработка) | Корпоративная |
|-----------|----------------------|---------------|
| **LLM модель** | gemini-2.5-flash-lite | Qwen3-32B-AWQ (или другая) |
| **LLM provider** | `langgenius/gemini/google` | `langgenius/openai_api_compatible/openai_api_compatible` |
| **Embedding** | text-embedding-004 / qwen3-embedding | bge-m3 / bge-large-zh (или корп. модель) |
| **Embedding provider** | google / ollama | openai_api_compatible (корп. endpoint) |
| **Dataset IDs** | Локальные UUID | Корпоративные UUID (могут быть зашифрованы) |
| **Thinking mode** | Включён (Gemini) | **Отключён** (AWQ модели не поддерживают) |
| **API URL** | http://localhost | https://dify.company.com |

### Пошаговый план миграции

#### 1. Экспорт DSL

В локальном Dify: **Studio → твой агент → Export DSL** → скачать `.yml` файл.

#### 2. Замена LLM модели

В каждой LLM ноде и Question Classifier заменить:

```yaml
# БЫЛО (локальная):
model:
  name: gemini-2.5-flash-lite
  provider: langgenius/gemini/google
  completion_params:
    temperature: 0.3

# СТАЛО (корпоративная):
model:
  name: Qwen_Qwen3-32B-AWQ       # ← имя модели в корп. Dify
  provider: langgenius/openai_api_compatible/openai_api_compatible
  completion_params:
    temperature: 0.3
    enable_thinking: false         # ← ОБЯЗАТЕЛЬНО для AWQ
    thinking: false                # ← ОБЯЗАТЕЛЬНО для AWQ
```

**Как узнать имя модели в корп. Dify?**
- Зайди в корпоративный Dify → Settings → Model Providers
- Найди подключённую модель → скопируй точное имя

#### 3. Пересоздание Knowledge Base

KB нельзя перенести через DSL — dataset_ids привязаны к конкретному инстансу Dify.

**Что нужно:**
1. Загрузить те же файлы данных (`.txt`, `.md`) в корпоративный Dify
2. Создать новые Datasets с правильными настройками
3. Обновить `dataset_ids` в DSL

**Через UI:**
1. Корп. Dify → **Knowledge** → **Create Knowledge**
2. Загрузи файлы → настрой чанкинг:
   - Separator: `---` (для структурированных записей)
   - Max Tokens: 500-1000
   - Chunk Overlap: 50
3. Выбери embedding модель (ту, что доступна в корп. Dify)
4. Дождись индексации (статус: `completed`)
5. Скопируй Dataset ID из URL: `https://dify.company.com/datasets/{dataset-id}/...`

**Через API (если есть доступ):**
```bash
# Логин
PASSWORD_B64=$(echo -n 'your_password' | base64)
curl -c cookies.txt -X POST 'https://dify.company.com/console/api/login' \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"your@company.com\",\"password\":\"$PASSWORD_B64\"}"

# Создание Dataset
CSRF=$(python3 -c "
for line in open('cookies.txt'):
    if 'csrf_token' in line and not line.startswith('#'):
        print(line.split()[-1])
")

curl -b cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "KB - Курсы специалистов",
    "description": "Каталог курсов для специалистов",
    "indexing_technique": "high_quality"
  }' \
  'https://dify.company.com/console/api/datasets'
```

#### 4. Обновление dataset_ids в DSL

В каждой Knowledge Retrieval ноде заменить ID:

```yaml
# БЫЛО (локальные ID):
- id: kr_courses
  data:
    type: knowledge-retrieval
    dataset_ids:
    - abc12345-local-uuid
    retrieval_mode: multiple
    multiple_retrieval_config:
      top_k: 5
      score_threshold: 0.3
      reranking_enable: false

# СТАЛО (корпоративные ID):
- id: kr_courses
  data:
    type: knowledge-retrieval
    dataset_ids:
    - xyz98765-corporate-uuid    # ← новый ID из корп. Dify
    retrieval_mode: multiple
    multiple_retrieval_config:
      top_k: 5
      score_threshold: 0.3
      reranking_enable: false
```

#### 5. Настройка Embedding в retrieval (если используется Hybrid Search)

Если KR нода использует weighted score (hybrid search), нужно обновить embedding провайдер:

```yaml
multiple_retrieval_config:
  reranking_mode: weighted_score
  weights:
    vector_setting:
      vector_weight: 0.7
      embedding_model_name: bge-m3              # ← корп. embedding
      embedding_provider_name: langgenius/openai_api_compatible/openai_api_compatible
    keyword_setting:
      keyword_weight: 0.3
```

#### 6. Импорт в корпоративный Dify

**Через UI:** Studio → Import DSL File → загрузить модифицированный `.yml`

**Через API:**
```bash
curl -b cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -F 'file=@my-agent-corporate.yml' \
  'https://dify.company.com/console/api/apps/imports'
```

#### 7. Публикация и тестирование

```bash
# Публикация workflow
curl -X POST -b cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  "https://dify.company.com/console/api/apps/{app_id}/workflows/publish"

# Создание API-ключа
curl -X POST -b cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  "https://dify.company.com/console/api/apps/{app_id}/api-keys"
# Ответ: {"token": "app-XXXXX..."}

# Тестовый запрос
curl -X POST 'https://dify.company.com/v1/chat-messages' \
  -H 'Authorization: Bearer app-XXXXX' \
  -H 'Content-Type: application/json' \
  -d '{"inputs":{},"query":"Привет","response_mode":"blocking","user":"test"}'
```

### Автоматизация миграции (скрипт)

Для повторяемых миграций можно написать скрипт конвертации:

```python
#!/usr/bin/env python3
"""
Конвертация workflow для корпоративной платформы.

Использование:
  python3 convert_to_corporate.py input.yml output.yml
"""
import yaml
import sys

# === НАСТРОЙКИ КОРПОРАТИВНОЙ ПЛАТФОРМЫ ===
CORP_LLM_MODEL = "Qwen_Qwen3-32B-AWQ"
CORP_LLM_PROVIDER = "langgenius/openai_api_compatible/openai_api_compatible"

CORP_EMBEDDING_MODEL = "bge-m3"
CORP_EMBEDDING_PROVIDER = "langgenius/openai_api_compatible/openai_api_compatible"

# Маппинг локальных dataset_id → корпоративных
DATASET_MAPPING = {
    "local-uuid-1": "corporate-uuid-1",
    "local-uuid-2": "corporate-uuid-2",
    # ... добавь свои маппинги
}

def convert(input_path, output_path):
    with open(input_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    nodes = data.get("workflow", {}).get("graph", {}).get("nodes", [])

    for node in nodes:
        node_data = node.get("data", {})
        node_type = node_data.get("type", "")

        # Замена LLM модели
        if node_type in ("llm", "question-classifier"):
            if "model" in node_data and isinstance(node_data["model"], dict):
                node_data["model"]["name"] = CORP_LLM_MODEL
                node_data["model"]["provider"] = CORP_LLM_PROVIDER
                params = node_data["model"].setdefault("completion_params", {})
                params["enable_thinking"] = False
                params["thinking"] = False

        # Замена dataset_ids
        if node_type == "knowledge-retrieval":
            old_ids = node_data.get("dataset_ids", [])
            node_data["dataset_ids"] = [
                DATASET_MAPPING.get(did, did) for did in old_ids
            ]
            # Обновление embedding в hybrid search
            mrc = node_data.get("multiple_retrieval_config", {})
            weights = mrc.get("weights", {})
            if "vector_setting" in weights:
                weights["vector_setting"]["embedding_model_name"] = CORP_EMBEDDING_MODEL
                weights["vector_setting"]["embedding_provider_name"] = CORP_EMBEDDING_PROVIDER

    with open(output_path, 'w', encoding='utf-8') as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False, width=1000)

    print(f"Converted: {input_path} → {output_path}")

if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
```

```bash
python3 convert_to_corporate.py my-agent-v1.0.yml my-agent-corporate-v1.0.yml
```

### Перенастройка RAG при миграции

Embedding модель — главный фактор качества RAG. При смене embedding **нужно переиндексировать** все документы.

#### Выбор корпоративной embedding модели

| Модель | Размерность | Русский язык | Размер | Где взять |
|--------|-------------|-------------|--------|-----------|
| **bge-m3** | 1024 | Хороший | 2.2 GB | Ollama / HuggingFace |
| **bge-large-zh** | 1024 | Хороший (CJK) | 1.3 GB | HuggingFace |
| **qwen3-embedding** | 4096 | Отличный | 4.7 GB | Ollama |
| **multilingual-e5-large** | 1024 | Средний | 2.2 GB | HuggingFace |
| **text-embedding-3-large** | 3072 | Хороший | API | OpenAI |

**Рекомендация для корпоратива:**
- Если есть GPU: **qwen3-embedding** (лучшее качество для русского)
- Если GPU ограничен: **bge-m3** (хороший баланс размер/качество)
- Если нужно минимум ресурсов: **nomic-embed-text** (274 MB)

#### Процесс перенастройки RAG

```
1. Определи доступную embedding модель в корп. Dify
2. Создай новые Datasets с этой embedding моделью
3. Загрузи те же файлы данных
4. Дождись индексации
5. Проверь качество: создай тестовый сет из 10 вопросов
6. Если качество <80%:
   a) Попробуй другую embedding модель
   b) Настрой chunk_size (500 → 300 или 1000)
   c) Включи hybrid search (vector 0.7 + keyword 0.3)
7. Обнови dataset_ids в DSL
8. Протестируй полный workflow
```

#### Сравнение quality при смене embedding

Из реальных экспериментов на русскоязычных документах:

| Embedding | Score (10 вопросов) |
|-----------|-------------------|
| nomic-embed-text (768d) | 80% |
| text-embedding-004 (768d) | 80% |
| bge-m3 (1024d) | ~90% |
| qwen3-embedding (4096d) | 100% |

**Вывод:** Если на корпоративном Dify доступен только bge-m3, это нормально — 90% quality достаточно. Компенсировать можно увеличением top_k (с 5 до 8-10).

---

## Чеклист миграции

- [ ] Экспортирован DSL из локального Dify
- [ ] Определена LLM модель в корп. Dify (имя, провайдер)
- [ ] Определена embedding модель в корп. Dify
- [ ] Заменены все `model.name` и `model.provider` в LLM нодах
- [ ] Отключён thinking mode (`enable_thinking: false`)
- [ ] Созданы Datasets в корп. Dify, файлы загружены
- [ ] Дождались завершения индексации (статус: `completed`)
- [ ] Обновлены `dataset_ids` в KR нодах
- [ ] Обновлены embedding настройки в hybrid search (если используется)
- [ ] DSL импортирован в корп. Dify
- [ ] Workflow опубликован
- [ ] Пройдены все тест-кейсы на корп. платформе
- [ ] Проверена корректность RAG (retrieved chunks > 0)

---

## Типичные проблемы при миграции

| Проблема | Причина | Решение |
|----------|---------|---------|
| LLM возвращает `<think>` теги | Thinking mode включён | `enable_thinking: false` в completion_params |
| "Model not found" | Имя модели не совпадает | Проверь точное имя в Settings → Model Providers |
| "Provider not configured" | Провайдер не подключён | Попроси админа добавить провайдер |
| RAG: retrieved chunks = 0 | Документы не проиндексированы | Проверь indexing_status, retry при ошибках |
| RAG: нерелевантные результаты | Другая embedding модель | Увеличь top_k, включи hybrid search |
| DSL не импортируется | Несовместимость версий Dify | Проверь версию корп. Dify, адаптируй формат |
| "completion_params should be dict" | Формат completion_params | temperature внутри completion_params, не рядом |
| Долгая индексация KB | Rate limits embedding API | Разбей файлы на части, паузы между загрузками |
