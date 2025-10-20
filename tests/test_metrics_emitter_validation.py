"""Validation tests for Unified Metrics Emitter (T-P1-010)"""

import json
import pytest
from src.core.metrics_emitter import MetricsEmitter, NORMALIZED_KEYS


def test_normalized_fields_clamped_to_01(tmp_path):
    """Проверка что нормализованные поля клэмпятся в [0,1]"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True)
    
    # Значения вне диапазона
    em.emit(step=1, novelty=1.5, sentiment=-0.5, curiosity=2.0, surprise=-1.0,
            trust=0.5, valence=0.5, arousal=0.5, mood=0.5, dopamine_spike=0.5,
            prediction_error=1.2)
    em.close()
    
    jl = base / 'metrics_state.jsonl'
    row = json.loads(jl.read_text().strip())
    
    # Все нормализованные поля должны быть в [0,1]
    for key in NORMALIZED_KEYS:
        if row[key] is not None:
            assert 0.0 <= row[key] <= 1.0, f"{key}={row[key]} вне диапазона [0,1]"


def test_invalid_values_become_none(tmp_path):
    """Проверка что невалидные значения становятся None"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True)
    
    em.emit(step=1, novelty='invalid', sentiment=[1,2,3], curiosity={'a':1})
    em.close()
    
    jl = base / 'metrics_state.jsonl'
    row = json.loads(jl.read_text().strip())
    
    assert row['novelty'] is None
    assert row['sentiment'] is None
    assert row['curiosity'] is None


def test_all_normalized_keys_present(tmp_path):
    """Проверка что все нормализованные ключи присутствуют в выводе"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True)
    
    em.emit(step=1)
    em.close()
    
    jl = base / 'metrics_state.jsonl'
    row = json.loads(jl.read_text().strip())
    
    for key in NORMALIZED_KEYS:
        assert key in row, f"Ключ {key} отсутствует"


def test_state_snapshots_minimal_subset(tmp_path):
    """Проверка что state_before/after содержат только минимальный subset"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True)
    
    state = {
        'trust': 0.5,
        'valence': 0.4,
        'curiosity': 0.6,
        'mood': 0.7,
        'extra_field': 999,  # Не должно попасть
        'another': 'test'
    }
    
    em.emit(step=1, state_before=state, state_after=state)
    em.close()
    
    jl = base / 'metrics_state.jsonl'
    row = json.loads(jl.read_text().strip())
    
    expected_keys = {'trust', 'valence', 'curiosity', 'mood'}
    assert set(row['state_before'].keys()) == expected_keys
    assert set(row['state_after'].keys()) == expected_keys


def test_gen_params_subset_only(tmp_path):
    """Проверка что gen_params содержит только разрешённый subset"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True)
    
    gen_params = {
        'temperature': 0.7,
        'top_p': 0.9,
        'top_k': 50,
        'presence_penalty': 0.1,
        'frequency_penalty': 0.2,
        'max_tokens': 100,  # Не должно попасть
        'model': 'test'     # Не должно попасть
    }
    
    em.emit(step=1, gen_params=gen_params)
    em.close()
    
    jl = base / 'metrics_state.jsonl'
    row = json.loads(jl.read_text().strip())
    
    allowed = {'temperature', 'top_p', 'top_k', 'presence_penalty', 'frequency_penalty'}
    assert set(row['gen_params'].keys()).issubset(allowed)
    assert 'max_tokens' not in row['gen_params']
    assert 'model' not in row['gen_params']


def test_csv_output_when_enabled(tmp_path):
    """Проверка что CSV создаётся когда csv_enabled=True"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True, csv_enabled=True)
    
    em.emit(step=1, novelty=0.5, sentiment=0.6)
    em.close()
    
    csv_file = base / 'metrics_state.csv'
    assert csv_file.exists()
    
    lines = csv_file.read_text().strip().splitlines()
    assert len(lines) == 2  # Header + 1 data row
    assert 'step' in lines[0]
    assert 'novelty' in lines[0]


def test_csv_not_created_when_disabled(tmp_path):
    """Проверка что CSV не создаётся когда csv_enabled=False"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True, csv_enabled=False)
    
    em.emit(step=1, novelty=0.5)
    em.close()
    
    csv_file = base / 'metrics_state.csv'
    assert not csv_file.exists()


def test_disabled_emitter_no_output(tmp_path):
    """Проверка что при enabled=False ничего не пишется"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=False)
    
    em.emit(step=1, novelty=0.5)
    em.close()
    
    jl = base / 'metrics_state.jsonl'
    assert not jl.exists()


def test_multiple_emits_append(tmp_path):
    """Проверка что множественные emit добавляются в файл"""
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True)
    
    for i in range(5):
        em.emit(step=i, novelty=0.1 * i)
    em.close()
    
    jl = base / 'metrics_state.jsonl'
    lines = jl.read_text().strip().splitlines()
    assert len(lines) == 5
    
    steps = [json.loads(line)['step'] for line in lines]
    assert steps == [0, 1, 2, 3, 4]
