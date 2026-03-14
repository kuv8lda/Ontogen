"""Диагностика проблемы продолжения диалога.

Анализирует логи и выводит:
- Частоту проблемы
- Типы продолжений
- Корреляцию с параметрами генерации
- Примеры проблемных ответов
"""

import json
import sys
from pathlib import Path
from collections import Counter, defaultdict

def analyze_logs(log_path: Path):
    """Анализирует логи на предмет продолжений диалога."""
    
    continuations = []
    generation_params = []
    
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                if 'model.dialogue_continuation' in line:
                    data = json.loads(line)
                    continuations.append(data)
                elif 'metrics.generation.detail' in line:
                    data = json.loads(line)
                    generation_params.append(data)
            except:
                continue
    
    if not continuations:
        print("✅ Проблема НЕ обнаружена в логах")
        return
    
    print(f"🔴 ПРОБЛЕМА ОБНАРУЖЕНА: {len(continuations)} случаев")
    print()
    
    # Статистика по типам
    types = Counter(c.get('type') for c in continuations)
    print("Типы продолжений:")
    for typ, count in types.most_common():
        print(f"  {typ}: {count}")
    print()
    
    # Средняя длина обрезанного текста
    truncated = [c.get('truncated_chars', 0) for c in continuations]
    avg_truncated = sum(truncated) / len(truncated) if truncated else 0
    print(f"Средняя длина обрезанного текста: {avg_truncated:.1f} символов")
    print()
    
    # Корреляция с температурой
    if generation_params:
        temps = [p.get('gen_params', {}).get('temperature', 0) for p in generation_params[-len(continuations):]]
        avg_temp = sum(temps) / len(temps) if temps else 0
        print(f"Средняя температура: {avg_temp:.3f}")
        print()
    
    # Последние 3 примера
    print("Последние примеры:")
    for i, cont in enumerate(continuations[-3:], 1):
        print(f"\n{i}. Тип: {cont.get('type')}")
        print(f"   Обрезано: {cont.get('truncated_chars')} символов")
        print(f"   Частота: {cont.get('rate', 0):.1%}")

def main():
    log_path = Path('logs/latest.log')
    
    if not log_path.exists():
        print(f"❌ Лог не найден: {log_path}")
        sys.exit(1)
    
    print("=" * 60)
    print("ДИАГНОСТИКА ПРОДОЛЖЕНИЯ ДИАЛОГА")
    print("=" * 60)
    print()
    
    analyze_logs(log_path)
    
    print()
    print("=" * 60)
    print("РЕКОМЕНДАЦИИ:")
    print("=" * 60)
    print()
    print("1. Проверить промпт - возможно модель видит примеры диалогов")
    print("2. Снизить temperature если > 1.0")
    print("3. Добавить stop tokens: ['\\nВоспитатель:', '\\nОнтоген:']")
    print("4. Проверить датасет обучения модели")

if __name__ == '__main__':
    main()
