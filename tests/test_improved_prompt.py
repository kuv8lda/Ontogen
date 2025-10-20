#!/usr/bin/env python3
"""
Быстрый тест улучшенного промпта для проверки контекстуальности ответов.
"""

def test_improved_prompt():
    """Тестирует улучшенный промпт на простом диалоге."""
    print("🧪 Тестирование улучшенного промпта...")
    
    try:
        from config import Config
        from src.core.brain import Brain
        from src.core.saiga_backend import SaigaBrain
        from src.core.memory import Memory
        
        # Инициализация
        config = Config()
        memory = Memory()
        brain = Brain()
        
        print("✅ Компоненты инициализированы")
        
        # Тестовые сценарии
        test_cases = [
            "Привет. Кто ты?",
            "Как дела?", 
            "Что ты думаешь о жизни?"
        ]
        
        print(f"\n🎯 Тестируем {len(test_cases)} сценариев:")
        print("=" * 50)
        
        for i, question in enumerate(test_cases, 1):
            print(f"\n💬 Тест {i}: {question}")
            print("-" * 30)
            
            try:
                # Генерируем ответ
                response = brain.think(question, "", internal_state={})
                print(f"🤖 Онтоген: {response}")
                
                # Проверяем, не повторяет ли вопрос
                if question.lower() in response.lower():
                    print("⚠️  ВНИМАНИЕ: Возможное повторение вопроса!")
                else:
                    print("✅ Контекстуальный ответ")
                    
            except Exception as e:
                print(f"❌ Ошибка генерации: {e}")
                
        print("\n" + "=" * 50)
        print("✅ Тестирование завершено!")
        
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    test_improved_prompt()
