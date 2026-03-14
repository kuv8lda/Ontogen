#!/usr/bin/env python3
"""
Исправление проблем динамики:
1. Trust ≈ Valence (слишком похожие обновления)
2. Однонаправленное изменение параметров
"""

import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.core.core import OntogenSystem

def patch_dynamics(system):
    """Патчит динамику для более реалистичного поведения."""
    
    # Сохраняем оригинальный метод
    original_update = system._update_internal_state
    
    def patched_update(observation, response, result):
        """Улучшенная динамика с разделением trust/valence."""
        
        # Вызываем оригинальный метод
        original_update(observation, response, result)
        
        # ИСПРАВЛЕНИЕ 1: Разделяем trust и valence
        # Trust больше зависит от долгосрочных отношений
        # Valence больше зависит от текущего настроения
        
        trust = float(system.internal_state.get('trust', 0.5))
        valence = float(system.internal_state.get('valence', 0.5))
        
        # Trust: медленные изменения, стабильность
        trust_target = 0.5  # нейтральное доверие
        trust_decay = 0.995  # очень медленный возврат к нейтральному
        system.internal_state['trust'] = trust * trust_decay + trust_target * (1 - trust_decay)
        
        # Valence: быстрые изменения, эмоциональность
        valence_decay = 0.98  # быстрый возврат к нейтральному
        valence_target = 0.5 + (trust - 0.5) * 0.2  # слабая связь с trust
        system.internal_state['valence'] = valence * valence_decay + valence_target * (1 - valence_decay)
        
        # ИСПРАВЛЕНИЕ 2: Добавляем естественные колебания
        import random
        noise_scale = 0.02
        
        for key in ['trust', 'valence', 'curiosity']:
            if key in system.internal_state:
                noise = (random.random() - 0.5) * noise_scale
                system.internal_state[key] += noise
        
        # ИСПРАВЛЕНИЕ 3: Противодействующие силы
        curiosity = float(system.internal_state.get('curiosity', 0.5))
        
        # Высокое любопытство снижает доверие (риск)
        if curiosity > 0.7:
            system.internal_state['trust'] *= 0.99
        
        # Низкое доверие повышает любопытство (поиск альтернатив)
        if trust < 0.3:
            system.internal_state['curiosity'] = min(1.0, curiosity + 0.01)
        
        # Применяем мягкие границы
        from src.core.emotional_bounds import soft_bound
        for key in ['trust', 'valence', 'curiosity']:
            if key in system.internal_state:
                system.internal_state[key] = soft_bound(system.internal_state[key])
    
    # Заменяем метод
    system._update_internal_state = patched_update
    print("Динамика исправлена: trust/valence разделены, добавлены противодействующие силы")

def main():
    """Демонстрация исправленной динамики."""
    print("Тестирование исправленной динамики...")
    
    system = OntogenSystem()
    patch_dynamics(system)
    
    # Тестируем несколько циклов
    for i in range(10):
        print(f"\n--- Цикл {i+1} ---")
        
        # Симулируем различные входы
        observations = [
            "Воспитатель говорит: Молодец!",
            "Я вижу новый предмет на столе.",
            "Воспитатель говорит: Это неправильно.",
            "Тихая комната, ничего не происходит.",
        ]
        
        obs = observations[i % len(observations)]
        response = f"Ответ {i+1}"
        
        # Сохраняем состояние до
        before = dict(system.internal_state)
        
        # Обновляем
        system._update_internal_state(obs, response, {})
        
        # Показываем изменения
        print(f"Наблюдение: {obs}")
        print(f"Trust: {before['trust']:.3f} -> {system.internal_state['trust']:.3f}")
        print(f"Valence: {before['valence']:.3f} -> {system.internal_state['valence']:.3f}")
        print(f"Curiosity: {before['curiosity']:.3f} -> {system.internal_state['curiosity']:.3f}")
        
        # Проверяем корреляцию
        trust_change = system.internal_state['trust'] - before['trust']
        valence_change = system.internal_state['valence'] - before['valence']
        print(f"Изменения: trust={trust_change:+.4f}, valence={valence_change:+.4f}")

if __name__ == "__main__":
    main()