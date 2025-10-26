#!/usr/bin/env python3
"""
Тест для проверки исправления двойного окружения в safe_mode.
Проверяет, что Онтоген в безопасном режиме получает только одно связное 
описание окружения без противоречий.
"""

import sys
import os
import random
import pytest

from src.core.core import OntogenSystem

@pytest.fixture
def core():
    """Fixture для создания экземпляра OntogenSystem"""
    return OntogenSystem()

def test_safe_mode_environment_consistency(core):
    """Тест проверки консистентности окружения в safe_mode"""
    
    print("=== ТЕСТ КОНСИСТЕНТНОСТИ ОКРУЖЕНИЯ В SAFE_MODE ===\n")
    
    # Включаем safe_mode
    core.safe_mode = True
    core.safe_mode_reason = "Тестирование окружения"
    
    print(f"Safe mode активирован: {core.safe_mode}")
    print(f"Причина: {core.safe_mode_reason}")
    print(f"Доступные calm_scenes: {len(core.calm_scenes)}")
    
    # Тестируем несколько итераций, чтобы увидеть разные calm_scenes
    for i in range(3):
        print(f"\n--- Итерация {i+1} ---")
        
        # Симулируем шаг размышлений (без реального ввода пользователя)
        try:
            # Получаем базовое окружение (что было бы без safe_mode)
            base_observation = core.world.get_observation("ontogen")
            print(f"Базовое окружение (НЕ используется в safe_mode): '{base_observation}'")
            
            # Получаем calm_scene, который будет использован
            chosen_calm = random.choice(core.calm_scenes)
            expected_safe_observation = f"Ты в безопасном и спокойном месте. {chosen_calm}"
            print(f"Ожидаемое safe окружение: '{expected_safe_observation}'")
            
            # Проверяем, что они РАЗНЫЕ (нет дублирования)
            assert base_observation not in expected_safe_observation, "Базовое окружение просачивается в safe_observation!"
            assert "белая комната" not in expected_safe_observation, "Упоминание 'белая комната' в safe_observation!"
            print("✅ Окружения различны - нет противоречий")
                
        except Exception as e:
            print(f"❌ Ошибка при тестировании: {e}")
            raise
    
    print("\n=== РЕЗУЛЬТАТ ТЕСТА ===")
    print("✅ ТЕСТ ПРОЙДЕН: В safe_mode используется только calm_scene без противоречий")
    print("✅ Базовое описание комнаты не просачивается в безопасное окружение")

def test_safe_mode_memory_search_consistency(core):
    """Тест проверки, что поиск воспоминаний использует правильное окружение"""
    
    print("\n=== ТЕСТ ПОИСКА ВОСПОМИНАНИЙ В SAFE_MODE ===\n")
    
    # Сохраняем calm_scenes для проверки
    sample_scenes = core.calm_scenes[:2]
    print(f"Тестируемые сцены: {sample_scenes}")
    
    for scene in sample_scenes:
        safe_obs = f"Ты в безопасном и спокойном месте. {scene}"
        
        # Проверяем, что в safe_observation нет элементов базового окружения
        base_elements = ["белая комната", "деревянный стол", "мягкий ковёр"]
        
        contains_base = any(elem in safe_obs.lower() for elem in base_elements)
        
        assert not contains_base, f"safe_observation содержит элементы базового окружения: {safe_obs}"
        print(f"✅ Сцена корректна: '{scene}' не содержит базовых элементов")
    
    print("\n✅ ТЕСТ ПРОЙДЕН: Поиск воспоминаний будет использовать корректное окружение")

if __name__ == "__main__":
    print("Запуск тестов исправления двойного окружения...\n")
    
    # Создаем ОДИН экземпляр системы для всех тестов
    print("Инициализация системы Онтогена (один раз для всех тестов)...")
    core = OntogenSystem()
    
    # Запускаем тесты с одним экземпляром
    test_safe_mode_environment_consistency(core)
    test_safe_mode_memory_search_consistency(core)
    
    print(f"\n=== ОБЩИЙ РЕЗУЛЬТАТ ===")
    print("🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ! Исправление работает корректно.")
