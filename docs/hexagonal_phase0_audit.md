# Hexagonal Architecture Audit (Phase 0)

Дата: 2025-09-07
Статус: Завершён аудит исходного состояния перед введением портов.
Цель: Зафиксировать текущее смешение слоёв и классифицировать кандидатов на вынос / адаптацию без немедленного удаления.

## 1. Категоризация элементов

| Категория | Объекты / Файлы | Описание проблемы | Риск (H/M/L) | Рекомендация (без удаления сейчас) |
|-----------|-----------------|-------------------|--------------|------------------------------------|
| Shim-прокси (top-level) | `brain.py`, `memory.py`, `behavior.py`, `environment.py`, `saiga_backend.py` | Дублируют импорт из `src/core/*`, не помечены явно как shim | M | Добавить header @deprecated + единый runtime warning (Task 6, 22) |
| Монолит orchestration | `src/core/core.py` | Смешаны: обновление internal_state, I/O (print), CSV-логирование, побочные эффекты, intrinsic reward вычисления | H | Разрезать по фазам: PromptBuilderPort / ResponseCleanerPort / LoggingPort |
| Крупный backend адаптер | `src/core/saiga_backend.py` (~1400 строк) | Содержит динамическую загрузку, безопасные обёртки, частично дублирует генерацию параметров | H | Выделить класс `SaigaBrainAdapter` реализующий BrainBackend; изолировать fallback функции |
| Параметры генерации дубли | Fallback `adjust_generation_params` внутри `saiga_backend.py` vs `genparam_utils.py` | Расхождение потенциально приведёт к дрейфу поведения | M | После ввода BrainBackend портов — удалить fallback, оставить единый источник |
| Память (смесь домен/инфра) | `src/core/memory.py` | Доменные правила (novelty, rebuild эвристики) + инфраструктура (chroma API, бэкапы) | H | Выделить `ChromaMemoryAdapter` + доменную оболочку MemoryService (Phase 3) |
| Response очистка | `_clean_response` в `Brain` | Логика фильтрации + регэкспы + прямые импорты внутри | M | Вынести в ResponseCleanerPort (Task 10) |
| Prompt сборка | `_create_prompt` в `Brain` | Шаблонизация + тримминг памяти, смешана с остальной логикой | M | Вынести в PromptBuilderPort (Task 9) |
| Intrinsic / Interest расчёты | Встроены в `core.py` | Сложнее тестировать из-за прямых побочных эффектов | M | Выделить доменный сервис (позже, после портов) |
| Observability смешение | CSV запись внутри бизнес цикла `core.py` | Сложно заменить логирование, нет порта | M | LoggingPort + адаптер CSV (Task 25) |
| Пустые каталоги | `src/training/`, `src/utils/` | Вводят в заблуждение | L | Либо удалить, либо README c планом (Task 23) |
| Заглушки / pass | Многочисленные `pass` в `saiga_persistent_runner.py`, `saiga_child_runner.py`, `saiga_persistent_client.py`, fallback классы | Потенциальный мёртвый код, шум для обзора | M | Отметить legacy; этапная чистка после стабилизации портов |
| Смешение stdout/logging | `print(...)` в `Brain.__init__`, `Memory.__init__` | Нестабильные побочные эффекты в прод среде | L | Перевести на logger (Phase 2+) |
| Жёстко кодированные инструкции | Русские строки в `_create_prompt`, фильтры | Ограничивает адаптацию | L | После введения PromptBuilderPort — вариант локализации |
| Ошибкоустойчивость без сигнализации | Широкие `except Exception: pass` (memory, saiga) | Тихая деградация поведения | H | Ввести ErrorPolicy через LoggingPort / metrics | 
| Нет контрактов | отсутствуют Protocol/ABC | Домен не защищён от утечек инфраструктуры | H | Создать `ports.py` (Task 8) |

## 2. Пересечение слоёв (текущее)

- Domain (в идеале): internal state, intrinsic reward, interest → сейчас вплетены в `core.py` вместе с адаптерской логикой.
- Application (оркестрация цикла восприятие→обновление→генерация) отсутствует как слой; её роль размыта внутри того же файла.
- Adapters: GPT2 (в `brain.Brain`), Saiga (в `saiga_backend.SaigaBrain`), Memory (прямые вызовы chroma) — не изолированы портами.
- Infrastructure: config доступен напрямую почти везде.

## 3. Предварительная карта (к чему приходим)

| Слой | Содержимое (будет) | Источник текущего кода |
|------|--------------------|-------------------------|
| Domain | IntrinsicRewardModule, InterestManager, модели состояния | `core.py`, `intrinsic_reward.py`, `interest_module.py` |
| Application | CycleOrchestrator (ранее Brain high-level), UseCases (Perceive, GenerateResponse) | Части `core.py` / `brain.py` |
| Ports | BrainBackend, MemoryPort, WorldPort, PromptBuilderPort, ResponseCleanerPort, LoggingPort | Новый `ports.py` |
| Adapters | GPT2BrainAdapter, SaigaBrainAdapter, MockBrainAdapter, ChromaMemoryAdapter, WorldAdapter, CsvLoggingAdapter | `brain.py`, `saiga_backend.py`, `memory.py`, `environment.py`, логирующие куски из `core.py` |
| Infrastructure | config, persistence, backup routines | `config.py`, фрагменты `memory.py` |
| Facade (Compatibility) | Старые shim файлы для плавной миграции | Топ-левел прокси |

## 4. Риски миграции

| Риск | Митигация |
|------|-----------|
| Ненамеренное изменение поведения генерации | Наличие golden test / snapshot на prompt & cleaned response до и после извлечения |
| Потеря логирования полей | Сначала ввод LoggingPort, затем перенаправление, затем удаление старого кода |
| Дублирование кода во время параллельного сосуществования | План двухфазного включения: порт → адаптер → переключение → очистка |
| Тихие ошибки при адаптеризации Saiga | Временная метрика health-check на backend уровне |
| Утечка конфигураций через глобальные импорты | Инъекция конфигов в конструкторы адаптеров позднее |

## 5. Критерии завершения Phase 1 (после задач 8, 15)
- Файл `ports.py` присутствует, покрывает минимальные контракты.
- Brain (или временный фасад) использует BrainBackend через порт (внедрение по умолчанию GPT2Adapter).
- Prompt/Response ещё не вынесены — допустимо.
- Тест с MockBrainAdapter проходит (интеграционный минимальный цикл).

## 6. Незапускаемые действия (отложено)
- Удаление legacy runners (после Phase 4).
- Рефакторинг широких `except: pass` → локальные обработчики с уровнем логирования.
- Локализация prompt-инструкций.

## 7. Следующие немедленные шаги
1. (Задача 2 -> завершить) — текущий документ фиксирует состояние.
2. Старт Задачи 3/7: формализовать слои + подготовить mapping таблицу (можно расширить раздел 3).
3. Создать `ports.py` (Задача 8) — объявить Protocol без реализации.
4. Добавить README или удалить пустые каталоги (Задача 23) — после портов.

## 8. Примечания
- Удаление пока табу: только маркировка и документация.
- Поведение не должно измениться до завершения Phase 2.

---
(Документ создаётся как артефакт фиксации начальной точки перед последовательной миграцией к Hexagonal.)
