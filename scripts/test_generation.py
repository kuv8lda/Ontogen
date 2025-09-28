"""
Простой тест генерации для сравнения raw vs cleaned output.
Запускает `Brain` из `src/core/brain.py` и печатает raw затем cleaned.
"""
import os
import sys

# Ensure project root is on sys.path so imports like `src.core` work when
# running this script directly.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
# Also add src/core to path so modules that import local names (e.g. improved_filters)
SRC_CORE = os.path.join(ROOT, 'src', 'core')
if SRC_CORE not in sys.path:
    sys.path.insert(0, SRC_CORE)

from src.core.brain import Brain


if __name__ == '__main__':
    b = Brain(pretrained_path='data/pretrained')
    prompt = 'Тест: расскажи коротко сказку про конька-горбунка.'
    raw = b.think(prompt, '')
    print('Result:\n', raw)
