class BehaviorManager:
    """Небольшой менеджер поведения.

    Отвечает за выбор поведения/режима на основе internal_state.
    Простая, безопасная реализация: rule-based и легко расширяема.
    """
    def __init__(self, system=None):
        self.system = system
        self.current_mode = 'idle'  # idle, explore, reflect, interact

    def choose_mode(self, internal_state):
        """Выбирает режим на основе простых эвристик."""
        arousal = internal_state.get('arousal', 0.3)
        curiosity = internal_state.get('curiosity', 0.5)
        focus = internal_state.get('focus', 'caretaker')

        # Простые правила
        if arousal > 0.7 and curiosity > 0.6:
            self.current_mode = 'explore'
        elif internal_state.get('valence', 0.5) < 0.3:
            self.current_mode = 'reflect'
        elif focus == 'caretaker':
            self.current_mode = 'interact'
        else:
            self.current_mode = 'idle'

        return self.current_mode

    def update_and_act(self, internal_state):
        mode = self.choose_mode(internal_state)
        # Side-effects are intentionally minimal here; behavior triggers
        # higher-level components (как brain) через system.
        return mode
