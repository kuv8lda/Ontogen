import os
from src.core import feature_flags as ff

def test_feature_flags_toggle(monkeypatch):
    # Ensure clean state
    ff.invalidate()
    # Defaults
    assert ff.gen_mapping_v2() is False
    assert ff.metrics_unified_enable() is False
    # Toggle mapping v2
    monkeypatch.setenv('ONT_GEN_MAPPING_V2','1')
    ff.invalidate()
    assert ff.gen_mapping_v2() is True
    # Toggle unified metrics
    monkeypatch.setenv('ONT_METRICS_UNIFIED_ENABLE','1')
    ff.invalidate()
    assert ff.metrics_unified_enable() is True
    # CSV sub-flag
    monkeypatch.setenv('ONT_METRICS_UNIFIED_CSV','1')
    ff.invalidate()
    assert ff.metrics_unified_csv() is True
    # Disable semantic emb
    monkeypatch.setenv('ONT_ENABLE_SEMANTIC_EMB','0')
    ff.invalidate()
    assert ff.enable_semantic_emb() is False


def test_feature_flags_snapshot(monkeypatch):
    ff.invalidate()
    monkeypatch.setenv('ONT_GEN_MAPPING_V2','1')
    ff.invalidate()
    snap = ff.snapshot()
    assert 'gen_mapping_v2' in snap
    assert snap['gen_mapping_v2'] is True
