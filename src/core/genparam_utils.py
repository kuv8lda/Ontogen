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


def adjust_generation_params(base: dict, internal_state: dict) -> dict:
    """
    Apply a small non-linear mapping from internal_state (arousal, curiosity, valence)
    to model generation params (temperature, top_p, top_k, repeat_penalty).

    The mapping is conservative: adjustments are clamped and small by default.
    """
    params = dict(base)
    if not internal_state:
        return params
    # Feature toggle: allow disabling non-linear mapping for experiments / ablations.
    try:
        enabled = bool(getattr(_cfg, 'GENPARAMS_NONLINEAR', True))
    except Exception:
        enabled = True
    if not enabled:
        # Return base (shallow copy) untouched.
        return params

    arousal = float(internal_state.get('arousal', 0.3))
    curiosity = float(internal_state.get('curiosity', 0.5))
    valence = float(internal_state.get('valence', 0.5))

    # temperature: base + non-linear boost from arousal and curiosity
    try:
        arousal_effect = (sigmoid(arousal, k=8.0, x0=0.35) - 0.5) * 0.6
        curiosity_effect = (sigmoid(curiosity, k=8.0, x0=0.5) - 0.5) * 0.8
        temp = float(params.get('temperature', 0.2)) + arousal_effect + curiosity_effect
        params['temperature'] = max(0.03, min(1.5, temp))
    except Exception:
        pass

    # top_p: increase with curiosity non-linearly
    try:
        base_top_p = float(params.get('top_p', 0.9))
        top_p = base_top_p + (sigmoid(curiosity, k=6.0, x0=0.5) - 0.5) * 0.25
        params['top_p'] = max(0.5, min(0.999, top_p))
    except Exception:
        pass

    # top_k: scaled with curiosity but clamped
    try:
        base_top_k = int(params.get('top_k', 30))
        # map curiosity [0..1] non-linearly to an additive factor up to +80
        add_k = int((sigmoid(curiosity, k=6.0, x0=0.5) - 0.5) * 160)
        params['top_k'] = max(5, base_top_k + add_k)
    except Exception:
        pass

    # repeat_penalty: increase when valence is negative (more conservative), decrease when positive
    try:
        base_rp = float(params.get('repeat_penalty', 1.2))
        rp = base_rp + (0.5 - valence) * 0.4
        params['repeat_penalty'] = max(0.7, min(2.0, rp))
    except Exception:
        pass

    # dopamine_spike (intrinsic reward spike) modulation: short-lived exploration boost
    try:
        spike = float(internal_state.get('dopamine_spike', 0.0))
        if spike > 0.0:
            # multiplicative gentle boost to temperature; additive slight lift to top_p
            params['temperature'] = max(0.03, min(1.7, float(params.get('temperature', 0.2)) * (1.0 + 0.4 * spike)))
            params['top_p'] = max(0.5, min(0.999, float(params.get('top_p', 0.9)) + 0.05 * spike))
            # slight relaxation of repetition penalty to allow more diverse phrasing
            params['repeat_penalty'] = max(0.7, min(2.0, float(params.get('repeat_penalty', 1.2)) - 0.05 * spike))
    except Exception:
        pass

    return params
