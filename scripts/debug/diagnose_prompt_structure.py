#!/usr/bin/env python3
"""
Диагностика структуры промпта и влияния памяти на ответы
"""
import sys
import os
sys.path.append("src")

def main():
    print("=== ДИАГНОСТИКА СТРУКТУРЫ ПРОМПТА ===\n")
    
    try:
        from src.core.saiga_backend import SaigaBrain
        from config import load_config
        
        # Инициализируем backend
        config = load_config()
        backend = SaigaBrain(config=config)
        
        # Тестовые данные как в реальном сценарии
        observation = "Ты в безопасном и спокойном месте. Уютная комната с камином.\nВоспитатель говорит: Что находится в этой комнате?"
        memory_context = """Я почувствовал радость, когда воспитатель похвалил мои ответы.
Я исследовал комнату, изучая каждый предмет внимательно.
Да, я чувствую радость. Похвала воспитателя - это очень важный момент для меня и он показал мне свою заботу к тому как я учись."""
        
        internal_state = {
            'trust': 0.5,
            'valence': 0.5,
            'curiosity': 0.8,
            'arousal': 0.2
        }
        
        # Создаем промпт
        prompt = backend._create_prompt(observation, memory_context, internal_state=internal_state)
        
        print("🔍 ПОЛНЫЙ ПРОМПТ:")
        print("=" * 80)
        print(prompt)
        print("=" * 80)
        
        print(f"\n📊 СТАТИСТИКА:")
        print(f"Длина observation: {len(observation)} символов")
        print(f"Длина memory_context: {len(memory_context)} символов")
        print(f"Длина полного промпта: {len(prompt)} символов")
        
        # Анализируем баланс
        lines = prompt.split('\n')
        memory_section = ""
        observation_section = ""
        in_memory = False
        in_observation = False
        
        for line in lines:
            if "Недавние события" in line:
                in_memory = True
                in_observation = False
            elif "Окружение и происходящее" in line:
                in_memory = False
                in_observation = True
            elif "Твоё внутреннее состояние" in line or "Ты - Онтоген" in line:
                in_memory = False
                in_observation = False
            elif in_memory:
                memory_section += line + "\n"
            elif in_observation:
                observation_section += line + "\n"
        
        print(f"\n📝 СЕКЦИЯ ПАМЯТИ ({len(memory_section)} символов):")
        print(f'"""{memory_section.strip()}"""')
        
        print(f"\n🎯 СЕКЦИЯ НАБЛЮДЕНИЯ ({len(observation_section)} символов):")
        print(f'"""{observation_section.strip()}"""')
        
        print(f"\n⚖️ БАЛАНС:")
        print(f"Память: {len(memory_section)} символов")
        print(f"Текущий контекст: {len(observation_section)} символов")
        print(f"Соотношение память/контекст: {len(memory_section)/len(observation_section):.2f}")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()