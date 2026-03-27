# Пример Answer Template: PreMortem Final Report

Реальный шаблон финального отчёта из PreMortem.Risk.Agent v3.0.
Демонстрирует Mustache scalar syntax для массивов и таблицы.

---

## Шаблон (Markdown + Mustache)

```markdown
# Pre-mortem Risk Analysis — Итоговый отчет

---

## Информация о проекте

**Проект:** {{#start.Project_Name#}}

**Цели:** {{#start.Project_Goals#}}

**Объем:** {{#start.Project_Scope#}}

**Ограничения:** {{#start.Project_Constraints#}}

---

## Pre-mortem сценарий провала

**Временные рамки провала:** {{#conversation.failure_timing#}}

### Сценарий:

{{#conversation.failure_scenario#}}

### Ключевые точки провала:

{{#conversation.key_failure_points#}}

---

## Выявленный критический риск

**Риск:** {{#conversation.primary_risk#}}

**Категория:** {{#conversation.risk_category#}}

**Общая критичность:** {{#conversation.risk_severity#}}/100 баллов

### Оценка по 5 критериям:

| Критерий | Балл | Обоснование |
|----------|------|-------------|
| **Вероятность** | {{#conversation.probability_score#}}/20 | {{#conversation.probability_justification#}} |
| **Воздействие** | {{#conversation.impact_score#}}/20 | {{#conversation.impact_justification#}} |
| **Обнаруживаемость** | {{#conversation.detectability_score#}}/20 | {{#conversation.detectability_justification#}} |
| **Контролируемость** | {{#conversation.controllability_score#}}/20 | {{#conversation.controllability_justification#}} |
| **Ясность** | {{#conversation.clarity_score#}}/20 | {{#conversation.clarity_justification#}} |

---

## Анализ похожих рисков (RAG)

**Найдено:** {{#conversation.rag_count#}}

### Похожие риски из базы:

{{#conversation.rag_similar_risks#}}

### Общие корневые причины:

{{#conversation.rag_common_root_causes#}}

---

## План превентивных мер

### Превентивные действия:

{{#conversation.preventive_actions#}}

### Контроли обнаружения:

{{#conversation.detection_controls#}}

### Планы реагирования:

{{#conversation.contingency_plans#}}

### Необходимые ресурсы:

{{#conversation.required_resources#}}

---

## Executive Summary

{{#conversation.summary_text#}}
```

## Ключевые паттерны

### 1. Скалярный syntax для массивов
```
{{#conversation.preventive_actions#}}     ← array[string]
{{#conversation.key_failure_points#}}     ← array[string]
```
Dify автоматически рендерит массив как читаемый список.

### 2. Строки в таблицах
```
| **Вероятность** | {{#conversation.probability_score#}}/20 | {{#conversation.probability_justification#}} |
```
Строковые и числовые переменные в Markdown таблицах.

### 3. Single-line format в YAML
В DSL этот шаблон хранится как single-line string с `\n`:
```yaml
answer: '# Pre-mortem Risk Analysis\n\n**Проект:** {{#start.Project_Name#}}\n\n...'
```

### 4. Смешивание source: start + conversation
```
{{#start.Project_Name#}}          ← из START node (input)
{{#conversation.primary_risk#}}   ← из conversation variable (LLM output)
```
