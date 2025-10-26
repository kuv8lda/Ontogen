import math
try:
    import config as _cfg
except Exception:  # pragma: no cover
    _cfg = None


def sigmoid(x: float, k: float = 6.0, x0: float = 0.0) -> float:
    """Numerically-stable sigmoid centered at x0 with steepness k."""
    try:
        z = k * (x - x0)
        if z >= 0:
            return 1.0 / (1.0 + math.exp(-z))
        else:
            ez = math.exp(z)
            return ez / (1.0 + ez)
    except Exception:
        return 1.0 / (1.0 + math.exp(-k * (x - x0)))


def map_state_v1(base: dict, internal_state: dict) -> dict:
    """Linear mapping (V1) - simple proportional adjustments."""
    params = dict(base)
    if not internal_state:
        return params
    arousal = float(internal_state.get('arousal', 0.3))
    curiosity = float(internal_state.get('curiosity', 0.5))
    valence = float(internal_state.get('valence', 0.5))
    # Linear adjustments
    params['temperature'] = float(params.get('temperature', 0.7)) + (arousal - 0.3) * 0.5
    params['top_p'] = float(params.get('top_p', 0.9)) + (curiosity - 0.5) * 0.1
    params['top_k'] = int(params.get('top_k', 50) + (curiosity - 0.5) * 40)
    return params


def map_state_v2(base: dict, internal_state: dict) -> dict:
    """Non-linear mapping (V2) - sigmoid-based natural dynamics."""
    params = dict(base)
    if not internal_state:
        return params
    arousal = float(internal_state.get('arousal', 0.3))
    curiosity = float(internal_state.get('curiosity', 0.5))
    valence = float(internal_state.get('valence', 0.5))
    mood = float(internal_state.get('mood', 0.5))
    trust = float(internal_state.get('trust', 0.5))
    # Non-linear adjustments (current implementation)
    mood_effect = (mood - 0.5) * 1.5
    curiosity_effect = (curiosity - 0.5) * 1.0
    arousal_effect = (arousal - 0.5) * 0.8
    trust_effect = (trust - 0.5) * 0.6
    dopamine_spike = float(internal_state.get('dopamine_spike', 0.0))
    dopamine_effect = dopamine_spike * 0.4
    final_temp = float(params.get('temperature', 0.7)) + mood_effect + curiosity_effect + arousal_effect + trust_effect + dopamine_effect
    if final_temp < 0.1:
        final_temp = 0.1 + (final_temp - 0.1) * 0.2
    elif final_temp > 2.5:
        final_temp = 2.5 + (final_temp - 2.5) * 0.1
    params['temperature'] = final_temp
    return params


def adjust_generation_params(base: dict, internal_state: dict) -> dict:
    """Dispatch to V1 or V2 based on ONT_GEN_MAPPING_V2 flag (T-P2-023)."""
    params = dict(base)
    if not internal_state:
        return params
    # Check mapping version flag
    try:
        use_v2 = bool(getattr(_cfg, 'ONT_GEN_MAPPING_V2', False))
    except Exception:
        use_v2 = False
    if use_v2:
        return map_state_v2(base, internal_state)
    else:
        return map_state_v1(base, internal_state)


def _adjust_generation_params_legacy(base: dict, internal_state: dict) -> dict:
    """Legacy full implementation (kept for reference)."""
    params = dict(base)
    if not internal_state:
        return params
        
    # Feature toggle: allow disabling non-linear mapping for experiments / ablations.
    try:
        enabled = bool(getattr(_cfg, 'GENPARAMS_NONLINEAR', True))
    except Exception:
        enabled = True
    if not enabled:
        return params

    arousal = float(internal_state.get('arousal', 0.3))
    curiosity = float(internal_state.get('curiosity', 0.5))
    valence = float(internal_state.get('valence', 0.5))
    mood = float(internal_state.get('mood', 0.5))
    trust = float(internal_state.get('trust', 0.5))

    # Температура: естественная динамика основанная на эмоциональном состоянии
    try:
        base_temp = float(params.get('temperature', 0.7))  # Повышенная базовая
        
        # Хорошее настроение -> более творческие ответы
        mood_effect = (mood - 0.5) * 1.5  # может давать ±0.75
        
        # Любопытство -> исследовательское поведение
        curiosity_effect = (curiosity - 0.5) * 1.0  # может давать ±0.5
        
        # Возбуждение -> эмоциональность
        arousal_effect = (arousal - 0.5) * 0.8  # может давать ±0.4
        
        # Доверие -> готовность к открытому общению
        trust_effect = (trust - 0.5) * 0.6  # может давать ±0.3
        
        # Дофаминовый всплеск (краткосрочный эффект)
        dopamine_spike = float(internal_state.get('dopamine_spike', 0.0))
        dopamine_effect = dopamine_spike * 0.4  # до +0.4 при максимальном всплеске
        
        final_temp = base_temp + mood_effect + curiosity_effect + arousal_effect + trust_effect + dopamine_effect
        
        # НЕ ограничиваем жестко! Пусть будет естественно
        # Только защита от экстремумов с мягким ограничением
        if final_temp < 0.1:
            final_temp = 0.1 + (final_temp - 0.1) * 0.2  # мягкое сжатие
        elif final_temp > 2.5:
            final_temp = 2.5 + (final_temp - 2.5) * 0.1  # мягкое ограничение сверху
            
        params['temperature'] = final_temp
        
    except Exception:
        pass

    # top_p: открытость к разнообразию идей
    try:
        base_top_p = float(params.get('top_p', 0.9))
        # Любопытство и хорошее настроение расширяют кругозор
        exploration_factor = (curiosity + mood) / 2.0 - 0.5  # от -0.5 до +0.5
        final_top_p = base_top_p + exploration_factor * 0.3
        
        # Естественные границы: вместо жестких ограничений используем сигмоид
        # который мягко ограничивает экстремальные значения
        if final_top_p < 0.1:
            final_top_p = 0.1 + (final_top_p - 0.1) * 0.1  # мягкое сжатие к 0.1
        elif final_top_p > 0.999:
            final_top_p = 0.999 - (final_top_p - 0.999) * 0.1  # мягкое сжатие к 0.999
            
        params['top_p'] = final_top_p
    except Exception:
        pass

    # top_k: размер "словарного запаса" в данный момент
    try:
        base_top_k = int(params.get('top_k', 64))  # Увеличиваем базовое значение
        # Любопытство и возбуждение расширяют активный словарь
        vocab_expansion = ((curiosity - 0.5) * 150) + ((arousal - 0.5) * 100)  # более сильное влияние
        # Дофаминовый всплеск временно расширяет творческий потенциал
        dopamine_spike = float(internal_state.get('dopamine_spike', 0.0))
        dopamine_vocab_boost = dopamine_spike * 50  # до +50 при максимальном всплеске
        
        final_top_k = base_top_k + vocab_expansion + dopamine_vocab_boost
        params['top_k'] = max(10, int(final_top_k))  # минимум 10, без верхнего предела
    except Exception:
        pass

    # max_new_tokens: динамическая длина ответов
    try:
        base_tokens = int(params.get('max_new_tokens', 60))
        # Хорошее настроение -> более развернутые ответы
        # Любопытство -> более детальные объяснения
        verbosity_factor = ((mood - 0.5) * 40) + ((curiosity - 0.5) * 30)
        # Высокое доверие -> более открытое общение
        trust_verbosity = (trust - 0.5) * 20
        
        final_tokens = base_tokens + verbosity_factor + trust_verbosity
        params['max_new_tokens'] = max(20, int(final_tokens))  # минимум 20 токенов
    except Exception:
        pass

    # repeat_penalty: естественное избегание повторов
    try:
        base_penalty = float(params.get('repeat_penalty', 1.25))
        # При низком настроении может быть склонность к зацикливанию
        # При высоком - более разнообразные ответы
        mood_penalty_effect = (0.5 - mood) * 0.3  # инвертированный эффект
        final_penalty = base_penalty + mood_penalty_effect
        
        # Мягкие границы
        if final_penalty < 1.0:
            final_penalty = 1.0 + (final_penalty - 1.0) * 0.1
        elif final_penalty > 2.0:
            final_penalty = 2.0 + (final_penalty - 2.0) * 0.2
            
        params['repeat_penalty'] = final_penalty
    except Exception:
        pass

    # repeat_penalty: склонность к повторениям vs новизне
    try:
        base_rp = float(params.get('repeat_penalty', 1.2))
        # Плохое настроение -> склонность к повторениям (как у депрессивных людей)
        # Хорошее настроение -> избегание повторений
        novelty_seeking = valence - 0.5  # от -0.5 до +0.5
        final_rp = base_rp + novelty_seeking * 0.8
        
        # Естественная граница: очень низкие значения могут сломать модель
        # но используем мягкое ограничение
        if final_rp < 0.3:
            final_rp = 0.3 + (final_rp - 0.3) * 0.2  # мягкое сжатие
        
        params['repeat_penalty'] = final_rp
    except Exception:
        pass

    # Дофаминовый всплеск: кратковременный творческий подъем
    try:
        spike = float(internal_state.get('dopamine_spike', 0.0))
        if spike > 0.0:
            # Всплеск творчества и исследования!
            params['temperature'] = float(params.get('temperature', 0.2)) * (1.0 + spike)
            
            # Для top_p: мягкое ограничение вместо жесткого
            new_top_p = float(params.get('top_p', 0.9)) + 0.1 * spike
            if new_top_p > 0.999:
                new_top_p = 0.999 - (new_top_p - 0.999) * 0.1
            params['top_p'] = new_top_p
            
            # Для repeat_penalty: мягкое ограничение
            new_rp = float(params.get('repeat_penalty', 1.2)) - 0.3 * spike
            if new_rp < 0.3:
                new_rp = 0.3 + (new_rp - 0.3) * 0.2
            params['repeat_penalty'] = new_rp
    except Exception:
        pass

    return params
