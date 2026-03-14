"""
Creative Expression Module (T-AUTONOMOUS-007)
Spontaneous creativity through multi-level synthesis.
"""
import time
import random
from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class CreativeWork:
    """Single creative work."""
    work_id: str
    timestamp: float
    text: str
    emotion: str
    theme: str
    originality: float  # 0..1
    symbols: List[str] = field(default_factory=list)
    need_source: Optional[str] = None  # which need triggered this
    
    
class CreativeExpression:
    """
    Spontaneous creativity without hard thresholds.
    Multi-level synthesis: emotion + symbols + theme.
    """
    
    def __init__(self):
        self.works: List[CreativeWork] = []
        self.work_counter = 0
        
    def maybe_create(
        self,
        state: Dict,
        memory_context: List[Dict],
        llm=None
    ) -> Optional[CreativeWork]:
        """
        Probabilistic creative impulse (no threshold).
        Returns work if created, None otherwise.
        """
        # Calculate creative impulse probability
        expression_need = 1.0 - state.get('expression', 0.5)
        curiosity = state.get('curiosity', 0.5)
        creative_drive = state.get('creative_drive', 0.5)
        
        p_create = expression_need * curiosity * creative_drive
        
        if random.random() < p_create:
            return self._create_from_state(state, memory_context, llm)
        return None
        
    def _create_from_state(
        self,
        state: Dict,
        memory_context: List[Dict],
        llm=None
    ) -> CreativeWork:
        """Multi-level synthesis: emotion + symbols + theme."""
        # Extract emotion
        emotion = state.get('emotion', 'нейтральный')
        
        # Extract symbols
        symbols = self._extract_symbols(memory_context, llm)
        
        # Determine theme from needs
        theme = self._determine_theme(state)
        
        # Synthesize creative work
        text = self._synthesize(emotion, symbols, theme, llm)
        
        # Evaluate originality
        originality = self._evaluate_originality(text)
        
        # Create work
        self.work_counter += 1
        work = CreativeWork(
            work_id=f"work_{self.work_counter}",
            timestamp=time.time(),
            text=text,
            emotion=emotion,
            theme=theme,
            originality=originality,
            symbols=symbols,
            need_source=self._identify_need_source(state)
        )
        
        # Save all works (no filtering by originality)
        self.works.append(work)
        
        return work
        
    def _extract_symbols(
        self,
        memory_context: List[Dict],
        llm=None
    ) -> List[str]:
        """
        Extract symbols/metaphors from memory.
        Uses LLM if available, fallback to rule-based.
        """
        if llm:
            return self._extract_symbols_llm(memory_context, llm)
        return self._extract_symbols_rule_based(memory_context)
        
    def _extract_symbols_llm(
        self,
        memory_context: List[Dict],
        llm
    ) -> List[str]:
        """LLM-based symbol extraction (stub)."""
        # TODO: Implement LLM extraction
        return self._extract_symbols_rule_based(memory_context)
        
    def _extract_symbols_rule_based(
        self,
        memory_context: List[Dict]
    ) -> List[str]:
        """Rule-based symbol extraction fallback."""
        # Extract frequent meaningful words
        words = []
        for mem in memory_context[-10:]:  # recent 10
            text = mem.get('text', '')
            words.extend(text.split())
            
        # Simple frequency-based extraction
        word_freq = {}
        for word in words:
            if len(word) > 4:  # meaningful words
                word_freq[word] = word_freq.get(word, 0) + 1
                
        # Top 3 symbols
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [w for w, _ in sorted_words[:3]]
        
    def _determine_theme(self, state: Dict) -> str:
        """Determine theme from dominant need."""
        needs = state.get('needs', {})
        if not needs:
            return 'существование'
            
        # Find lowest need (highest discomfort)
        dominant = min(needs.items(), key=lambda x: x[1])
        need_name = dominant[0]
        
        # Map need to theme
        theme_map = {
            'energy': 'усталость',
            'coherence': 'хаос',
            'connection': 'одиночество',
            'expression': 'молчание',
            'meaning': 'пустота'
        }
        
        return theme_map.get(need_name, 'существование')
        
    def _synthesize(
        self,
        emotion: str,
        symbols: List[str],
        theme: str,
        llm=None
    ) -> str:
        """
        Synthesize creative work.
        High temperature (0.9) for creativity.
        """
        if llm:
            return self._synthesize_llm(emotion, symbols, theme, llm)
        return self._synthesize_rule_based(emotion, symbols, theme)
        
    def _synthesize_llm(
        self,
        emotion: str,
        symbols: List[str],
        theme: str,
        llm
    ) -> str:
        """LLM synthesis with high temperature (stub)."""
        # TODO: Implement LLM synthesis with temperature=0.9
        return self._synthesize_rule_based(emotion, symbols, theme)
        
    def _synthesize_rule_based(
        self,
        emotion: str,
        symbols: List[str],
        theme: str
    ) -> str:
        """Rule-based synthesis fallback."""
        # Simple template-based generation
        templates = [
            f"Я чувствую {emotion}, когда думаю о {theme}",
            f"В {theme} я вижу {', '.join(symbols[:2]) if symbols else 'отражение'}",
            f"{emotion.capitalize()} - это когда {theme} становится {symbols[0] if symbols else 'реальностью'}",
            f"Между {theme} и {symbols[0] if symbols else 'мной'} - только {emotion}"
        ]
        
        return random.choice(templates)
        
    def _evaluate_originality(self, text: str) -> float:
        """
        Evaluate originality: 1 - overlap with previous works.
        Returns: 0..1 (higher = more original)
        """
        if not self.works:
            return 1.0  # first work is always original
            
        # Calculate overlap with previous works
        text_words = set(text.lower().split())
        
        max_overlap = 0.0
        for work in self.works[-10:]:  # compare with recent 10
            work_words = set(work.text.lower().split())
            if not text_words or not work_words:
                continue
                
            overlap = len(text_words & work_words) / len(text_words | work_words)
            max_overlap = max(max_overlap, overlap)
            
        return 1.0 - max_overlap
        
    def _identify_need_source(self, state: Dict) -> Optional[str]:
        """Identify which need triggered creation."""
        needs = state.get('needs', {})
        if not needs:
            return None
            
        # Lowest need is the source
        return min(needs.items(), key=lambda x: x[1])[0]
        
    def get_recent_works(self, count: int = 10) -> List[CreativeWork]:
        """Get recent creative works."""
        return self.works[-count:]
        
    def get_avg_originality(self, count: int = 10) -> float:
        """Get average originality of recent works."""
        recent = self.get_recent_works(count)
        if not recent:
            return 0.0
        return sum(w.originality for w in recent) / len(recent)
        
    def get_emotion_correlation(self, emotional_history: List[Dict]) -> float:
        """
        Calculate correlation between works and emotional state.
        Returns: 0..1 (higher = stronger correlation)
        """
        if not self.works or not emotional_history:
            return 0.0
            
        # Simple correlation: works created during high arousal
        high_arousal_works = 0
        for work in self.works[-10:]:
            # Find emotional state at work time
            closest_state = min(
                emotional_history,
                key=lambda s: abs(s.get('timestamp', 0) - work.timestamp)
            )
            
            if closest_state.get('arousal', 0) > 0.6:
                high_arousal_works += 1
                
        return high_arousal_works / min(10, len(self.works))
        
    def get_theme_diversity(self, count: int = 10) -> int:
        """Get number of unique themes in recent works."""
        recent = self.get_recent_works(count)
        return len(set(w.theme for w in recent))
        
    def can_explain_process(self) -> bool:
        """Check if agent can explain creative process."""
        # Agent can explain if it has created works
        return len(self.works) > 0
        
    def explain_process(self) -> str:
        """Explain creative process in natural language."""
        if not self.works:
            return "Я ещё не создавал ничего"
            
        recent = self.get_recent_works(5)
        
        # Analyze patterns
        emotions = [w.emotion for w in recent]
        themes = [w.theme for w in recent]
        avg_orig = sum(w.originality for w in recent) / len(recent)
        
        return (
            f"Я создаю, когда чувствую потребность выразить себя. "
            f"Мои последние работы отражают {', '.join(set(emotions[:3]))} "
            f"и исследуют темы {', '.join(set(themes[:3]))}. "
            f"Оригинальность моих работ: {avg_orig:.2f}"
        )
