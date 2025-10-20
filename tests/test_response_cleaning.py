#!/usr/bin/env python3
"""
Быстрый тест очистки ответов от артефактов и копирования.
"""

import re

def test_clean_response():
    """Тестирует функцию очистки ответов."""
    
    def _clean_response(text: str) -> str:
        # Агрессивная очистка ответа от артефактов и копирования
        text = text.strip()
        
        # Убираем артефакты с именем модели
        text = re.sub(r'\b[Оо]нтоген\s+(ответил|сказал|говорит):\s*', '', text, flags=re.I)
        text = re.sub(r'^[Оо]нтоген:\s*', '', text)
        
        # Убираем повторяющиеся символы (больше 3 подряд) 
        text = re.sub(r'(.)\1{3,}', r'\1\1', text)
        
        # Убираем системные токены модели
        text = re.sub(r'<\|.*?\|>', '', text)
        text = re.sub(r'\[INST\]|\[\/INST\]', '', text)
        text = re.sub(r'###\s*(Instruction|Response|Assistant|User).*?###', '', text, flags=re.I)
        
        # Убираем контекстные служебные фразы
        for phrase in ["Воспоминания и контекст разговора:", "Сейчас происходит:", "[Шаг:", "ТВОЁ ТЕКУЩЕЕ СОСТОЯНИЕ:", "===="]:
            if phrase in text:
                parts = text.split(phrase)
                if len(parts) > 1:
                    text = parts[-1].strip()
        
        # Убираем прямые копии вопросов воспитателя
        if text.count('?') >= 2 and len(text) > 100:
            # Если есть несколько вопросительных знаков и текст длинный - возможно копия
            sentences = re.split(r'[.!?]+\s*', text)
            # Берем только первое предложение, если оно не является вопросом
            for sent in sentences:
                sent = sent.strip()
                if sent and not sent.endswith('?'):
                    text = sent
                    break
        
        # Убираем некорректные символы
        text = ''.join(c for c in text if ord(c) >= 32 or c in '\t\n\r')
        
        return text.strip()
    
    # Тестовые случаи
    test_cases = [
        ("Онтоген ответил: Я хорошо себя чувствую", "Я хорошо себя чувствую"),
        ("Ты действительно меня слышишь? Что ты знаешь о своём внутреннем состоянии и устройстве себя как проекта?", "Ты действительно меня слышишь"),
        ("Привет! Как дела?", "Привет! Как дела?"),
        ("Онтоген: Мне интересно с тобой общаться", "Мне интересно с тобой общаться"),
        ("[Шаг: s1-123] Сейчас происходит: Привет === Я рад тебя видеть!", "Я рад тебя видеть!")
    ]
    
    print("🧪 Тестирование очистки ответов от артефактов:")
    print("=" * 60)
    
    for i, (input_text, expected) in enumerate(test_cases, 1):
        result = _clean_response(input_text)
        status = "✅" if result == expected else "❌"
        
        print(f"\n{status} Тест {i}:")
        print(f"  Вход:     '{input_text}'")
        print(f"  Ожидаем:  '{expected}'")
        print(f"  Получили: '{result}'")
        
        if result != expected:
            print(f"  ⚠️ Несоответствие!")
    
    print("\n" + "=" * 60)
    print("✅ Тестирование завершено")

if __name__ == '__main__':
    test_clean_response()
