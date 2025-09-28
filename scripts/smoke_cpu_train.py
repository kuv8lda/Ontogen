"""
Минимально-инвазивный smoke-test обучения на CPU.
- Берёт маленький набор текстов (data/processed/dataset.jsonl или несколько файлов из data/training_data)
- Токенизирует и запускает Trainer на несколько шагов (по умолчанию max_steps=2)
- Не сохраняет чекпойнты (save_strategy='no') и не перезаписывает ваши большие файлы
- После тренировки генерирует пример до/после и выводит результат

Запуск:
    .\ontogen_env\Scripts\activate
    python .\scripts\smoke_cpu_train.py

ОСТОРОЖНО: выполняет обновление модели в памяти; при желании модель можно перезагрузить из диска.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from pathlib import Path
import os
import json
import random

ROOT = Path(__file__).resolve().parent.parent
PRETRAINED = ROOT / 'data' / 'pretrained'
PROCESSED = ROOT / 'data' / 'processed' / 'dataset.jsonl'
TRAIN_SRC = ROOT / 'data' / 'training_data'

# Import heavy libs lazily
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, Trainer, TrainingArguments
from datasets import Dataset


def load_texts(limit=10):
    texts = []
    if PROCESSED.exists():
        with open(PROCESSED, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                if i >= limit:
                    break
                try:
                    obj = json.loads(line)
                    texts.append(obj.get('output') or obj.get('text') or '')
                except Exception:
                    continue
    else:
        for p in TRAIN_SRC.glob('*.txt'):
            with open(p, 'r', encoding='utf-8') as f:
                texts.append(f.read()[:2000])
            if len(texts) >= limit:
                break
    if not texts:
        texts = ["Привет. Расскажи короткую похвальную сказку."]
    return texts


def tokenize_texts(tokenizer, texts, max_length=256):
    enc = tokenizer(texts, truncation=True, padding='max_length', max_length=max_length)
    return enc


if __name__ == '__main__':
    print('Smoke CPU LoRA test: preparing small dataset...')
    texts = load_texts(limit=8)
    print('Loaded', len(texts), 'samples')

    print('Loading tokenizer and model from', PRETRAINED)
    tokenizer = AutoTokenizer.from_pretrained(str(PRETRAINED), local_files_only=True)
    # Ensure pad token is set (some tokenizers use eos as pad) to avoid warnings
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(str(PRETRAINED), local_files_only=True)
    model.eval()

    # Sample prompt for before/after generation
    prompt = texts[0][:200]
    inputs = tokenizer(prompt, return_tensors='pt')
    print('\nGeneration before training:')
    with torch.no_grad():
        out = model.generate(inputs.input_ids, max_new_tokens=40, pad_token_id=tokenizer.eos_token_id)
        print(tokenizer.decode(out[0], skip_special_tokens=True))

    # Prepare dataset
    enc = tokenize_texts(tokenizer, texts)
    # Trainer expects labels for causal LM; set labels = input_ids
    if 'input_ids' in enc:
        enc['labels'] = enc['input_ids']
    ds = Dataset.from_dict({k: v for k, v in enc.items()})

    # TrainingArguments: very small run on CPU
    out_dir = str(ROOT / 'lora_smoke_out')
    training_args = TrainingArguments(
        output_dir=out_dir,
        per_device_train_batch_size=1,
        num_train_epochs=1,
        logging_steps=1,
        report_to=[],
        save_strategy='no',
        remove_unused_columns=False,
        fp16=False,
        max_steps=2
    )

    def collate_fn(batch):
        return {k: torch.tensor([b[i] for b in batch]) for i, k in enumerate(batch[0].keys())}

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=ds,
    )

    print('\nStarting tiny training (max_steps=2) on CPU...')
    try:
        trainer.train()
    except Exception as e:
        print('Training failed:', e)

    print('\nGeneration after training:')
    with torch.no_grad():
        out = model.generate(inputs.input_ids, max_new_tokens=40, pad_token_id=tokenizer.eos_token_id)
        print(tokenizer.decode(out[0], skip_special_tokens=True))

    print('\nSmoke test finished. Note: model in memory was modified; to restore, reload from disk.')
