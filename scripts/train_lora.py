"""Detailed LoRA training helper and safe command templates.

This file is intentionally non-executable: it prints recommended commands for
different environments. Edit them according to your hardware.
"""

import textwrap

TEMPLATES = {
  'small-cpu-test': textwrap.dedent('''
    # Small smoke test on CPU (very few steps)
    python run_clm.py \
      --model_name_or_path data/pretrained \
      --train_file data/processed/dataset.jsonl \
      --do_train \
      --per_device_train_batch_size 1 \
      --max_steps 10 \
      --output_dir ./lora_test
  '''),
  'single-gpu': textwrap.dedent('''
    # Single GPU LoRA training (example)
    accelerate launch run_clm.py \
      --model_name_or_path data/pretrained \
      --train_file data/processed/dataset.jsonl \
      --do_train \
      --per_device_train_batch_size 2 \
      --learning_rate 2e-4 \
      --num_train_epochs 1 \
      --output_dir ./lora_out
  '''),
  'peft-example': textwrap.dedent('''
    # If using PEFT API directly, follow PEFT docs and pass peft_config
    # See: https://github.com/huggingface/peft
  '''),
}


if __name__ == '__main__':
  print('LoRA training templates (edit for your environment):\n')
  for k, v in TEMPLATES.items():
    print('---', k, '---')
    print(v)
