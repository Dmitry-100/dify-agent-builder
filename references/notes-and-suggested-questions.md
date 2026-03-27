# Notes и Suggested Questions в DSL

## Notes (документация на канвасе)

Notes — специальные ноды для документирования workflow прямо на канвасе Dify.
Не влияют на выполнение, видны только разработчику.

### Формат DSL

```yaml
- id: note_routing
  type: custom-note
  data:
    type: note
    title: ''
    desc: ''
    author: ''
    theme: yellow
    text: 'IF-ELSE каскад:\nuser_level="" → спросить\nспециалист → KB_Spec\nтоп → KB_Top\nиначе → KB_Mid'
    showAuthor: false
  height: 340
  width: 340
  position:
    x: 800
    y: 200
  positionAbsolute:
    x: 800
    y: 200
  selected: false
  type: custom-note
```

### Цветовая схема

| Цвет (theme) | Назначение | Пример |
|--------------|-----------|--------|
| `yellow` | Логика, маршрутизация, предупреждения | IF-ELSE каскад, бизнес-правила |
| `green` | Описание веток workflow | «Ветка course_query: подбор курсов» |
| `blue` | Информация о KB и RAG | «4 KB: Specialist, Middle, Top, Competencies» |
| `pink` | Важные ограничения | «Rate limit: 200 req/min» |
| `purple` | Общая информация | Версия, автор, дата |

### Рекомендации по размещению

- Размещать рядом с группой нод, которую описывает
- Ширина 280-400px, высота 200-540px
- Не перекрывать ноды и edges
- 3-5 Notes на workflow достаточно

### Реальный пример (PDP-Agent v1.4)

5 Notes:
1. **note_start** (green): описание START и Question Classifier
2. **note_info** (blue): описание INFO EXTRACTOR
3. **note_rag** (blue): описание 4 KB и их содержимого
4. **note_level_routing** (yellow): логика IF-ELSE каскада
5. **note_plan** (green): описание ветки plan_request

## Suggested Questions (стартовые подсказки)

Подсказки отображаются пользователю при первом входе в чат.

### Формат DSL

```yaml
app:
  chat_prompt_config:
    suggested_questions:
    - Расскажи, что ты умеешь?
    - Что такое методология 70-20-10?
    - Помоги составить план развития
    - Зачем мне ИПР?
  suggested_questions_after_answer:
    enabled: false
```

### Рекомендации

- 3-4 подсказки оптимально
- Первая подсказка — «что ты умеешь?» (ориентация)
- Избегать ролевых подсказок («Я руководитель IT-отдела...») — пользователь может не быть руководителем
- Предпочитать универсальные вопросы, которые работают для любого пользователя
- Включать вопрос, который демонстрирует основную функцию агента

### Примеры хороших подсказок

| Агент | Подсказки |
|-------|----------|
| PDP-Agent | «Расскажи, что ты умеешь?», «Что такое 70-20-10?», «Помоги составить план» |
| PreMortem | «Проведи анализ рисков моего проекта», «Что такое pre-mortem?» |
| FAQ-бот | «Как оформить отпуск?», «Какие льготы есть?» |

### suggested_questions_after_answer

```yaml
suggested_questions_after_answer:
  enabled: true   # Dify предлагает follow-up вопросы после каждого ответа
```

**Внимание:** `enabled: true` расходует дополнительные LLM-токены на генерацию предложений.
