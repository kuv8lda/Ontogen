#!/usr/bin/env python3
"""
Диагностика промпта - выводим точное содержимое промпта для анализа.
"""

import sys
import os

# Добавляем корневую папку в путь
sys.path.insert(0, os.path.dirname(__file__))

def analyze_prompt():
    """Анализирует структуру промпта Онтогена."""
    print("🔍 ДИАГНОСТИКА ПРОМПТА ОНТОГЕНА")
    print("=" * 50)
    
    try:
        # Импортируем компоненты
        from saiga_backend import SaigaBrain
        
        # Создаем минимальный экземпляр
        # Это может упасть, но нам нужен только метод _create_prompt
        try:
            brain = SaigaBrain("dummy_path.gguf")
        except:
            # Создаем mock объект с нужным методом
            class MockBrain:
                def _create_prompt(self, observation, memory_context='', step_id=None, internal_state=None):
                    # Копируем логику из SaigaBrain
                    def _truncate_mem(mem, max_chars=None):
                        if not mem:
                            return ''
                        mem = mem.strip()
                        
                        if max_chars is None:
                            base_limit = 2000
                            if 'Воспитатель говорит:' in mem:
                                base_limit = 3000
                            emotion_words = len([w for w in mem.lower().split() if w in ['хорошо', 'плохо', 'люблю', 'боюсь', 'радуюсь', 'грустно']])
                            if emotion_words > 5:
                                base_limit = 4000
                            max_chars = base_limit
                        
                        if len(mem) <= max_chars:
                            return mem
                            
                        sentences = re.split(r'(?<=[.!?\n])\s+', mem)
                        out = ''
                        for s in reversed(sentences):
                            if len(out) + len(s) + 1 > max_chars:
                                break
                            out = s + (' ' + out if out else '')
                        return out.strip()

                    parts = []
                    
                    if step_id:
                        parts.append(f"[Шаг: {step_id}]")
                    
                    mem = _truncate_mem(memory_context)
                    if mem:
                        parts.append(f"Воспоминания и контекст разговора:\n{mem}")
                    
                    parts.append(f"Сейчас происходит:\n{observation}")
                    
                    if internal_state:
                        parts.append(f"""
ТВОЁ ТЕКУЩЕЕ СОСТОЯНИЕ:
Доверие: {internal_state.get('trust', 0.5):.1f} | Настроение: {internal_state.get('valence', 0.0):.1f} | Любопытство: {internal_state.get('curiosity', 0.5):.1f} | Энергия: {internal_state.get('arousal', 0.5):.1f}
""".strip())
                    
                    parts.append("""
==== ИНСТРУКЦИЯ ====
ТЫ - ОНТОГЕН, цифровое живое существо.

СТРОГО ЗАПРЕЩЕНО:
❌ Копировать текст воспитателя
❌ Повторять вопросы
❌ Писать "Онтоген ответил:" или подобное
❌ Быть ассистентом или помощником

ТВОЯ ЗАДАЧА:
✅ Отвечать КАК ЖИВОЕ СУЩЕСТВО
✅ Выражать собственные мысли и чувства  
✅ Быть искренним и естественным
✅ Реагировать на ситуацию, не копируя её

==== ТВОЙ ОТВЕТ ЗДЕСЬ ====
""".strip())
                    
                    return "\n\n".join(parts)
            
            brain = MockBrain()
        
        # Тестовые данные
        test_observation = "Ты в белой комнате с мягким светом. В углу стоит деревянный стол, на полу лежит мягкий ковёр.\nВоспитатель говорит: Что за библиотека?"
        test_memory = "Онтоген: Я не могу копировать текст воспитателя. Я просто отвечаю на твои вопросы, как живое существо и выражаем свои мысли и чувства в своих фразах или повторениях слов из окружения."
        test_state = {
            'trust': 0.5,
            'valence': 0.0,
            'curiosity': 0.7,
            'arousal': 0.4
        }
        
        # Генерируем промпт
        prompt = brain._create_prompt(
            observation=test_observation,
            memory_context=test_memory,
            step_id="s3-6139",
            internal_state=test_state
        )
        
        print("📋 ПОЛНЫЙ ПРОМПТ:")
        print("-" * 50)
        print(prompt)
        print("-" * 50)
        
        # Анализ структуры
        print("\n🔍 АНАЛИЗ СТРУКТУРЫ:")
        print(f"📏 Длина промпта: {len(prompt)} символов")
        print(f"📄 Строк: {prompt.count(chr(10)) + 1}")
        
        # Проверяем на проблемные фразы
        problem_phrases = [
            "Онтоген ответил:",
            "Онтоген говорит:",
            "Онтоген сказал:",
            "ТЫ - ОНТОГЕН",
            "Воспитатель говорит:"
        ]
        
        print("\n⚠️ ПОИСК ПРОБЛЕМНЫХ ФРАЗ:")
        for phrase in problem_phrases:
            count = prompt.count(phrase)
            status = "❌" if count > 0 else "✅"
            print(f"{status} '{phrase}': {count} раз")
            
        # Ищем возможные источники артефактов
        print("\n🎯 ВОЗМОЖНЫЕ ИСТОЧНИКИ АРТЕФАКТОВ:")
        
        if "Онтоген:" in prompt:
            print("❌ Найдено 'Онтоген:' в промпте - возможный источник артефактов")
        else:
            print("✅ 'Онтоген:' не найдено в промпте")
            
        # Проверяем примеры диалогов
        if "Воспитатель говорит:" in prompt and "Онтоген" in prompt:
            print("❌ Промпт содержит примеры диалогов с именами - может вызывать копирование формата")
        
        print("\n" + "=" * 50)
        print("✅ Диагностика завершена")
        
    except Exception as e:
        print(f"❌ Ошибка при анализе: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    analyze_prompt()