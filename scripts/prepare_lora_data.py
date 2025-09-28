"""
Скрипт для подготовки данных в формате JSONL для LoRA/PEFT тренировок.
Не изменяет текущие данные автоматически — требует ручной проверки и запуска.

Выход: dataset.jsonl в папке data/processed/
"""
import os
import json

ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = os.path.join(ROOT, 'data', 'training_data')
OUT_DIR = os.path.join(ROOT, 'data', 'processed')

EXAMPLE_PROMPT = "Q: {instruction}\nA:"


def gather_texts():
    texts = []
    for fname in os.listdir(SRC):
        path = os.path.join(SRC, fname)
        if os.path.isfile(path) and path.endswith('.txt'):
            with open(path, 'r', encoding='utf-8') as f:
                texts.append(f.read())
    return texts


def prepare_jsonl(texts):
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, 'dataset.jsonl')
    with open(out_path, 'w', encoding='utf-8') as out:
        for t in texts:
            # простая разметка — пригодится для дальнейшей ручной фильтрации
            obj = {
                'instruction': 'Перепиши/адаптируй текст в простом и понятном стиле',
                'input': '',
                'output': t[:2000]
            }
            out.write(json.dumps(obj, ensure_ascii=False) + '\n')
    print('Prepared dataset:', out_path)


if __name__ == '__main__':
    texts = gather_texts()
    if not texts:
        print('No training texts found in', SRC)
    else:
        prepare_jsonl(texts)
