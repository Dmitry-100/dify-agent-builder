# Пример: Answer конкатенация из нескольких веток

Из PDP-Agent v1.4 — одна Answer нода для нескольких условных LLM.

## Проблема

IF-ELSE каскад маршрутизирует к 3 разным LLM нодам (по одной на KB).
Выполняется только одна из трёх. Нужно показать результат в одной Answer ноде.

## Решение: конкатенация

```yaml
- id: answer_courses
  type: answer
  data:
    answer: '{{#course_list_spec_llm.text#}}{{#course_list_mid_llm.text#}}{{#course_list_top_llm.text#}}'
```

### Как работает

Неисполненные LLM ноды возвращают **пустую строку**:

| Сценарий | spec_llm | mid_llm | top_llm | Результат |
|----------|----------|---------|---------|-----------|
| Специалист | «Курс 1, Курс 2» | `''` | `''` | «Курс 1, Курс 2» |
| Средний менеджмент | `''` | «Курс A, Курс B» | `''` | «Курс A, Курс B» |
| Топ-менеджмент | `''` | `''` | «Курс X, Курс Y» | «Курс X, Курс Y» |

## Реальный пример из PDP-Agent

### answer_courses (подбор курсов)

```yaml
answer: '{{#course_list_spec_llm.text#}}{{#course_list_mid_llm.text#}}{{#course_list_top_llm.text#}}'
```

### answer_idp (генерация ИПР)

```yaml
answer: '{{#idp_gen_spec_llm.text#}}{{#idp_gen_mid_llm.text#}}{{#idp_gen_top_llm.text#}}'
```

### answer_file (анализ загруженного файла)

```yaml
answer: '{{#file_courses_spec_llm.text#}}{{#file_courses_mid_llm.text#}}{{#file_courses_top_llm.text#}}'
```

## Граф

```
IF-ELSE каскад
  ├─ специалист → KR(KB_Spec) → course_list_spec_llm ──┐
  ├─ топ        → KR(KB_Top)  → course_list_top_llm  ──┤
  └─ default    → KR(KB_Mid)  → course_list_mid_llm  ──┤
                                                        ↓
                                              answer_courses (конкатенация)
```

## Альтернатива: отдельные Answer ноды

Если конкатенация даёт ошибки (не найдена переменная) — заменить на отдельные Answer:

```
  ├─ специалист → KR → llm_spec → answer_courses_spec
  ├─ топ        → KR → llm_top  → answer_courses_top
  └─ default    → KR → llm_mid  → answer_courses_mid
```

**Плюсы конкатенации:** 1 Answer вместо 3 = меньше нод.
**Минусы:** Если Dify изменит поведение неисполненных нод — может сломаться.

## Когда использовать

| Сценарий | Рекомендация |
|----------|-------------|
| 2-3 условных LLM, один output | Конкатенация |
| 4+ условных LLM | Отдельные Answer ноды |
| Разные форматы вывода по веткам | Отдельные Answer ноды |
| Одинаковый формат, разный контент | Конкатенация |
