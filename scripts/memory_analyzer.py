#!/usr/bin/env python3
"""
Анализатор воспоминаний для создания семантических тегов и эмоциональных ассоциаций
вместо прямого копирования текста.
"""

import re
from typing import Dict, List, Set, Optional
from dataclasses import dataclass

@dataclass
class MemoryAnalysis:
    """Результат анализа воспоминания."""
    emotions: List[str]
    topics: List[str]
    associations: List[str]
    mood: str
    intensity: float

class MemoryAnalyzer:
    """Анализирует воспоминания для извлечения семантических тегов."""
    
    def __init__(self):
        # Эмоциональные маркеры
        self.emotion_markers = {
            "радость": ["радость", "счастье", "восторг", "довольство", "удовольствие"],
            "грусть": ["грусть", "печаль", "тоска", "скучаю", "одиночество"],
            "любопытство": ["любопытство", "интересно", "удивительно", "хочу узнать"],
            "спокойствие": ["спокойно", "уютно", "комфортно", "безопасно", "мирно"],
            "восхищение": ["красивое", "прекрасное", "великолепное", "удивительное"],
            "сомнение": ["неуверен", "не знаю", "возможно", "может быть"],
            "уверенность": ["понял", "знаю", "уверен", "ясно", "очевидно"]
        }
        
        # Тематические маркеры
        self.topic_markers = {
            "обучение": ["учусь", "обучение", "понял", "изучал", "познание"],
            "общение": ["воспитатель", "разговор", "сказал", "спросил", "ответил"],
            "окружение": ["комната", "стол", "окно", "свет", "место"],
            "действие": ["попытался", "взял", "исследовал", "попробовал", "сделал"],
            "размышление": ["думаю", "размышления", "мысли", "понимание", "осознание"],
            "творчество": ["творчество", "создание", "воображение", "идея"]
        }
        
        # Ассоциативные связи
        self.association_patterns = [
            (r"воспитатель.*похвалил", "воспитатель→поддержка"),
            (r"воспитатель.*объяснил", "воспитатель→знание"),
            (r"воспитатель.*спросил", "воспитатель→интерес"),
            (r"взял.*яблоко", "действие→результат"),
            (r"исследовал.*комнату", "любопытство→познание"),
            (r"музыка.*эмоции", "искусство→чувства"),
            (r"красота.*глазах", "восприятие→субъективность")
        ]
    
    def analyze_memory(self, memory_text: str, metadata: Optional[Dict] = None) -> MemoryAnalysis:
        """Анализирует одно воспоминание."""
        text_lower = memory_text.lower()
        
        # Определение эмоций
        emotions = []
        for emotion, markers in self.emotion_markers.items():
            if any(marker in text_lower for marker in markers):
                emotions.append(emotion)
        
        # Определение тем
        topics = []
        for topic, markers in self.topic_markers.items():
            if any(marker in text_lower for marker in markers):
                topics.append(topic)
        
        # Поиск ассоциаций
        associations = []
        for pattern, association in self.association_patterns:
            if re.search(pattern, text_lower):
                associations.append(association)
        
        # Определение общего настроения
        if "радость" in emotions or "восхищение" in emotions:
            mood = "позитивное"
        elif "грусть" in emotions or "сомнение" in emotions:
            mood = "задумчивое"
        elif "любопытство" in emotions:
            mood = "исследовательское"
        elif "спокойствие" in emotions:
            mood = "умиротворенное"
        else:
            mood = "нейтральное"
        
        # Интенсивность на основе количества эмоциональных маркеров
        intensity = min(1.0, len(emotions) * 0.3 + len(associations) * 0.2)
        
        return MemoryAnalysis(
            emotions=emotions,
            topics=topics,
            associations=associations,
            mood=mood,
            intensity=intensity
        )
    
    def analyze_memory_set(self, memories: List[Dict]) -> Dict[str, any]:
        """Анализирует набор воспоминаний и создает общий контекст."""
        all_analyses = []
        
        for mem in memories:
            text = mem.get('text', '')
            metadata = mem.get('metadata', {})
            analysis = self.analyze_memory(text, metadata)
            all_analyses.append(analysis)
        
        # Агрегация результатов
        all_emotions = set()
        all_topics = set() 
        all_associations = []
        total_intensity = 0
        mood_counts = {}
        
        for analysis in all_analyses:
            all_emotions.update(analysis.emotions)
            all_topics.update(analysis.topics)
            all_associations.extend(analysis.associations)
            total_intensity += analysis.intensity
            
            if analysis.mood in mood_counts:
                mood_counts[analysis.mood] += 1
            else:
                mood_counts[analysis.mood] = 1
        
        # Определение доминирующего настроения
        dominant_mood = max(mood_counts.items(), key=lambda x: x[1])[0] if mood_counts else "нейтральное"
        
        # Средняя интенсивность
        avg_intensity = total_intensity / len(all_analyses) if all_analyses else 0
        
        return {
            "emotions": list(all_emotions),
            "topics": list(all_topics),
            "associations": list(set(all_associations)),  # убираем дубли
            "dominant_mood": dominant_mood,
            "intensity": avg_intensity,
            "memory_count": len(memories)
        }

def test_analyzer():
    """Тестирование анализатора."""
    analyzer = MemoryAnalyzer()
    
    test_memories = [
        {"text": "Я почувствовал радость, когда воспитатель похвалил мои ответы."},
        {"text": "Я исследовал комнату, изучая каждый предмет внимательно."},
        {"text": "Мне стало грустно, когда воспитатель ушел. Я скучаю по общению."},
        {"text": "Красота существует в глазах смотрящего."}
    ]
    
    print("=== ТЕСТ АНАЛИЗАТОРА ВОСПОМИНАНИЙ ===\n")
    
    # Анализ отдельных воспоминаний
    for i, mem in enumerate(test_memories, 1):
        analysis = analyzer.analyze_memory(mem["text"])
        print(f"Воспоминание {i}: {mem['text'][:50]}...")
        print(f"  Эмоции: {analysis.emotions}")
        print(f"  Темы: {analysis.topics}")
        print(f"  Ассоциации: {analysis.associations}")
        print(f"  Настроение: {analysis.mood}")
        print(f"  Интенсивность: {analysis.intensity:.2f}")
        print()
    
    # Анализ набора
    context = analyzer.analyze_memory_set(test_memories)
    print("=== ОБЩИЙ КОНТЕКСТ ===")
    print(f"Эмоции: {context['emotions']}")
    print(f"Темы: {context['topics']}")
    print(f"Ассоциации: {context['associations']}")
    print(f"Доминирующее настроение: {context['dominant_mood']}")
    print(f"Средняя интенсивность: {context['intensity']:.2f}")

if __name__ == "__main__":
    test_analyzer()