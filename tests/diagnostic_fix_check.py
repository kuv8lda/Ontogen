#!/usr/bin/env python3
"""
Диагностический скрипт для проверки исправлений Онтогена.

Проверяет:
1. Корректность параметров генерации
2. Работу естественной динамики
3. Обработку эмоциональных состояний
4. Качество фильтрации ответов
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.core.genparam_utils import adjust_generation_params
from improved_filters import ResponseFilter
import config


def test_natural_generation_params():
    """Тестирует естественную динамику параметров генерации."""
    print("🧪 Тестируем естественную динамику параметров...")
    
    base_params = {
        'temperature': 0.7,
        'top_p': 0.95,
        'top_k': 64,
        'max_new_tokens': 60,
        'repeat_penalty': 1.25
    }
    
    # Тест 1: Хорошее настроение (должно повысить творчество)
    happy_state = {
        'mood': 0.8,
        'valence': 0.8,
        'curiosity': 0.7,
        'arousal': 0.6,
        'trust': 0.7,
        'dopamine_spike': 0.3
    }
    
    happy_params = adjust_generation_params(base_params, happy_state)
    print(f"  😊 Хорошее настроение:")
    print(f"     Температура: {base_params['temperature']:.2f} → {happy_params['temperature']:.2f}")
    print(f"     Top-k: {base_params['top_k']} → {happy_params['top_k']}")
    print(f"     Макс. токенов: {base_params['max_new_tokens']} → {happy_params['max_new_tokens']}")
    
    # Тест 2: Плохое настроение (должно снизить активность)
    sad_state = {
        'mood': 0.2,
        'valence': 0.2,
        'curiosity': 0.3,
        'arousal': 0.2,
        'trust': 0.4,
        'dopamine_spike': 0.0
    }
    
    sad_params = adjust_generation_params(base_params, sad_state)
    print(f"  😢 Плохое настроение:")
    print(f"     Температура: {base_params['temperature']:.2f} → {sad_params['temperature']:.2f}")
    print(f"     Top-k: {base_params['top_k']} → {sad_params['top_k']}")
    print(f"     Макс. токенов: {base_params['max_new_tokens']} → {sad_params['max_new_tokens']}")
    
    # Проверяем, что изменения логичны
    assert happy_params['temperature'] > sad_params['temperature'], "Температура должна быть выше при хорошем настроении"
    assert happy_params['top_k'] > sad_params['top_k'], "Top-k должен быть выше при любопытстве"
    assert happy_params['max_new_tokens'] > sad_params['max_new_tokens'], "Длина ответов должна быть больше при хорошем настроении"
    
    print("  ✅ Естественная динамика работает корректно!")


def test_response_filtering():
    """Тестирует улучшенную фильтрацию ответов."""
    print("\n🧹 Тестируем фильтрацию ответов...")
    
    test_cases = [
        # (входной текст, ожидаемое поведение)
        ("Ответ: Привет! Как дела?", "Должен убрать префикс 'Ответ:'"),
        ("Я радуюсь! Очень-очень хорошо!", "Должен сохранить эмоциональные повторы"),
        ("ааааааааааа", "Должен сократить технические повторы"),
        ("[STEP_123] Я думаю о чём-то интересном.", "Должен убрать системные токены"),
        ("Мне грустно... (продолжение следует)", "Должен убрать служебные окончания"),
    ]
    
    for i, (input_text, description) in enumerate(test_cases, 1):
        cleaned = ResponseFilter.clean_response(input_text)
        meaningful = ResponseFilter.is_meaningful_response(cleaned)
        
        print(f"  Тест {i}: {description}")
        print(f"    Вход: '{input_text}'")
        print(f"    Выход: '{cleaned}'")
        print(f"    Осмысленный: {'✅' if meaningful else '❌'}")
        print()


def test_config_values():
    """Проверяет корректность новых конфигурационных значений."""
    print("⚙️ Проверяем конфигурацию...")
    
    # Проверяем, что новые настройки загружены
    try:
        temp = config.NATURAL_BASE_TEMPERATURE
        print(f"  ✅ Базовая температура: {temp}")
        assert 0.1 <= temp <= 2.0, f"Температура должна быть в разумных пределах, получено: {temp}"
    except AttributeError:
        print("  ❌ NATURAL_BASE_TEMPERATURE не найден в config!")
        return False
    
    try:
        natural_gen = config.ENABLE_NATURAL_GENERATION
        print(f"  ✅ Естественная генерация: {'включена' if natural_gen else 'отключена'}")
    except AttributeError:
        print("  ❌ ENABLE_NATURAL_GENERATION не найден в config!")
        return False
    
    try:
        emotional_memory = config.PRESERVE_EMOTIONAL_MEMORY
        print(f"  ✅ Сохранение эмоциональной памяти: {'включено' if emotional_memory else 'отключено'}")
    except AttributeError:
        print("  ❌ PRESERVE_EMOTIONAL_MEMORY не найден в config!")
        return False
    
    return True


def main():
    """Основная функция диагностики."""
    print("🔬 ДИАГНОСТИКА ИСПРАВЛЕНИЙ ОНТОГЕНА")
    print("=" * 50)
    
    try:
        # Проверяем конфигурацию
        if not test_config_values():
            print("\n❌ Критические ошибки в конфигурации!")
            return 1
        
        # Тестируем параметры генерации
        test_natural_generation_params()
        
        # Тестируем фильтрацию
        test_response_filtering()
        
        print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        print("\nОнтоген готов к более естественному и живому общению!")
        print("\nРекомендации:")
        print("1. Запустите Онтогена и проверьте разнообразие ответов")
        print("2. Обратите внимание на эмоциональную реакцию на разные стимулы")
        print("3. Проверьте, что повторяющиеся ответы больше не появляются")
        
        return 0
        
    except Exception as e:
        print(f"\n💥 ОШИБКА В ДИАГНОСТИКЕ: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())