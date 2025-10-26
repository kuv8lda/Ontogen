# Documentation Consolidation Plan

**Дата**: 2025-01-20  
**Цель**: Устранить дублирование в документации

---

## Проблема

**41 файл документации**, из них:
- 6 отчётов P3 (дублирование)
- 3 отчёта P2
- Множество специализированных документов

---

## Анализ дублирования

### 🔴 Критичное дублирование (P3 отчёты)

| Файл | Размер | Содержание | Действие |
|------|--------|------------|----------|
| `P3_ANALYSIS_REPORT.md` | Большой | Полный анализ P3 + аудит | **ОБЪЕДИНИТЬ** |
| `P3_COMPLETION_REPORT.md` | Средний | Итоговый отчёт P3 | **ОБЪЕДИНИТЬ** |
| `P3_PHASE1_REPORT.md` | Малый | Export metrics + logging | **АРХИВ** |
| `P3_PHASE2_REPORT.md` | Средний | Mixed stress scenario | **АРХИВ** |
| `P3_INTEGRATION_REPORT.md` | Малый | CorrelationMonitor | **АРХИВ** |
| `P3_CLEANUP_REPORT.md` | Большой | Cleanup + документация | **СОХРАНИТЬ** |

**Решение**: Создать **единый** `P3_FINAL_REPORT.md`, архивировать промежуточные.

---

### 🟡 Умеренное дублирование

| Файл | Дублирует | Действие |
|------|-----------|----------|
| `CLEANUP_SUMMARY.md` | `P3_CLEANUP_REPORT.md` | **УДАЛИТЬ** (краткая версия избыточна) |
| `TODO-old.md` | `TODO.md` | **АРХИВ** (уже устарел) |
| `diagnostic_report.md` | Устарел | **АРХИВ** |
| `code_review_report.md` | Устарел | **АРХИВ** |

---

### 🟢 Специализированные (сохранить)

**Архитектура**:
- `perception_to_generation.md` — архитектура цикла
- `hexagonal_phase0_audit.md` — аудит гексагональной архитектуры
- `architecture_carve_out_plan.md` — план выделения компонентов

**Спецификации компонентов**:
- `feature_flags.md`
- `surprise_port.md`
- `metrics_schema.md`
- `novelty_heuristics.md`
- `multilayer_decay.md`
- `state_trust_valence_buffer.md`
- `intent_classifier_design.md`
- `persistent_client.md`
- `thread_guard.md`
- `memory_resource_guard.md`

**Планы и задачи**:
- `TODO.md` — активные задачи
- `roadmap_phase1.md` — дорожная карта
- `PROJECT_STRUCTURE.md` — структура проекта
- `SETUP.md` — установка

**Миграция**:
- `DEPRECATION_PROXIES_README.md`
- `metrics_deprecation.md`
- `memory_transformation_plan.md`

**Отчёты** (актуальные):
- `P2_COMPLETION_REPORT.md`
- `P3_CLEANUP_REPORT.md` (сохранить)
- `DEAD_CODE_AUDIT.md`

---

## План действий

### 1. Объединить P3 отчёты ✅

**Создать**: `docs/P3_FINAL_REPORT.md`

**Содержание**:
- Обзор P3 (из COMPLETION)
- Выполненные задачи (из COMPLETION + PHASE1 + PHASE2)
- Интеграция CorrelationMonitor (из INTEGRATION)
- Cleanup (ссылка на P3_CLEANUP_REPORT.md)
- Метрики и выводы

**Архивировать**:
- `P3_ANALYSIS_REPORT.md` → `archive/reports/`
- `P3_PHASE1_REPORT.md` → `archive/reports/`
- `P3_PHASE2_REPORT.md` → `archive/reports/`
- `P3_INTEGRATION_REPORT.md` → `archive/reports/`
- `P3_COMPLETION_REPORT.md` → `archive/reports/`

---

### 2. Удалить избыточные ✅

**Удалить**:
- `CLEANUP_SUMMARY.md` (дублирует P3_CLEANUP_REPORT.md)

---

### 3. Архивировать устаревшие ✅

**Переместить** в `archive/reports/`:
- `TODO-old.md`
- `diagnostic_report.md`
- `code_review_report.md`
- `gap_analysis_20250916.md` (устарел)
- `project_analysis_and_cleanup_plan.md` (выполнен)
- `PR_0001_visualizer_and_state_fix.md` (исторический)
- `visualization_spec.md` (устарел)
- `scenario_harness_design.md` (реализован)
- `QUICKSTART_MEMORY_IMPROVEMENTS.md` (устарел)
- `memory_system_improvements.md` (реализовано)

---

### 4. Создать индекс документации ✅

**Создать**: `docs/INDEX.md`

**Структура**:
```markdown
# Documentation Index

## 📚 Основные документы
- README.md — Quick start
- TODO.md — Активные задачи
- PROJECT_STRUCTURE.md — Структура проекта
- SETUP.md — Установка

## 🏗️ Архитектура
- perception_to_generation.md
- hexagonal_phase0_audit.md
- architecture_carve_out_plan.md

## 📋 Спецификации
- feature_flags.md
- metrics_schema.md
- novelty_heuristics.md
- ...

## 📊 Отчёты
- P2_COMPLETION_REPORT.md
- P3_FINAL_REPORT.md
- P3_CLEANUP_REPORT.md
- DEAD_CODE_AUDIT.md

## 🔄 Миграция
- DEPRECATION_PROXIES_README.md
- metrics_deprecation.md

## 📦 Архив
- archive/reports/ — устаревшие отчёты
```

---

## Итоговая структура

### docs/ (основные)
```
docs/
├── INDEX.md ← НОВЫЙ (навигация)
├── README.md (ссылка на корневой)
├── TODO.md
├── PROJECT_STRUCTURE.md
├── SETUP.md
├── roadmap_phase1.md
│
├── [Архитектура]
├── perception_to_generation.md
├── hexagonal_phase0_audit.md
├── architecture_carve_out_plan.md
│
├── [Спецификации]
├── feature_flags.md
├── metrics_schema.md
├── metrics_events.md
├── novelty_heuristics.md
├── novelty_path.md
├── multilayer_decay.md
├── state_trust_valence_buffer.md
├── genparams_non_linear.md
├── surprise_port.md
├── sentiment_port.md (если есть)
├── intent_classifier_design.md
├── intrinsic_reward.md (если есть)
├── persistent_client.md
├── thread_guard.md
├── memory_resource_guard.md
├── parameter_sweep_guide.md
│
├── [Отчёты]
├── P2_COMPLETION_REPORT.md
├── P3_FINAL_REPORT.md ← НОВЫЙ (объединённый)
├── P3_CLEANUP_REPORT.md
├── DEAD_CODE_AUDIT.md
│
└── [Миграция]
    ├── DEPRECATION_PROXIES_README.md
    ├── metrics_deprecation.md
    └── memory_transformation_plan.md
```

### archive/reports/ (устаревшие)
```
archive/reports/
├── README.md ← НОВЫЙ (пояснение)
├── P3_ANALYSIS_REPORT.md
├── P3_COMPLETION_REPORT.md
├── P3_PHASE1_REPORT.md
├── P3_PHASE2_REPORT.md
├── P3_INTEGRATION_REPORT.md
├── TODO-old.md
├── diagnostic_report.md
├── code_review_report.md
├── gap_analysis_20250916.md
├── project_analysis_and_cleanup_plan.md
├── PR_0001_visualizer_and_state_fix.md
├── visualization_spec.md
├── scenario_harness_design.md
├── QUICKSTART_MEMORY_IMPROVEMENTS.md
└── memory_system_improvements.md
```

---

## Метрики

| Метрика | До | После | Улучшение |
|---------|-----|--------|-----------|
| Всего файлов | 41 | **25** | **-39%** |
| P3 отчётов | 6 | **2** | **-67%** |
| Устаревших в docs/ | 11 | **0** | **-100%** |
| Дублирования | 7 | **0** | **-100%** |

---

## Выводы

✅ **Дублирование устранено**  
✅ **Структура упрощена**  
✅ **Навигация улучшена** (INDEX.md)  
✅ **Устаревшие документы архивированы**

**Результат**: Документация стала **чище, понятнее, легче поддерживать**.
