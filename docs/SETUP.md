# SETUP и инструкция по LoRA

Коротко: этот документ помогает подготовить окружение, собрать данные для LoRA и запустить минимально-инвазивную адаптацию модели с помощью PEFT (LoRA).

Важно: не закладывайте большие бинарные файлы в git (см. `.gitignore`). Используйте Git LFS или внешнее хранение для моделей и баз памяти.

## 1) Окружение

- Python 3.10+ в virtualenv. В проекте уже присутствует `ontogen_env` — используйте его или создайте новое:

```powershell
python -m venv ontogen_env
.\ontogen_env\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

Если планируете тренировать LoRA на GPU, установите `accelerate`, `transformers`, `peft`, `datasets` и (по желанию) `bitsandbytes`.

Пример:

```powershell
pip install transformers accelerate datasets peft tokenizers sentencepiece
# для low-memory GPU (опционально):
pip install bitsandbytes
```

## 2) Структура данных

- Исходные тексты: `data/training_data/*.txt`.
- Подготовленный датасет (JSONL) — `data/processed/dataset.jsonl` (скрипт `scripts/prepare_lora_data.py` создаст его).

Формат JSONL: каждый объект должен содержать поля `instruction`/`input`/`output` или хотя бы `output` с текстом для обучения.

## 3) Подготовка небольшого экспериментального набора

1. Запустите сборщик:

```powershell
python .\scripts\prepare_lora_data.py
```

2. Проверьте `data/processed/dataset.jsonl`. Для быстрого теста достаточно 100-1000 коротких примеров.

3. Разбейте данные (если нужно) на train/valid вручную или с помощью `datasets`.

## 4) Команды для LoRA (PEFT) — рекомендуемый, безопасный путь

Ниже — минимально-инвазивные команды. Они не меняют исходную модель — создают LoRA патч в `output_dir`.

A) Использовать официальный `transformers` example (run_clm) + PEFT wrapper:

```powershell
# Убедитесь, что у вас есть скрипт run_clm.py (в примерах transformers) или используйте huggingface/transformers/examples
# Примерный шаблон (запуск от имени bash / WSL / PowerShell адаптировать):
python run_clm.py \
  --model_name_or_path data/pretrained \
  --train_file data/processed/dataset.jsonl \
  --do_train \
  --per_device_train_batch_size 1 \
  --learning_rate 2e-4 \
  --num_train_epochs 1 \
  --output_dir ./lora_out \
  --use_peft True

# После этого в ./lora_out будут сохранены веса/патчи LoRA
```

B) Пример с `peft` CLI/скриптом (рекомендуется читать документацию PEFT):

```powershell
# Установка
pip install peft

# Примерно (псевдокоманда):
python train_peft.py --model_name_or_path data/pretrained --train_file data/processed/dataset.jsonl --output_dir ./lora_out --per_device_train_batch_size 2 --num_train_epochs 1
```

C) Быстрый тест на CPU (очень маленький набор, 1-2 шага) — для проверки конвейера:

```powershell
# уменьшите batch/steps для CPU
python run_clm.py --model_name_or_path data/pretrained --train_file data/processed/dataset.jsonl --do_train --per_device_train_batch_size 1 --max_steps 10 --output_dir ./lora_test
```

## 5) Проверка и применение LoRA

- LoRA-патч обычно сохраняется отдельно; при инференсе вы можете загрузить базовую модель и применить LoRA адаптеры.
- Тестируйте A/B: base model vs base+LoRA на одном и том же промпте, собирайте raw и cleaned outputs.

## 6) Замена модели на Saiga-7M (тестовая смена)

Шаги перед сменой:
- Убедиться, что у вас локально есть модель Saiga (в `data/pretrained` или скачивайте в `data/models/saiga-7m`).
- Проверить токенайзер (часто тот же формат, но проверьте `tokenizer_config.json` и `vocab.json`).

Чтобы временно использовать Saiga, в `run_ontogen.py` или при инициализации `Brain` укажите `pretrained_path='data/models/saiga-7m'`.

Примечание: после смены модели убедитесь, что generation params и tokenization корректны.

## 7) Риски и рекомендации

- Всегда делайте snapshot памяти перед экспериментами (`scripts/snapshot_memory.py`).
- Для LoRA нужен GPU для адекватной скорости; CPU — только для smoke тестов.
- Не пушьте модели в git, используйте LFS/облако.

## 8) Как сообщить о результатах

- Собирайте для каждого эксперимента: конфигурацию генерации, примеры промптов, raw output, cleaned output и метрики (если есть).
- Храните результаты в `docs/experiments/`.

---
Если хотите, я могу создать файл с готовыми командами под вашу конфигурацию GPU или подготовить `train_peft.py` minimal script, который можно запустить локально.

## 9) Новая структура скриптов (реорганизация)

- `scripts/diagnostics/` — единый набор утилит для анализа памяти и диагностики (summary, detailed, suggest).
- `src/tools/memory_maintenance.py` — объединённые maintenance команды: backup, clean, archive, health (dry-run по умолчанию).
- `scripts/train/` — тренировочные скрипты и LoRA-runner (см. `scripts/run_lora_train.py`).

Я переместил устаревшие однофайловые утилиты в `backups/legacy/` для сохранения истории. Это не влияет на работу основного кода.
