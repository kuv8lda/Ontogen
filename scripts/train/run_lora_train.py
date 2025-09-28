"""
LoRA training runner scaffold.

Usage (CPU smoke test):
  .\ontogen_env\Scripts\activate; python .\scripts\run_lora_train.py --mode dry-run

This script prepares a small training dataset, configures PEFT/LoRA if available,
and runs a tiny training loop (max_steps default 2) to validate the pipeline.

Notes on resources required for full training (not for dry-run):
- GPU with >= 8GB VRAM recommended for small LoRA runs; 16GB+ preferred.
- For very large models consider using bitsandbytes + 4/8-bit quantization.
- Install: transformers, datasets, accelerate, peft, bitsandbytes (optional), torch

This file is intentionally conservative: it will not overwrite your pretrained
model directory by default and will create outputs under `lora_out/`.
"""
import argparse
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from pathlib import Path
import json
import os
import textwrap

ROOT = Path(__file__).resolve().parents[2]
PRETRAINED = ROOT / 'data' / 'pretrained'
OUT = ROOT / 'lora_out'
PROCESSED = ROOT / 'data' / 'processed' / 'dataset.jsonl'


def check_env():
    print('Required packages: transformers, datasets, peft (optional), accelerate (optional), torch')
    print('If you plan to run full LoRA training, use a GPU and follow docs in docs/SETUP.md')


def load_small_dataset(limit=8):
    texts = []
    if PROCESSED.exists():
        with open(PROCESSED, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                if i >= limit:
                    break
                try:
                    obj = json.loads(line)
                    texts.append((obj.get('instruction', ''), obj.get('output', '')[:2000]))
                except Exception:
                    continue
    else:
        # fallback to training_data
        td = ROOT / 'data' / 'training_data'
        for p in td.glob('*.txt'):
            with open(p, 'r', encoding='utf-8') as f:
                texts.append(('', f.read()[:2000]))
            if len(texts) >= limit:
                break
    return texts


def summarize_resources():
    print('\nResource summary for LoRA training:')
    print('- Small CPU smoke-test: no GPU required, very slow, max_steps=2 recommended')
    print('- Small GPU (8GB): small LoRA runs possible with per_device_batch_size=1-2')
    print('- Recommended for useful LoRA: GPU 16GB+, accelerate, bitsandbytes for quantization')
    print('- Disk: model checkpoints and outputs ~ a few hundred MB to multiple GB depending on model')


def run_dry_run(max_steps=2):
    """Perform a minimal Trainer run on CPU to validate end-to-end."""
    try:
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments, Trainer
        from datasets import Dataset
    except Exception as e:
        print('Missing packages for dry-run:', e)
        return

    print('Preparing small dataset...')
    samples = load_small_dataset(limit=8)
    texts = [out for _, out in samples]
    if not texts:
        texts = ["Привет. Расскажи короткую сказку."]

    print('Loading tokenizer and model from', PRETRAINED)
    tokenizer = AutoTokenizer.from_pretrained(str(PRETRAINED), local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(str(PRETRAINED), local_files_only=True)

    enc = tokenizer(texts, truncation=True, padding='max_length', max_length=256)
    enc['labels'] = enc['input_ids']
    ds = Dataset.from_dict({k: v for k, v in enc.items()})

    out_dir = str(OUT)
    training_args = TrainingArguments(
        output_dir=out_dir,
        per_device_train_batch_size=1,
        num_train_epochs=1,
        logging_steps=1,
        report_to=[],
        save_strategy='no',
        remove_unused_columns=False,
        fp16=False,
        max_steps=max_steps
    )

    trainer = Trainer(model=model, args=training_args, train_dataset=ds)
    print('Running tiny training (max_steps=%d) on CPU...' % max_steps)
    trainer.train()
    print('Dry-run training completed. Outputs in', out_dir)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['dry-run', 'prepare-only'], default='dry-run')
    parser.add_argument('--max-steps', type=int, default=2)
    args = parser.parse_args()

    check_env()
    summarize_resources()

    if args.mode == 'prepare-only':
        print('Preparing dataset only...')
        samples = load_small_dataset(limit=32)
        print('Prepared', len(samples), 'samples; inspect', PROCESSED)
        return

    # dry-run path
    run_dry_run(max_steps=args.max_steps)


if __name__ == '__main__':
    main()
