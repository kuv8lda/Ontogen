Task Guard Mechanism
=====================

Цель: предотвратить случайное удаление существующих задач (tech debt / roadmap) при обновлении списка.

Компоненты (усиленная версия):
1. tasks_registry.json — канонический реестр (удаления через скрипты запрещены полностью).
2. tasks_history.jsonl — append-only журнал изменений (hash, counts, добавления / обновления).
3. update_tasks_registry.py — мёрдж новых задач:
   - добавляет/обновляет по id;
   - НЕ удаляет задачи (флаг удаления удалён);
   - запрещает пустой вход, если реестр непустой;
   - считает sha256 hash нормализованного списка.
4. validate_tasks_registry.py — строгая валидация: запрещает пропуски id, пустой список и (опционально) проверяет hash.

Базовый цикл (усилен):
1. Экспортируешь оперативный список задач в JSON (export_current_tasks.json).
2. (Рекомендуется) python devtools/validate_tasks_registry.py --proposed export_current_tasks.json
3. python devtools/update_tasks_registry.py --input export_current_tasks.json
4. Проверяешь diff: должны быть только добавления/обновления.
5. Коммит + push.

Pre-commit (опционально):
Добавить в .pre-commit-config.yaml (если появится) шаг, запускающий validate_tasks_registry.py с последним экспортом.

Будущее расширение:
- Автоматический экспорт из ассистента в файл.
- Хэш последней версии + журнал изменений.
- Отдельные поля приоритета/группы и тегирование.

Политика (обновлено):
- Скриптами запрещено любое удаление задач. Удаление делается только вручную владельцем репо (осознанная правка файла + код-ревью).
- Изменения статуса/описания допускаются; фиксируются в history агрегировано (сейчас без построчного diff).
- Идентификаторы не переиспользуются.
- Пустой входной список отклоняется, если в реестре уже есть ≥1 задача.
- Hash позволяет обнаружить «тихие» изменения порядка/содержимого.

Hash:
- Вычисляется как sha256(JSON нормализованного списка задач с сортировкой по id и compact separators).
- Хранится в поле `hash` + дублируется в событиях history.

History формат (JSONL):
```
{"ts":"UTC_ISO","action":"update","added_ids":[...],"updated_ids":null,"total":N,"hash":"...","prev_hash":"...","added_count":X,"updated_count":Y}
```
Пока фиксируем только агрегаты (без посрочного diff), можно расширить позже.

Валидация:
```
python devtools/validate_tasks_registry.py --proposed export_current_tasks.json
# c hash ожиданием (опционально)
python devtools/validate_tasks_registry.py --proposed export_current_tasks.json --expect-hash <hash>
```

Рекомендации по будущему расширению:
- Pre-commit hook вызывающий validate + сравнение hash.
- Добавление поля `priority`, `group`, `tags` без влияния на hash (или включить — решение отдельно).
- Расширенный diff в history (поле changed_fields по id).

Пример обновления:
python devtools/update_tasks_registry.py --input new_tasks.json

Удаление задачи (редкий случай): вручную отредактировать tasks_registry.json, затем отдельно обновить export и зафиксировать PR с пояснением.
