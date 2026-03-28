# Установка Dify + Dify Agent Builder

Пошаговая инструкция: от нуля до создания первого AI-агента.

---

## Часть 1: Установка Dify

### Требования

- **Docker** и **Docker Compose** (v2+)
- 4 GB RAM минимум (рекомендуется 8 GB)
- 10 GB свободного места на диске
- macOS, Linux или Windows (WSL2)

### Шаг 1: Установка Docker

**macOS:**
```bash
# Через Homebrew
brew install --cask docker

# Или скачай Docker Desktop: https://www.docker.com/products/docker-desktop/
```

**Linux (Ubuntu/Debian):**
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# Перелогинься, чтобы группа применилась
```

**Windows:**
1. Установи [WSL2](https://learn.microsoft.com/en-us/windows/wsl/install)
2. Установи [Docker Desktop](https://www.docker.com/products/docker-desktop/) с WSL2 backend

Проверь, что Docker работает:
```bash
docker --version
docker compose version
```

### Шаг 2: Клонирование Dify

```bash
git clone https://github.com/langgenius/dify.git
cd dify/docker
```

### Шаг 3: Настройка окружения

```bash
cp .env.example .env
```

Минимальные изменения в `.env` (опционально):
```bash
# Порт веб-интерфейса (по умолчанию 80)
EXPOSE_NGINX_PORT=80

# Секретный ключ (сгенерируй свой)
SECRET_KEY=$(openssl rand -base64 42)
```

### Шаг 4: Запуск

```bash
docker compose up -d
```

Первый запуск скачает образы (~3-5 GB). Подожди 2-3 минуты.

Проверь, что все контейнеры запущены:
```bash
docker compose ps
```

Все сервисы должны быть в статусе `running` или `healthy`.

### Шаг 5: Настройка Dify

1. Открой в браузере: **http://localhost** (или твой порт из `.env`)
2. Создай аккаунт администратора (email + пароль)
3. Войди в систему

### Шаг 6: Подключение LLM провайдера

Dify нужен хотя бы один LLM. Подробная инструкция: **[MODELS.md](MODELS.md)**

Кратко — два основных варианта:

**Вариант A: Google Gemini API (почти бесплатно, рекомендуется для старта)**
1. Получи API ключ: https://aistudio.google.com/apikey
2. В Dify: Settings → Model Providers → Google → Setup → введи API Key
3. Модель: `gemini-2.5-flash-lite` — 1500 бесплатных запросов/день

**Вариант B: Ollama (полностью локально)**
1. Установи [Ollama](https://ollama.com/)
2. `ollama pull qwen3:8b` (нужно 8 GB VRAM)
3. В Dify: Settings → Model Providers → Ollama → Add Model
4. Base URL: `http://host.docker.internal:11434` (macOS/Windows) или `http://172.17.0.1:11434` (Linux)

### Шаг 7: Проверка

1. Перейди в **Studio** (верхнее меню)
2. Нажми **Create from Blank → Chatflow**
3. Добавь LLM ноду, выбери подключенную модель
4. Нажми **Run** в Debug панели — если модель отвечает, всё работает

### Управление Dify

```bash
# Запуск
cd dify/docker && docker compose up -d

# Остановка
cd dify/docker && docker compose down

# Просмотр логов
cd dify/docker && docker compose logs -f

# Обновление
cd dify && git pull && cd docker && docker compose pull && docker compose up -d
```

---

## Часть 2: Установка Claude Code

Dify Agent Builder — это скилл для Claude Code (CLI-ассистент от Anthropic).

### Шаг 1: Установка Claude Code

```bash
npm install -g @anthropic-ai/claude-code
```

Требования:
- Node.js 18+
- Аккаунт Anthropic с подпиской (Claude Pro/Team/Enterprise)

Проверь:
```bash
claude --version
```

При первом запуске `claude` авторизуйся через браузер.

### Шаг 2: Установка скилла Dify Agent Builder

```bash
# Склонируй этот репозиторий
git clone https://github.com/Dmitry-100/dify-agent-builder.git

# Скопируй скилл в Claude Code
mkdir -p ~/.claude/skills
cp -r dify-agent-builder ~/.claude/skills/dify-agent-builder

# Создай команду для вызова скилла
mkdir -p ~/.claude/commands
cat > ~/.claude/commands/dify-agent-builder.md << 'CMDEOF'
---
allowed-tools: [Read, Write, Edit, Bash, Task, Glob, AskUserQuestion]
description: Create production-ready Dify workflow agents using battle-tested patterns
argument-hint: [agent-name] [brief-description]
---

$INCLUDE ~/.claude/skills/dify-agent-builder/SKILL.md
CMDEOF
```

### Шаг 3: Проверка установки

```bash
claude
```

В Claude Code набери:
```
/dify-agent-builder
```

Если скилл подгрузился — ты увидишь, что Claude начнёт задавать вопросы о будущем агенте.

---

## Часть 3: Создание первого агента

### Пример: FAQ-бот с базой знаний

1. **Запусти Claude Code** в папке проекта:
   ```bash
   mkdir my-first-agent && cd my-first-agent
   claude
   ```

2. **Вызови скилл:**
   ```
   /dify-agent-builder faq-bot "FAQ бот с базой знаний для ответов на вопросы сотрудников"
   ```

3. **Ответь на вопросы** скилла:
   - Какую задачу решает агент? → "Отвечать на вопросы сотрудников по внутренним регламентам"
   - Нужна ли RAG? → "Да, одна база знаний с регламентами"
   - И т.д.

4. **Получи результат:**
   - `faq-bot_v1.0.yml` — готовый DSL файл
   - Документацию и промпты

5. **Импортируй в Dify:**
   - Studio → Import DSL File → выбери `faq-bot_v1.0.yml`
   - Или через API:
     ```bash
     # Логин
     PASSWORD_B64=$(echo -n 'your_password' | base64)
     curl -c cookies.txt -X POST 'http://localhost/console/api/login' \
       -H 'Content-Type: application/json' \
       -d "{\"email\":\"your@email.com\",\"password\":\"$PASSWORD_B64\"}"

     # Импорт
     CSRF=$(python3 -c "
     for line in open('cookies.txt'):
         if 'csrf_token' in line and not line.startswith('#'):
             print(line.split()[-1])
     ")
     curl -b cookies.txt \
       -H "X-CSRF-Token: $CSRF" \
       -F 'file=@faq-bot_v1.0.yml' \
       'http://localhost/console/api/apps/imports'
     ```

6. **Протестируй** в Debug панели Dify.

### Пошаговый процесс (что делает скилл)

```
ШАГ 1: Сбор требований         → [agent]_REQUIREMENTS.md
ШАГ 2: Проектирование          → ARCHITECTURE.md
ШАГ 3: Создание компонентов    → промпты, парсеры, шаблоны
ШАГ 4: Генерация DSL YAML      → [agent]_v1.0.yml
ШАГ 5: Тестирование            → 3+ тест-кейса
ШАГ 6: Документация             → README, QUICKSTART, CHANGELOG
```

---

## Часть 4: Ключевые концепции Dify

### Типы приложений

| Тип | Описание | Когда использовать |
|-----|----------|--------------------|
| **Chatflow** | Диалоговый workflow с памятью | Многошаговые диалоги, уточняющие вопросы |
| **Workflow** | Однопроходный workflow | Генерация отчётов, анализ, обработка |

### Основные типы нод

| Нода | Назначение |
|------|------------|
| **Start** | Точка входа, входные переменные |
| **LLM** | Вызов языковой модели |
| **Code** | Python/JavaScript код (парсеры, логика) |
| **IF-ELSE** | Условное ветвление (только бинарное TRUE/FALSE) |
| **Question Classifier** | Классификация на N категорий через LLM |
| **Knowledge Retrieval** | RAG поиск по базе знаний |
| **Variable Assigner** | Запись в conversation variables |
| **Answer** | Вывод ответа пользователю (только в chatflow) |
| **End** | Завершение workflow с выходными данными |

### Conversation Variables

Переменные, которые сохраняются между шагами workflow (и между сообщениями в chatflow):

```yaml
conversation_variables:
  - id: user_name
    name: user_name
    value_type: string
    description: "Имя пользователя"
  - id: items_list
    name: items_list
    value_type: array[string]
    description: "Список найденных элементов"
```

### Паттерн: LLM → Parser → Assigner

Самый частый паттерн в Dify workflow:

```
LLM Node (генерирует JSON)
    ↓
Code Node (парсит JSON, валидирует)
    ↓
Variable Assigner (сохраняет в conversation variables)
    ↓
Следующая нода (использует сохранённые переменные)
```

---

## FAQ

### Dify не запускается
```bash
# Проверь логи
docker compose logs api
docker compose logs worker

# Частая проблема — порт 80 занят
# Измени EXPOSE_NGINX_PORT в .env
```

### Модель не отвечает
- Проверь API ключ в Settings → Model Providers
- Для Ollama: убедись что `ollama serve` запущен
- Проверь доступность: `curl http://localhost:11434/api/tags`

### YAML не импортируется в Dify
- Не используй `yaml.dump()` — формат может не совпасть с Dify
- Используй incremental testing (добавляй ноды по одной)
- Запусти валидатор: `python3 scripts/validate_workflow.py agent.yml`

### Массивы отображаются как код
Используй scalar syntax в Answer нодах:
```
{{#conversation.my_array#}}     ← правильно
{{#conversation.my_array}}      ← неправильно (loop syntax не работает)
```

### Где документация Dify?
- Официальная: https://docs.dify.ai/
- GitHub: https://github.com/langgenius/dify

---

## Следующие шаги

- **[MODELS.md](MODELS.md)** — подробно про Gemini API (бесплатный tier), Ollama (локальные модели), миграцию в корпоративный контур с Qwen и перенастройку RAG

---

## Полезные ссылки

- [Dify GitHub](https://github.com/langgenius/dify) — исходный код и документация
- [Dify Docs](https://docs.dify.ai/) — официальная документация
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) — документация Claude Code
- [Ollama](https://ollama.com/) — локальные LLM модели
- [Google AI Studio](https://aistudio.google.com/) — бесплатные API ключи Gemini
