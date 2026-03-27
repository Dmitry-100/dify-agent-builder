# Dify Console API — Справочник

## Аутентификация

### Login

```bash
# Пароль должен быть Base64-encoded!
PASSWORD_B64=$(echo -n 'your_password' | base64)

curl -s -c /tmp/dify_cookies.txt -X POST 'http://localhost/console/api/login' \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"user@example.com\",\"password\":\"$PASSWORD_B64\",\"language\":\"ru-RU\",\"remember_me\":true}"
```

**Важно:** Dify использует Base64 encoding для паролей (не plaintext). Реализация в `api/libs/encryption.py`.

### CSRF Token (Double-Submit Cookie)

Каждый authenticated запрос требует CSRF token **и в cookie, и в заголовке**:

```bash
curl -s -b /tmp/dify_cookies.txt \
  -H 'X-CSRF-Token: <csrf_token_value>' \
  'http://localhost/console/api/...'
```

- Cookie `csrf_token` ставится автоматически при login
- Заголовок `X-CSRF-Token` — копия значения из cookie
- Token — JWT (HS256), содержит user_id и expiration
- Имя header: `X-CSRF-Token` (определено в `api/constants/__init__.py`)

### Извлечение CSRF из cookies (скрипт)

```bash
# Универсальный способ извлечения CSRF token:
CSRF=$(python3 -c "
with open('/tmp/dify_cookies.txt') as f:
    for line in f:
        if 'csrf_token' in line and not line.startswith('#'):
            print(line.strip().split('\t')[-1])
            break
")
echo "CSRF: $CSRF"
```

**Важно:** CSRF token — JWT со сроком жизни. При ошибках 401/403 — перелогиниться.

### Обновление токена

```bash
curl -s -X POST -b /tmp/dify_cookies.txt \
  'http://localhost/console/api/refresh-token'
```

## Импорт DSL

```bash
# Читаем CSRF из cookies
CSRF=$(python3 -c "
with open('/tmp/dify_cookies.txt') as f:
    for line in f:
        if 'csrf_token' in line and not line.startswith('#'):
            print(line.strip().split('\t')[-1])
            break
")

# Импортируем YAML
python3 -c "
import subprocess, json

with open('agent.yml') as f:
    dsl = f.read()

payload = json.dumps({
    'mode': 'yaml-content',       # НЕ 'yaml-dsl'!
    'yaml_content': dsl,
    'name': 'My Agent v1.0'
})

result = subprocess.run([
    'curl', '-s', '-X', 'POST',
    '-b', '/tmp/dify_cookies.txt',
    '-H', f'X-CSRF-Token: {CSRF}',
    '-H', 'Content-Type: application/json',
    '-d', payload,
    'http://localhost/console/api/apps/imports'
], capture_output=True, text=True)
print(result.stdout)
"
```

**Ответ при успехе:**
```json
{
  "id": "import-uuid",
  "status": "completed",
  "app_id": "new-app-uuid",
  "app_mode": "advanced-chat"
}
```

## Публикация Workflow

**КРИТИЧНО:** Workflow НЕ работает через API, пока не опубликован!

```bash
curl -s -X POST -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -H 'Content-Type: application/json' \
  -d '{}' \
  "http://localhost/console/api/apps/{app_id}/workflows/publish"
```

## Создание API-ключа

```bash
curl -s -X POST -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -H 'Content-Type: application/json' \
  -d '{}' \
  "http://localhost/console/api/apps/{app_id}/api-keys"
```

**Ответ:** `{"token": "app-XXXXX..."}`

## Тестирование через Chat API

```bash
curl -s -X POST 'http://localhost/v1/chat-messages' \
  -H 'Authorization: Bearer app-XXXXX' \
  -H 'Content-Type: application/json' \
  -d '{
    "inputs": {},
    "query": "Привет!",
    "response_mode": "blocking",
    "conversation_id": "",
    "user": "test_user_1"
  }'
```

## Список моделей

```bash
curl -s -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  'http://localhost/console/api/workspaces/current/models/model-types/llm'
```

## curl с кириллицей (UTF-8)

curl может некорректно передавать кириллицу через `-d`. Решение — записать JSON в файл:

```bash
# Записать payload в temp-файл
python3 -c "
import json
payload = json.dumps({
    'mode': 'yaml-content',
    'yaml_content': open('agent.yml').read(),
    'name': 'Мой Агент v1.0'
}, ensure_ascii=False)
with open('/tmp/import_payload.json', 'w') as f:
    f.write(payload)
"

# Передать через --data-binary @file
curl -s -X POST -b /tmp/dify_cookies.txt \
  -H "X-CSRF-Token: $CSRF" \
  -H 'Content-Type: application/json' \
  --data-binary @/tmp/import_payload.json \
  'http://localhost/console/api/apps/imports'
```

## Multi-turn тестирование

Для chatflow с conversation variables — передавать `conversation_id`:

```bash
# Первый запрос
RESP=$(curl -s -X POST 'http://localhost/v1/chat-messages' \
  -H 'Authorization: Bearer app-XXXXX' \
  -H 'Content-Type: application/json' \
  -d '{"inputs":{},"query":"Привет!","response_mode":"blocking","conversation_id":"","user":"test1"}')

# Извлечь conversation_id
CONV_ID=$(echo "$RESP" | python3 -c "import json,sys; print(json.load(sys.stdin)['conversation_id'])")

# Последующие запросы — с conversation_id
curl -s -X POST 'http://localhost/v1/chat-messages' \
  -H 'Authorization: Bearer app-XXXXX' \
  -H 'Content-Type: application/json' \
  -d "{\"inputs\":{},\"query\":\"Хочу развить лидерство\",\"response_mode\":\"blocking\",\"conversation_id\":\"$CONV_ID\",\"user\":\"test1\"}"
```

## Полный Pipeline

```
1. Login (Base64 password) → получить cookies
2. Извлечь CSRF token из cookies
3. Импорт DSL (mode: yaml-content)
4. Публикация workflow (POST .../workflows/publish)
5. Создать API-ключ (POST .../api-keys)
6. Тест через Chat API (POST /v1/chat-messages)
7. Multi-turn тест (с conversation_id)
```
