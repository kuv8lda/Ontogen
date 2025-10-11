import os, json, tempfile, pathlib
from src.core.metrics_emitter import MetricsEmitter, SCHEMA_VERSION

def test_metrics_emitter_basic(tmp_path):
    base = tmp_path / 'logs'
    em = MetricsEmitter(base_dir=str(base), enabled=True, csv_enabled=False)
    em.emit(step=1, novelty=0.2, sentiment=0.7, curiosity=1.2, surprise=-0.1,
            trust=0.5, valence=0.4, arousal=0.3, mood=0.6, dopamine_spike=0.9,
            mapping_version='v1', prediction_error=0.33,
            gen_params={'temperature':0.7,'top_p':0.9,'irrelevant':123},
            state_before={'trust':0.5,'valence':0.4,'curiosity':0.5,'mood':0.5},
            state_after={'trust':0.55,'valence':0.42,'curiosity':0.52,'mood':0.51})
    em.close()
    jl = base / 'metrics_state.jsonl'
    assert jl.exists(), 'JSONL file not created'
    lines = jl.read_text(encoding='utf-8').strip().splitlines()
    assert len(lines) == 1
    row = json.loads(lines[0])
    # schema version
    assert row['metrics_schema_version'] == SCHEMA_VERSION
    # clamp checks
    assert 0.0 <= row['curiosity'] <= 1.0
    assert 0.0 <= row['surprise'] <= 1.0
    # gen_params subset
    assert set(row['gen_params'].keys()).issubset({'temperature','top_p'})
    # state snapshots
    assert 'state_before' in row and 'state_after' in row
    for k in ('trust','valence','curiosity','mood'):
        assert k in row['state_before'] and k in row['state_after']
