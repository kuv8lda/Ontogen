"""
Семантическая система памяти для Онтогена.
Преобразует воспоминания в эмоциональные ассоциации и семантические контексты.
"""

import re
from typing import List, Dict, Tuple, Any
from dataclasses import dataclass


@dataclass
class MemoryInfluence:
    """Влияние памяти на состояние и генерацию ответа"""
    emotional_tone: float  # -1.0 (грустное) до 1.0 (радостное)
    confidence_boost: float  # 0.0 до 1.0 (насколько память укрепляет уверенность)
    curiosity_level: float  # 0.0 до 1.0 (уровень любопытства)
    themes: List[str]  # основные темы из памяти
    associations: List[str]  # ключевые ассоциации
    mood_keywords: List[str]  # слова, влияющие на настроение ответа


class SemanticMemoryAnalyzer:
    """Анализатор воспоминаний для создания семантического контекста"""
    
    def __init__(self):
        # Словари для анализа эмоций и тем
        self.emotion_patterns = {
            'радость': ['радость', 'радостный', 'веселый', 'счастливый', 'восторг', 'похвал'],
            'грусть': ['грусть', 'грустный', 'печаль', 'печальный', 'скуч', 'ушел'],
            'любопытство': ['любопытство', 'интересно', 'исследовал', 'изучал', 'познание'],
            'спокойствие': ['спокойно', 'уютно', 'тихо', 'мирно', 'безопасно'],
            'тревога': ['беспокойство', 'тревога', 'волнение', 'страх'],
            'удивление': ['удивление', 'поразительно', 'неожиданно', 'впечатляющ']
        }
        
        self.theme_patterns = {
            'общение': ['воспитатель', 'разговор', 'диалог', 'сказал', 'спросил', 'ответил'],
            'обучение': ['учился', 'понял', 'узнал', 'изучал', 'знание', 'мудрость'],
            'исследование': ['исследовал', 'изучал', 'рассматривал', 'наблюдал', 'открытие'],
            'действие': ['взял', 'попытался', 'сделал', 'действие', 'попробовал'],
            'философия': ['смысл', 'существование', 'красота', 'время', 'дружба', 'мудрость'],
            'окружение': ['комната', 'место', 'стол', 'окно', 'освещение', 'атмосфера']
        }
        
        self.mood_modifiers = {
            'вдохновляющие': ['творчество', 'возможности', 'будущее', 'развитие'],
            'задумчивые': ['размышления', 'философия', 'смысл', 'понимание'],
            'активные': ['действие', 'исследование', 'попытка', 'эксперимент'],
            'социальные': ['общение', 'воспитатель', 'диалог', 'отношения']
        }

    def analyze_memory(self, memory_text: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Анализ одного воспоминания"""
        text_lower = memory_text.lower()
        
        # Анализ эмоций
        emotions = []
        for emotion, patterns in self.emotion_patterns.items():
            if any(pattern in text_lower for pattern in patterns):
                emotions.append(emotion)
        
        # Анализ тем
        themes = []
        for theme, patterns in self.theme_patterns.items():
            if any(pattern in text_lower for pattern in patterns):
                themes.append(theme)
        
        # Определение настроения
        mood = self._determine_mood(text_lower, emotions)
        
        # Вычисление интенсивности эмоций
        intensity = self._calculate_intensity(memory_text, emotions, metadata)
        
        # Поиск ассоциаций (связи между концепциями)
        associations = self._find_associations(memory_text)
        
        return {
            'emotions': emotions,
            'themes': themes,
            'associations': associations,
            'mood': mood,
            'intensity': intensity
        }

    def _determine_mood(self, text: str, emotions: List[str]) -> str:
        """Определение общего настроения воспоминания"""
        if 'радость' in emotions:
            return 'позитивное'
        elif 'грусть' in emotions:
            return 'задумчивое'
        elif 'любопытство' in emotions:
            return 'исследовательское'
        elif 'спокойствие' in emotions:
            return 'спокойное'
        else:
            return 'нейтральное'

    def _calculate_intensity(self, text: str, emotions: List[str], metadata: Dict[str, Any]) -> float:
        """Вычисление интенсивности эмоционального воздействия"""
        base_intensity = len(emotions) * 0.2
        
        # Учитываем важность из метаданных
        importance = float(metadata.get('importance', 0.5))
        
        # Учитываем эмоциональные усилители в тексте
        intensifiers = ['очень', 'весьма', 'крайне', 'невероятно', 'поразительно']
        intensifier_count = sum(1 for word in intensifiers if word in text.lower())
        
        final_intensity = min(1.0, base_intensity + importance + intensifier_count * 0.1)
        return final_intensity

    def _find_associations(self, text: str) -> List[str]:
        """Поиск смысловых ассоциаций в тексте"""
        associations = []
        text_lower = text.lower()
        
        # Простые ассоциативные паттерны
        if 'воспитатель' in text_lower and ('похвал' in text_lower or 'поддерж' in text_lower):
            associations.append('воспитатель→поддержка')
        
        if any(word in text_lower for word in ['исследовал', 'изучал', 'любопытство']):
            associations.append('любопытство→познание')
        
        if any(word in text_lower for word in ['красота', 'восприятие', 'видел', 'смотр']):
            associations.append('восприятие→субъективность')
        
        if any(word in text_lower for word in ['время', 'момент', 'течет']):
            associations.append('время→изменение')
        
        if any(word in text_lower for word in ['знание', 'мудрость', 'понимание']):
            associations.append('знание→мудрость')
        
        return associations

    def create_semantic_context(self, memories: List[Tuple[str, Dict[str, Any]]]) -> MemoryInfluence:
        """
        Создание семантического контекста из найденных воспоминаний.
        Вместо включения текста воспоминаний, создаем влияние на параметры генерации.
        """
        if not memories:
            return MemoryInfluence(
                emotional_tone=0.0,
                confidence_boost=0.0,
                curiosity_level=0.5,
                themes=[],
                associations=[],
                mood_keywords=[]
            )
        
        # Анализируем все воспоминания
        analyses = []
        for memory_text, metadata in memories:
            analysis = self.analyze_memory(memory_text, metadata)
            analyses.append(analysis)
        
        # Объединяем результаты
        all_emotions = []
        all_themes = []
        all_associations = []
        total_intensity = 0.0
        
        for analysis in analyses:
            all_emotions.extend(analysis['emotions'])
            all_themes.extend(analysis['themes'])
            all_associations.extend(analysis['associations'])
            total_intensity += analysis['intensity']
        
        # Вычисляем эмоциональный тон
        emotional_tone = self._calculate_emotional_tone(all_emotions)
        
        # Вычисляем уровень уверенности
        confidence_boost = min(0.8, total_intensity / max(1, len(memories)))
        
        # Определяем уровень любопытства
        curiosity_level = 0.7 if 'любопытство' in all_emotions else 0.5
        if 'исследование' in all_themes:
            curiosity_level = min(1.0, curiosity_level + 0.2)
        
        # Создаем ключевые слова для настроения
        mood_keywords = self._generate_mood_keywords(all_emotions, all_themes)
        
        return MemoryInfluence(
            emotional_tone=emotional_tone,
            confidence_boost=confidence_boost,
            curiosity_level=curiosity_level,
            themes=list(set(all_themes)),
            associations=list(set(all_associations)),
            mood_keywords=mood_keywords
        )

    def _calculate_emotional_tone(self, emotions: List[str]) -> float:
        """Вычисление общего эмоционального тона"""
        positive_emotions = ['радость', 'любопытство', 'спокойствие', 'удивление']
        negative_emotions = ['грусть', 'тревога']
        
        positive_count = sum(1 for emotion in emotions if emotion in positive_emotions)
        negative_count = sum(1 for emotion in emotions if emotion in negative_emotions)
        
        if positive_count == 0 and negative_count == 0:
            return 0.0
        
        # Нормализуем от -1 до 1
        total = positive_count + negative_count
        tone = (positive_count - negative_count) / total
        return tone

    def _generate_mood_keywords(self, emotions: List[str], themes: List[str]) -> List[str]:
        """Генерация ключевых слов для влияния на стиль ответа"""
        keywords = []
        
        if 'радость' in emotions:
            keywords.extend(['позитивно', 'с воодушевлением'])
        if 'любопытство' in emotions:
            keywords.extend(['с интересом', 'внимательно'])
        if 'спокойствие' in emotions:
            keywords.extend(['спокойно', 'размеренно'])
        if 'грусть' in emotions:
            keywords.extend(['задумчиво', 'с грустью'])
        
        if 'философия' in themes:
            keywords.extend(['глубоко', 'размышляя'])
        if 'исследование' in themes:
            keywords.extend(['исследовательски', 'внимательно'])
        
        return keywords

    def format_memory_influence(self, influence: MemoryInfluence) -> str:
        """
        Форматирование влияния памяти для включения в промпт.
        Вместо готового текста - описание эмоционального состояния.
        """
        if not influence.themes and not influence.associations:
            return ""
        
        parts = []
        
        # Эмоциональное состояние
        if influence.emotional_tone > 0.3:
            parts.append("Ты чувствуешь положительное влияние прошлого опыта.")
        elif influence.emotional_tone < -0.3:
            parts.append("Прошлый опыт вызывает некоторую задумчивость.")
        
        # Уровень уверенности
        if influence.confidence_boost > 0.6:
            parts.append("Твой опыт дает тебе уверенность в ответах.")
        elif influence.confidence_boost > 0.3:
            parts.append("Прошлый опыт немного укрепляет твою уверенность.")
        
        # Тематические ассоциации
        if 'общение' in influence.themes:
            parts.append("Воспоминания о взаимодействии с воспитателем влияют на твое восприятие.")
        if 'философия' in influence.themes:
            parts.append("Твои философские размышления добавляют глубину мыслям.")
        
        # Ключевые слова для стиля
        if influence.mood_keywords:
            style_hint = f"Отвечай {', '.join(influence.mood_keywords[:2])}."
            parts.append(style_hint)
        
        return " ".join(parts)