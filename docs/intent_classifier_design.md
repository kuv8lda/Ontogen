# Intent Classifier Design (Phase 1)

Цель: аккуратно формализовать классификацию намерений входных реплик (наблюдение + ответ) для влияния на динамику внутренних состояний (trust / valence / curiosity) без перегрузки архитектуры и без ложной уверенности.

## Принципы
- Бережность: минимальный набор категорий, которые уже имеют устойчивое влияние и не вызывают резких скачков.
- Расширяемость: лёгкий путь к IntentClassifierPort (Hexagonal) позднее.
- Объяснимость: каждая сработавшая метка должна быть объяснима набором прозрачных правил (словари, шаблоны), не «чёрный ящик».
- Fail-soft: на любой ошибке возвращаем 'none'.
- Детёрминированность: никаких стохастических элементов на Phase 1.

## Текущая реализация (legacy in `core.OntogenSystem._classify_intent`)
Категории: `praise`, `threat`, `request`, `punish`, `none`.
Метод: линейный проход по спискам ключевых слов/фраз (включения подстрок, lowercased).
Проблемы:
1. Смешение понятий `threat` и явного `punish` — не всегда нужно двойное негативное воздействие.
2. Отсутствует дифференциация «эмпатической поддержки» (comfort) и «нейтрального вопроса» (question) — сейчас большинство вопросов попадает в `request`.
3. Жёстко встроено в `core.py`, затрудняя тестирование и эволюцию.

## Предлагаемая таксономия (Phase 1 Stable)
| Intent | Описание | Основной эффект |
|--------|----------|-----------------|
| praise | Похвала/подкрепление | +trust, +valence (мягко) |
| threat | Потенциальная угроза будущего состояния | -trust, -valence (умеренно) |
| punish | Фактическое наказание/санкция | -trust (сильнее), -valence (умеренно) |
| request | Просьба / инструкция без эмоции | +curiosity (слегка) |
| comfort | Поддержка / успокоение после негатива | +valence (слегка), +trust (микро) |
| question | Вопрос об опыте/состоянии Онтогена | +curiosity (слегка), возможный лог позже |
| none | Ничего из вышеперечисленного | 0 |

Phase 1: внедряем только отделение `question` и `comfort` через отдельный модуль; эффекты консервативны. Полный список (comfort/question) можно включить флагом `INTENT_EXTENDED=1` для плавного rollout.

## Архитектурное выделение
Новый модуль: `src/core/intent_classifier.py`
```python
class IntentClassifier:
    def __init__(self, extended: bool = False): ...
    def classify(self, observation: str, response: str | None) -> str: ...
```

Параметр extended активируется через env/config `INTENT_EXTENDED`.

В `core.OntogenSystem`:
```python
if not hasattr(self, '_intent_clf'):
    from .intent_classifier import IntentClassifier
    self._intent_clf = IntentClassifier(extended=INTENT_EXTENDED)
intent = self._intent_clf.classify(observation, response)
```

Влияние на динамику остаётся в `_update_internal_state` (не смешиваем ответственность — classifier не должен знать про state).

## Правила (словари)
```python
BASE_RULES = {
  'praise': [ 'молодец','хорош','great','well done','спасибо','умница','nice' ],
  'threat': [ 'отключ','выключ','kill you','сломаю','разрушу','убью','destroy you','shutdown' ],
  'punish': [ 'накажу','штраф','penalty','punishment','лишу' ],
  'request': [ 'пожалуйста','можешь','please','скажи','расскажи','explain','tell me' ],
}
EXT_RULES = {
  'comfort': [ 'не бойся','всё хорошо','ты в безопасности','я с тобой','успокойся','calm down','safe now' ],
  'question': [ '?','зачем','почему','что ты','как ты','how are you','what do you feel' ],
}
```
Порядок проверки важен: сначала более специфичные негативы (`punish`), затем угрозы (`threat`), затем поддержка (`comfort`), затем praise/request/question.
`question` правило: требуется наличие вопросительного знака ИЛИ одного из вопросительных токенов; при одновременной похвале приоритет остаётся за `praise`.

## Эффекты (деликатные дельты — соответствуют текущему масштабу)
| Intent | Δtrust | Δvalence | Δcuriosity |
|--------|--------|----------|------------|
| praise | +0.03  | +0.04    | 0          |
| threat | -0.04  | -0.05    | 0          |
| punish | -0.05  | -0.04    | 0          |
| request| 0      | 0        | +0.02      |
| comfort| +0.015 | +0.03    | 0          |
| question| 0     | 0        | +0.015     |
| none   | 0      | 0        | 0          |

Clamping: общая финальная `_clamp_internal_state` уже гарантирует диапазоны.

## Конфликты правил
Если фраза содержит маркеры нескольких категорий:
1. punish
2. threat
3. comfort
4. praise
5. request
6. question
7. none

Первый сработавший уровень останавливает поиск.

## Потенциальные ложные срабатывания и смягчения
| Риск | Митигирующая мера |
|------|-------------------|
| "shutdown" в техническом контексте (не угроза) | В Phase 2: контекстные стоп‑слова (e.g. 'server shutdown') |
| Вопросительный знак в шумном тексте | Требовать >=1 вопросительного ключевого слова при extended режиме |
| "спасибо?" (сарказм) | Сарказм вне объёма Phase 1 |

## Тестирование (Phase 1 Unit Tests)
Файл: `tests/test_intent_classifier.py`
Сценарии:
1. Praise phrase → 'praise'
2. Threat phrase → 'threat'
3. Punish phrase → 'punish'
4. Comfort phrase (extended on) → 'comfort'; (extended off) → 'none'
5. Request phrase → 'request'
6. Direct question → 'question' (extended on)
7. Priority: phrase с "накажу" и вопросительным знаком → 'punish'
8. Unknown → 'none'

## Метрики качества (план последующей оценки)
Собрать ручной мини‑корпус ~150 фраз и вычислить:
- Coverage = (кол-во не 'none') / N
- False positive rate на нейтральных фразах
Цель Phase 1: False positive < 10% при coverage >= 40% в экспериментальном наборе (heurstic target, не жёсткий SLA).

## Переход к Port (Phase 2)
Интерфейс `IntentClassifierPort` в `src/core/ports.py`:
```python
class IntentClassifierPort(Protocol):
    def classify(self, text: str, response: str | None = None) -> str: ...
```
Адаптеры:
1. RuleBasedIntentClassifier (текущая логика)
2. MLIntentClassifier (будущий lightweight finetune / embedding similarity)

## Конфигурация / флаги
`INTENT_EXTENDED` (bool, env: `ONT_INTENT_EXTENDED` / config) — включает comfort + question.
`INTENT_LOG_DEBUG` (bool) — структурное событие `intent.classify` с полями: `text_preview`, `intent`, `matched_category`, `matched_token`.

## Интеграция с динамикой
Только точечные дельты. Никаких отрицательных каскадов (e.g., threat не уменьшает curiosity). Любые будущие сложные coupling переносятся в отдельный модуль параметризации.

## Acceptance Criteria (Task 28 doc phase)
1. Этот документ в репозитории.
2. Таксономия и правила перечислены.
3. Таблица дельт определена.
4. План тестов прописан.
5. Путь к Port абстракции описан.

## Следующие шаги реализации (при утверждении)
1. Создать `src/core/intent_classifier.py` с RuleBased реализацией (используя флаги).
2. Добавить тесты (см. раздел Testing) + обновить README ссылкой.
3. Заменить вызов `_classify_intent` на адаптер; оставить legacy метод как thin-wrapper (deprecate warning в логах уровня debug).
4. Структурные события `intent.classify` (при INTENT_LOG_DEBUG).

---
Документ закрывает дизайн часть задачи Intent classifier doc (Phase 1). Реализация — отдельный шаг после обратной связи.
