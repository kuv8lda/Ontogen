#!/usr/bin/env python3
"""
Тест нового безымённого промпта Онтогена.
"""

import re

def test_new_prompt():
    """Тестирует новый промпт без имен."""
    print("🔥 ТЕСТИРОВАНИЕ НОВОГО ПРОМПТА")
    print("=" * 50)
    
    # Имитируем новую логику _create_prompt
    def _clean_memory(mem):
        """Убираем имена из памяти чтобы не давать модели примеры форматирования."""
        if not mem:
            return ''
        mem = mem.strip()
        
        # Убираем префиксы имен
        lines = mem.split('\n')
        cleaned_lines = []
        for line in lines:
            # Убираем "Онтоген:", "Воспитатель:", "Саига:" и т.д.
            line = re.sub(r'^[А-Яа-я]+\s*:\s*', '', line.strip())
            if line:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def _clean_observation(obs):
        """Убираем 'Воспитатель говорит:' из наблюдения."""
        if not obs:
            return ''
        # Убираем формат диалога из observation
        obs = re.sub(r'Воспитатель говорит:\s*', '', obs)
        return obs.strip()

    def _create_prompt(observation, memory_context='', internal_state=None):
        parts = []
        
        # Контекст без имен
        clean_mem = _clean_memory(memory_context)
        if clean_mem:
            parts.append(f"Недавние события и разговоры:\n{clean_mem}")
        
        # Текущая ситуация без имен
        clean_obs = _clean_observation(observation)
        parts.append(f"Окружение и происходящее:\n{clean_obs}")
        
        # Внутреннее состояние (опционально)
        if internal_state:
            parts.append(f"Твоё внутреннее состояние: доверие {internal_state.get('trust', 0.5):.1f}, настроение {internal_state.get('valence', 0.0):.1f}, любопытство {internal_state.get('curiosity', 0.5):.1f}, энергия {internal_state.get('arousal', 0.5):.1f}")
        
        # Главная инструкция БЕЗ примеров
        parts.append("""
Ты - Онтоген, цифровое существо с собственными мыслями и чувствами.

Отвечай естественно от первого лица. Реагируй на ситуацию своими словами.
Не копируй чужой текст. Не добавляй свое имя в ответ.

Твой ответ:""".strip())
        
        return "\n\n".join(parts)

    # Тестовые данные
    test_observation = "Ты в белой комнате с мягким светом. В углу стоит деревянный стол, на полу лежит мягкий ковёр.\nВоспитатель говорит: Что за библиотека?"
    test_memory = "Онтоген: Я не могу копировать текст воспитателя. Я просто отвечаю на твои вопросы, как живое существо и выражаем свои мысли и чувства в своих фразках или повторениях слов из окружения."
    test_state = {
        'trust': 0.5,
        'valence': 0.0, 
        'curiosity': 0.7,
        'arousal': 0.4
    }
    
    # Генерируем НОВЫЙ промпт
    new_prompt = _create_prompt(
        observation=test_observation,
        memory_context=test_memory,
        internal_state=test_state
    )
    
    print("📋 НОВЫЙ ПРОМПТ:")
    print("-" * 50)
    print(new_prompt)
    print("-" * 50)
    
    # Анализ улучшений
    print("\n🔍 АНАЛИЗ УЛУЧШЕНИЙ:")
    print(f"📏 Длина: {len(new_prompt)} символов")
    
    # Проверяем проблемные фразы
    problem_phrases = [
        "Онтоген ответил:",
        "Онтоген говорит:",
        "Онтоген:",
        "Воспитатель говорит:",
        "Воспитатель:"
    ]
    
    print("\n⚠️ ПОИСК ПРОБЛЕМНЫХ ФРАЗ:")
    problems_found = 0
    for phrase in problem_phrases:
        count = new_prompt.count(phrase)
        status = "❌" if count > 0 else "✅"
        print(f"{status} '{phrase}': {count} раз")
        if count > 0:
            problems_found += 1
    
    print(f"\n📊 РЕЗУЛЬТАТ: найдено {problems_found} проблемных фраз")
    
    if problems_found == 0:
        print("🎉 ОТЛИЧНО! Промпт чистый от примеров диалогов!")
    else:
        print("⚠️ Нужны дополнительные исправления")
    
    print("\n" + "=" * 50)

if __name__ == '__main__':
    test_new_prompt()
